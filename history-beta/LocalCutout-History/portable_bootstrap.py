"""Portable preflight, verified/resumable model download and local-service lifecycle."""
import hashlib
import shutil
import threading
from concurrent.futures import Future
import http.client
import json
import os
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

VERSION='2.0'
URL='http://127.0.0.1:8769'
MODEL_URL='https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx'
MODEL_MD5='4fab47adc4ff364be1713e97b7e66334'


class Cancelled(Exception):
    pass


class RetryRequested(Exception):
    pass


def connect(request, cancelled, opener):
    # Bound the entire handshake (including DNS and redirects). Only the caller
    # writes the checkpoint. Late responses are closed without touching it.
    response = Future()
    def open_url():
        try:
            value = opener(request, timeout=12)
        except Exception as exc:
            if response.set_running_or_notify_cancel():
                response.set_exception(exc)
            return
        if response.set_running_or_notify_cancel():
            response.set_result(value)
        else:
            value.close()
    deadline = time.monotonic() + 20
    threading.Thread(target=open_url, daemon=True).start()
    try:
        while not response.done():
            if cancelled():
                raise Cancelled()
            if time.monotonic() >= deadline:
                raise TimeoutError('Model server connection timed out')
            time.sleep(.1)
    except BaseException:
        if not response.cancel():
            try:
                response.result().close()
            except Exception:
                pass
        raise
    return response.result()


def write_status(path, **data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    data['updated']=time.time()
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    for attempt in range(10):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            time.sleep(.03)
    raise RuntimeError('Cannot save startup status. Check permissions.')


def fetch_model(target,url,digest,emit,cancelled,opener=None):
    target=Path(target);target.parent.mkdir(parents=True,exist_ok=True)
    def verify(path):
        h=hashlib.md5();total=path.stat().st_size;done=0
        emit({'phase':'verifying','message':'Verifying model','percent':0})
        with path.open('rb') as stream:
            while chunk:=stream.read(4*1024*1024):
                if cancelled():raise Cancelled()
                h.update(chunk);done+=len(chunk)
                emit({'phase':'verifying','message':'Verifying model','percent':done/total*100 if total else 0})
        return h.hexdigest()==digest
    if cancelled():raise Cancelled()
    if target.exists():
        if not verify(target):raise ValueError('Model verification failed. See the log for its path. The original is unchanged.')
        emit({'phase':'cached','message':'Using the cached model','percent':100})
        return target
    part=target.with_suffix(target.suffix+'.part')
    if part.exists() and verify(part):
        part.replace(target)
        emit({'phase':'cached','message':'Existing download verified','percent':100})
        return target
    offset=part.stat().st_size if part.exists() else 0
    request=urllib.request.Request(url,headers={'User-Agent':'LocalCutout-2.0'})
    if offset:request.add_header('Range',f'bytes={offset}-')
    emit({'phase':'downloading','message':'Connecting to the model server','percent':None,'downloaded':offset})
    try:
        response=connect(request,cancelled,opener or urllib.request.urlopen)
    except urllib.error.HTTPError as exc:
        if exc.code==416 and offset:
            exc.close()
            part.unlink(missing_ok=True)
            return fetch_model(target,url,digest,emit,cancelled,opener)
        raise
    with response:
        status=getattr(response,'status',200)
        if status==206:
            content_range=response.headers.get('Content-Range','')
            if not content_range.startswith(f'bytes {offset}-'):
                raise ValueError('Invalid resume position. Model not written.')
            total=int(content_range.split('/')[-1]) if content_range.split('/')[-1].isdigit() else None
            mode='ab'
        elif status==200:
            offset=0;mode='wb'
            length=response.headers.get('Content-Length')
            total=int(length) if length and length.isdigit() else None
        else:
            raise ValueError('Unexpected response from the model server')
        if total and shutil.disk_usage(target.parent).free < total - offset + 8*1024**2:
            raise ValueError('Not enough disk space for the model. Free space and retry.')
        downloaded=offset;started=time.monotonic()
        if cancelled():raise Cancelled()
        last_emit=0
        with part.open(mode) as stream:
            while True:
                if cancelled():raise Cancelled()
                chunk=getattr(response,'read1',response.read)(256*1024)
                if not chunk:break
                stream.write(chunk);downloaded+=len(chunk)
                now=time.monotonic()
                if last_emit and now-last_emit<.35 and downloaded!=total:continue
                last_emit=now
                elapsed=max(.001,now-started)
                speed=(downloaded-offset)/elapsed
                eta=(total-downloaded)/speed if total and speed else None
                description=f'Downloading model: {downloaded/1048576:.1f} MB'
                if total:description+=f' / {total/1048576:.1f} MB'
                description+=f' · {speed/1048576:.1f} MB/s'
                if eta is not None:description+=f' · About {max(0,round(eta))} s left'
                emit({'phase':'downloading','message':description,'percent':downloaded/total*100 if total else None,'downloaded':downloaded,'total':total,'speed':speed,'eta':eta})
        if total and downloaded!=total:raise ValueError('Incomplete download. Restart to resume.')
    if not verify(part):
        part.unlink(missing_ok=True)
        raise ValueError('Download verification failed. Try again.')
    part.replace(target)
    emit({'phase':'cached','message':'Model downloaded and verified','percent':100})
    return target


def prepare_model(target,url,digest,emit,cancelled,wait=time.sleep):
    for attempt in range(5):
        if cancelled():raise Cancelled()
        try:
            return fetch_model(target,url,digest,lambda event: emit(dict(event,attempt=attempt+1)),cancelled)
        except (TimeoutError,ConnectionError,urllib.error.URLError,http.client.IncompleteRead) as exc:
            if isinstance(exc,urllib.error.HTTPError) and exc.code not in (408,429,500,502,503,504):raise
            print(f'Model download attempt {attempt+1}/5 failed: {type(exc).__name__}: {exc}',file=sys.stderr,flush=True)
            if attempt==4:raise RuntimeError(f'Model download failed after five attempts. Check your connection and retry to resume. Details: {exc}') from exc
            emit({'phase':'retrying','message':f'Download interrupted. Retrying ({attempt+2}/5) from the last checkpoint','percent':None})
            for _ in range((attempt+1)*10):
                if cancelled():raise Cancelled()
                wait(.2)


def healthy():
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(URL+'/api/health',timeout=1) as response:
            value=json.load(response)
        return value.get('app')=='local-cutout' and value.get('version')==VERSION and value.get('instance_id')==os.environ.get('CUTOUT_INSTANCE_ID')
    except Exception:
        return False


def configure_storage(root):
    """Keep all large caches and work files under the chosen install directory."""
    state=Path(root)/'data'
    state.mkdir(parents=True,exist_ok=True)
    os.environ.pop('U2NET_HOME',None)
    os.environ['REMBG_HOME']=str(state/'models-cache')
    os.environ['CUTOUT_DATA_DIR']=str(state)
    os.environ['CUTOUT_INSTANCE_ID']=hashlib.sha256(str(Path(root).resolve()).encode()).hexdigest()
    os.environ['NUMBA_CACHE_DIR']=str(state/'numba-cache')
    os.environ['NUMBA_THREADING_LAYER']='workqueue'
    temp=state/'temp';temp.mkdir(exist_ok=True)
    os.environ['TEMP']=str(temp);os.environ['TMP']=str(temp);os.environ['TMPDIR']=str(temp)
    return state


def reuse_model(candidates,target,digest,emit,cancelled):
    """Copy a verified old cache atomically; never modify the source."""
    target=Path(target)
    if target.exists():return target
    temporary=target.with_suffix('.copying')
    for source in candidates:
        source=Path(source)
        if not source.is_file() or source.resolve()==target.resolve():continue
        if cancelled():raise Cancelled()
        target.parent.mkdir(parents=True,exist_ok=True)
        try:
            size=source.stat().st_size;done=0;h=hashlib.md5()
            with source.open('rb') as inp,temporary.open('wb') as out:
                while chunk:=inp.read(4*1024*1024):
                    if cancelled():raise Cancelled()
                    h.update(chunk);out.write(chunk);done+=len(chunk)
                    emit({'phase':'migrating','message':'Copying and verifying your existing model','percent':done/size*100 if size else 0})
            if h.hexdigest()==digest:
                temporary.replace(target)
                return target
        except OSError as exc:
            print(f'Model cache copy skipped: {exc}',file=sys.stderr,flush=True)
        finally:
            temporary.unlink(missing_ok=True)
    return None


def legacy_models():
    home=Path.home()
    bases=[home/'.rembg',home/'.u2net']
    for key in ('U2NET_HOME','REMBG_HOME'):
        if os.environ.get(key):bases.insert(0,Path(os.environ[key]).expanduser())
    if os.environ.get('XDG_DATA_HOME'):
        bases.append(Path(os.environ['XDG_DATA_HOME'])/'rembg')
    if os.name=='nt':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\LocalCutoutDesktopBeta') as key:
                old_dir=Path(winreg.QueryValueEx(key,'InstallDir')[0])
                bases.insert(0,old_dir/'data'/'models-cache')
        except OSError:pass
    candidates=[]
    for base in bases:
        candidates.extend([base/'models'/'birefnet-general-lite'/'birefnet-general-lite.onnx',base/'birefnet-general-lite.onnx'])
    return candidates


def model_unchanged(target,stamp,digest):
    """Fast cache guard: full digest was verified before this marker was saved."""
    try:
        value=json.loads(Path(stamp).read_text(encoding='utf-8'))
        stat=Path(target).stat()
        return value=={'digest':digest,'path':str(Path(target).resolve()),'size':stat.st_size,'mtime_ns':stat.st_mtime_ns}
    except (OSError,ValueError,TypeError):return False


def remember_model(target,stamp,digest):
    stat=Path(target).stat();path=Path(stamp)
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps({'digest':digest,'path':str(Path(target).resolve()),'size':stat.st_size,'mtime_ns':stat.st_mtime_ns}),encoding='utf-8')
    temporary.replace(path)


def prepare_default(state,old_models,emit,cancelled):
    # Both the interactive installer and the desktop may request this model.
    with (state/'model-download.lock').open('a+b') as guard:
        if os.name=='nt':
            import msvcrt
            guard.seek(0)
            while True:
                if cancelled():
                    raise Cancelled()
                try:
                    msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
                    break
                except PermissionError:
                    emit(dict(phase='checking',message='Waiting for model preparation',percent=None))
                    time.sleep(.5)
        _prepare_locked(state,old_models,emit,cancelled)


def _prepare_locked(state,old_models,emit,cancelled):
    target=Path(state)/'models-cache'/'models'/'birefnet-general-lite'/'birefnet-general-lite.onnx'
    stamp=Path(state)/'model-lite-ready.json'
    if model_unchanged(target,stamp,MODEL_MD5):return
    if not target.exists():reuse_model(old_models,target,MODEL_MD5,emit,cancelled)
    prepare_model(target,MODEL_URL,MODEL_MD5,emit,cancelled)
    remember_model(target,stamp,MODEL_MD5)


def main():
    root=Path(__file__).resolve().parent
    old_models=legacy_models()
    if sys.platform=='darwin':
        import certifi
        os.umask(0o077)
        os.environ['SSL_CERT_FILE']=certifi.where()
        state=configure_storage(Path.home()/'Library/Application Support/LocalCutout')
    else:
        state=configure_storage(root)
    status_file=state/'status.json';stop_file=state/'stop';retry_file=state/'retry-model'
    stop_file.unlink(missing_ok=True);retry_file.unlink(missing_ok=True)
    os.environ['CUTOUT_NO_BROWSER']='1'
    os.environ['CUTOUT_STOP_FILE']=str(stop_file)
    os.environ['CUTOUT_PREPARATION_FILE']=str(status_file)
    web_available=False
    def emit(value):write_status(status_file,web_available=web_available,**value)
    cancelled=stop_file.exists
    def check_download():
        if cancelled():return True
        if retry_file.exists():raise RetryRequested()
        return False
    server=None;logs=[]
    try:
        emit({'phase':'starting','message':'Starting the local service. The engine loads on first use.','percent':None})
        if not healthy():
            logs=[(state/'service-out.log').open('w',encoding='utf-8'),(state/'service-error.log').open('w',encoding='utf-8')]
            server=subprocess.Popen([sys.executable,'-X','utf8','-u',str(root/'run.py')],cwd=root,stdout=logs[0],stderr=logs[1],creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            deadline=time.monotonic()+120
            while not healthy():
                if cancelled():raise Cancelled()
                if server.poll() is not None:raise RuntimeError('Startup failed. Check service-error.log')
                if time.monotonic()>deadline:raise RuntimeError('Startup timed out. Check the logs.')
                time.sleep(.15)
        web_available=True
        emit({'phase':'web_ready','message':'You can select files and view history while the default model is being checked.','percent':None,'url':URL})
        need_prepare=True
        while not cancelled():
            if server and server.poll() is not None:raise RuntimeError('Local service stopped. Check the logs.')
            if retry_file.exists():
                retry_file.unlink(missing_ok=True);need_prepare=True
            if need_prepare:
                need_prepare=False
                try:
                    prepare_default(state,old_models,emit,check_download)
                    emit({'phase':'ready','message':'Ready. The first cutout loads the model. Later images reuse it.','percent':100,'url':URL})
                except RetryRequested:
                    emit({'phase':'retrying','message':'Restarting model connection','percent':None})
                    continue
                except Cancelled:raise
                except Exception as exc:
                    print(f'Model preparation failed: {type(exc).__name__}: {exc}',file=sys.stderr,flush=True)
                    emit({'phase':'error','message':str(exc),'percent':None,'url':URL})
                    # Keep the webpage/history available; retry from the page or tray.
            time.sleep(.2)
    except Cancelled:
        emit({'phase':'cancelled','message':'Stopped. Download progress and history saved.','percent':None})
    except Exception as exc:
        print(f'Portable startup failed: {type(exc).__name__}: {exc}',file=sys.stderr,flush=True)
        emit({'phase':'error','message':str(exc),'percent':None})
    finally:
        stop_file.touch()
        if server and server.poll() is None:
            try:server.wait(timeout=12)
            except subprocess.TimeoutExpired:
                if os.name=='nt':subprocess.run(['taskkill','/PID',str(server.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                else:server.terminate();server.wait(timeout=5)
        for stream in logs:stream.close()


if __name__=='__main__':
    main()

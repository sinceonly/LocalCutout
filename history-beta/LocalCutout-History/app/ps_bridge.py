"""One transient Photoshop job, serialized with the web queue."""
import sys, re, shutil, ctypes, hmac, os, secrets, threading, time, tempfile
from pathlib import Path
from fastapi import HTTPException, Request, Response
from PIL import Image
from .engine import remove_image, stop_engine
from . import ps_memory

def photoshop_peer(request):
    """Match the connected client socket to a signed Photoshop process on Windows."""
    if sys.platform=='darwin':
        from .mac_peer import trusted
        return trusted(request)
    if os.name!='nt' or not request.client or request.client.host!='127.0.0.1':
        return False
    import socket, struct, subprocess
    from ctypes import wintypes as wt
    try:
        host,port=request.scope['server']
        if host!='127.0.0.1':return False
        def owner():
            table=ctypes.windll.iphlpapi.GetExtendedTcpTable
            size=wt.DWORD()
            if table(None,ctypes.byref(size),False,2,5,0)!=122:return None
            buf=ctypes.create_string_buffer(size.value)
            if table(buf,ctypes.byref(size),False,2,5,0):return None
            count=struct.unpack_from('<I',buf)[0]
            for i in range(count):
                state,src,sport,dst,dport,pid=struct.unpack_from('<I4sI4sII',buf,4+i*24)
                if (state==5 and src==dst==socket.inet_aton(host)
                    and socket.ntohs(sport & 65535)==request.client.port
                    and socket.ntohs(dport & 65535)==port):
                    return pid
        pid=owner()
        if not pid:return False
        kernel=ctypes.windll.kernel32
        kernel.OpenProcess.restype=wt.HANDLE
        handle=kernel.OpenProcess(0x1000,False,pid)
        if not handle:return False
        try:
            length=wt.DWORD(32768)
            path=ctypes.create_unicode_buffer(length.value)
            if not kernel.QueryFullProcessImageNameW(wt.HANDLE(handle),0,path,ctypes.byref(length)):return False
            if Path(path.value).name.lower()!='photoshop.exe':return False
            # Pass the executable path as data, never as PowerShell source.
            check="""$s=Get-AuthenticodeSignature -LiteralPath $env:LC_CHECK_EXE
if ($s.Status -eq 'Valid' -and $s.SignerCertificate.GetNameInfo('SimpleName',$false) -in @('Adobe Inc.','Adobe Systems Incorporated')) {exit 0}
exit 1"""
            exe=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
            result=subprocess.run([str(exe),'-NoProfile','-NonInteractive','-Command',check],
                env=dict(os.environ,LC_CHECK_EXE=path.value),timeout=12,creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            return result.returncode==0 and owner()==pid
        finally:
            kernel.CloseHandle(wt.HANDLE(handle))
    except (OSError,ValueError,KeyError,TypeError,struct.error,subprocess.TimeoutExpired):
        return False


def mount(app, store, preparation, folder):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    for old in folder.glob('ps-tmp-*'):
        if re.fullmatch(r'ps-tmp-[a-z0-9_]{8}',old.name) and not old.is_symlink() and not getattr(old,'is_junction',lambda:False)():
            if (old/'.ps-owned').is_file():
                shutil.rmtree(old,ignore_errors=True)
    lock=threading.RLock()
    token=folder/'ps-device.key'
    code=folder/'ps-pair.txt'
    jobs={}
    from . import panel_check
    contact = None
    panel_version = None
    panel_check.mount(app, lambda: contact, lambda: panel_version)
    def record(request):
        nonlocal contact, panel_version
        contact = int(time.time())
        version = request.headers.get('x-localcutout-panel','')
        panel_version = version if re.fullmatch(r'[0-9]{1,5}(?:\.[0-9]{1,5}){1,2}',version) else None
    def auth(req):
        try: key=token.read_text().strip()
        except OSError: key=''
        if len(key)!=64 or not hmac.compare_digest(req.headers.get('authorization','').encode(),('Bearer '+key).encode()):
            raise HTTPException(401,'Copy a new pairing code from the LocalCutout tray icon')
        record(req)
    def collect():
        with lock:
            for k,j in list(jobs.items()):
                if j.get('finished',float('inf'))+600<time.monotonic(): jobs.pop(k)
    def active():
        with lock:return sum('finished' not in j for j in jobs.values())
    def issue(request):
        key=secrets.token_hex(32)
        temp=token.with_suffix('.tmp')
        temp.write_text(key,encoding='ascii')
        temp.replace(token)
        record(request)
        return Response(content='{"token":"'+key+'"}',media_type='application/json',
                        headers={'Cache-Control':'no-store'})

    @app.post('/api/ps/v1/authorize/local')
    def local(request:Request):
        if (request.headers.get('origin','null')!='null'
                or request.headers.get('sec-fetch-site')=='cross-site'
                or request.headers.get('x-localcutout-panel') not in ('1.8.7','1.8.8','1.8.9','1.8.10','1.8.11','2.0')
                or not photoshop_peer(request)):
            raise HTTPException(403,'Cannot verify Photoshop. Use manual pairing.')
        with lock:
            return issue(request)

    @app.post('/api/ps/v1/pair')
    def pair(request:Request):
        with lock:
            try:
                secret=code.read_text(encoding='utf-8-sig').strip()
                if not 0<=time.time()-code.stat().st_mtime<300 or len(secret)!=32 or not hmac.compare_digest(secret.encode(),request.headers.get('x-pair','').encode()):
                    raise ValueError()
                code.unlink()
            except (OSError,ValueError):raise HTTPException(403,'Invalid or expired code. Copy a new code.')
            return issue(request)
    @app.get('/api/ps/v1/status')
    def status(request:Request):
        auth(request)
        free=ps_memory.available()
        return {'phase':preparation()['phase'],'memory':free is not None and free>=ps_memory.BASE,
                'quickPixels':ps_memory.quick_pixels(free),
                'aiMemory':free is not None and free>=ps_memory.AI,
                'memoryKnown':free is not None,'protocol':'mask-v1','speed':True}
    def run(j,raw,w,h,c):
        try:
            with lock:
                if j['cancel'].is_set():return
                j['phase']='reading';j['stamp']=time.monotonic()
            ps_memory.check(w*h,j['auto'])
            with tempfile.TemporaryDirectory(prefix='ps-tmp-',dir=folder) as tmp:
                (Path(tmp)/'.ps-owned').touch()
                src=Path(tmp)/'input.png';dst=Path(tmp)/('auto.mask' if j['auto'] else 'out.mask')
                with Image.frombytes('RGBA' if c==4 else 'RGB',(w,h),raw) as image:
                    image.save(src,compress_level=1)
                del raw
                def progress(event):
                    with lock:
                        now=time.monotonic()
                        prev=j['phase']
                        j['times'][prev]=round(now-j['stamp'],3)
                        j['stamp']=now
                        j['phase']=event['phase']
                        if j['phase']=='white_done':j['route']=event.get('route','white')
                        if 'reason' in event:j['reason']=event['reason']
                remove_image(src,dst,'birefnet-general-lite',progress,edge='clean',compute='cpu',cancel_event=j['cancel'])
                result=dst.read_bytes()
                if len(result)!=w*h:raise RuntimeError('Mask size mismatch')
                with lock:
                    j['result']=result
                    j['times'][j['phase']]=round(time.monotonic()-j['stamp'],3)
        except Exception as exc:
            j['error']=str(exc)[:110] if isinstance(exc,RuntimeError) else 'Processing failed: '+type(exc).__name__
        finally:
            with lock:
                j['phase']='cancelled' if j['cancel'].is_set() else ('failed' if 'error' in j else 'done')
                j['finished']=time.monotonic()
            # Local diagnostics only. Never log layer names, IDs or pixels.
            if sys.stderr is not None:
                try:
                    print('PS_TIMING',j['phase'],j['route'],j.get('reason'),j['times'],
                          file=sys.stderr,flush=True)
                except (OSError, ValueError):
                    pass
    @app.post('/api/ps/v1/jobs')
    async def submit(request:Request,w:int,h:int,c:int,auto:bool=False):
        auth(request)
        if min(w,h)<1 or w*h>25000000 or c not in (3,4):raise HTTPException(422,'Invalid dimensions or channels')
        if preparation()['phase']!='ready':raise HTTPException(409,'Model not ready. Check the LocalCutout tray icon.')
        try:
            ps_memory.check(w*h,auto)
        except ps_memory.MemoryLimit as exc:
            raise HTTPException(409,str(exc)) from exc
        with lock:
            collect()
            if jobs:raise HTTPException(409,'Previous job still active. Retry shortly or wait 10 minutes for cleanup.')
            jid=secrets.token_hex(16)
            j=jobs[jid]=dict(phase='upload',auto=auto,times={},stamp=time.monotonic(),route='ai',cancel=threading.Event())
        try:
            raw=bytearray()
            async for piece in request.stream():
                if len(raw)+len(piece)>w*h*c:raise HTTPException(413,'Too much pixel data')
                raw.extend(piece)
            if len(raw)!=w*h*c:raise HTTPException(422,'Pixel length mismatch')
            with lock:
                j['phase']='queued'
                store._executor.submit(run,j,raw,w,h,c)
            return {'id':jid}
        except BaseException:
            with lock:jobs.pop(jid,None)
            raise
    def get(request,jid):
        auth(request)
        if jid not in jobs:raise HTTPException(404,'Job expired')
        return jobs[jid]
    @app.get('/api/ps/v1/jobs/{jid}')
    def poll(request:Request,jid:str):
        with lock:
            j=get(request,jid)
            return {'phase':j['phase'],'error':j.get('error'),'route':j['route'],'reason':j.get('reason'),'times':dict(j['times']),'elapsed':round(time.monotonic()-j['stamp'],1)}
    @app.get('/api/ps/v1/jobs/{jid}/mask')
    def mask(request:Request,jid:str):
        with lock:
            j=get(request,jid)
            if j['phase']!='done':raise HTTPException(409,'Mask not ready')
            return Response(j['result'],media_type='application/octet-stream',headers={'Cache-Control':'no-store'})
    @app.delete('/api/ps/v1/jobs/{jid}')
    def release(request:Request,jid:str):
        with lock:
            j=get(request,jid)
            j['cancel'].set()
            if j['phase'] not in ('queued','upload') and 'finished' not in j:stop_engine()
            jobs.pop(jid,None)
            return {'ok':True}
    return active,collect

"""Local-only HTTP API and static Chinese UI."""
import asyncio
import io
import json
import os
import zipfile
import contextlib
import shutil
import tempfile
import time
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException as StarletteHTTPException
from .jobs import JobStore, require_space, MAX_BYTES, MAX_FILES


MAX_REQUEST = MAX_FILES * MAX_BYTES + 1024 * 1024


class LocalGuard:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        headers = {k.decode().lower():v.decode() for k,v in scope['headers']}
        if scope['method'] not in {'GET','HEAD','OPTIONS'} and not scope['path'].startswith('/api/ps/v1/'):
            origin = headers.get('origin')
            if origin and origin != f"{scope['scheme']}://{headers.get('host','')}":
                return await JSONResponse({'detail':'Local requests only'},status_code=403)(scope,receive,send)
            if headers.get('sec-fetch-site') == 'cross-site':
                return await JSONResponse({'detail':'Cross-site request denied'},status_code=403)(scope,receive,send)
        try:
            if int(headers.get('content-length', '0')) > MAX_REQUEST:
                return await JSONResponse({'detail':'Upload too large'},status_code=413)(scope,receive,send)
        except ValueError:
            return await JSONResponse({'detail':'Invalid request length'},status_code=400)(scope,receive,send)
        count = 0
        async def limited_receive():
            nonlocal count
            message = await receive()
            count += len(message.get('body',b''))
            if count > MAX_REQUEST:
                raise HTTPException(413,'Upload too large')
            return message
        async def no_cache(message):
            if message['type']=='http.response.start' and (scope['path'] in ('/','/api/health','/api/preparation') or scope['path'].startswith('/static/')):
                message['headers']=[(k,v) for k,v in message.get('headers',[]) if k.lower()!=b'cache-control']+[(b'cache-control',b'no-store')]
            await send(message)
        await self.app(scope, limited_receive, no_cache)


class LeasedFileResponse(FileResponse):
    def __init__(self,store,jid,kind,index=None,download=False,**kwargs):
        self.store,self.jid=store,jid
        path=store.download_path(jid,kind,index)
        try:
            if kind=='result':
                kwargs.update(media_type='image/png',filename=path.stem+'_cutout.png',content_disposition_type='attachment' if download else 'inline')
            elif kind=='zip':
                kwargs.update(media_type='application/zip',filename='cutouts_'+jid[:8]+'_cutout.zip')
            else:
                kwargs.update(media_type='application/octet-stream')
            kwargs.setdefault('headers',{})['Cache-Control']='no-store'
            super().__init__(path,**kwargs)
        except Exception:
            store.release_download(jid)
            raise

    async def __call__(self,scope,receive,send):
        try:
            await super().__call__(scope,receive,send)
        finally:
            self.store.release_download(self.jid)


def create_app(store: JobStore | None = None) -> FastAPI:
    owned = store is None
    if owned:
        data_root=os.environ.get('CUTOUT_DATA_DIR')
        if data_root:
            root=Path(data_root)/'history'
            store=JobStore(root,persistent=True)
            owned=False
        else:
            parent=Path(tempfile.gettempdir())/'local-cutout'
            parent.mkdir(exist_ok=True)
            for old in parent.iterdir():
                marker=old/'.owned'
                if old.is_dir() and marker.is_file() and time.time()-marker.stat().st_mtime>86400:
                    shutil.rmtree(old,ignore_errors=True)
            root=Path(tempfile.mkdtemp(prefix='session-',dir=parent))
            (root/'.owned').touch()
            store=JobStore(root)

    @asynccontextmanager
    async def lifespan(app):
        async def janitor():
            while True:
                await asyncio.sleep(60)
                await asyncio.to_thread(store.cleanup)
                ps_collect()
                marker = store.root/'.owned'
                if marker.exists():
                    marker.touch()
        task = asyncio.create_task(janitor())
        try:
            yield
        finally:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
            await asyncio.to_thread(store.shutdown)
            if owned:
                shutil.rmtree(store.root, ignore_errors=True)

    app = FastAPI(title='LocalCutout',lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(LocalGuard)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1','[::1]'])
    static = Path(__file__).parent/'static'

    @app.get('/')
    def index():
        return FileResponse(static/'index.html')

    @app.get('/api/health')
    def health():
        return {'app':'local-cutout','patch':'workspace','version':'2.0','local':True,
                'instance_id':os.environ.get('CUTOUT_INSTANCE_ID'),
                'active_batches':store.active_count()+ps_active(), 'active_downloads':store.active_downloads()}

    @app.get('/api/diagnostics')
    def diagnostics():
        data_root = os.environ.get('CUTOUT_DATA_DIR')
        if not data_root:
            raise HTTPException(404, 'Launch LocalCutout from the desktop shortcut.')
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
            for name in ('bootstrap-out.log','bootstrap-error.log','service-out.log','service-error.log','status.json'):
                path = Path(data_root) / name
                if path.is_file():
                    with path.open('rb') as stream:
                        stream.seek(max(0, path.stat().st_size - 2*1024*1024))
                        archive.writestr(name, stream.read(2*1024*1024))
        return Response(output.getvalue(), media_type='application/zip',
                        headers={'Content-Disposition':'attachment; filename="LocalCutout-logs.zip"'})

    uploading = 0

    def preparation_state():
        marker=os.environ.get('CUTOUT_PREPARATION_FILE')
        if not marker:return {'phase':'ready','message':'Running'}
        try:return json.loads(Path(marker).read_text(encoding='utf-8'))
        except (OSError,ValueError):return {'phase':'starting','message':'Starting service'}

    from .ps_bridge import mount
    ps_active,ps_collect=mount(app,store,preparation_state,os.environ.get('CUTOUT_DATA_DIR') or store.root)

    @app.get('/api/preparation')
    def preparation():
        state=preparation_state()
        return {k:state.get(k) for k in ('phase','message','percent','downloaded','total','speed','eta','updated','attempt')}

    @app.post('/api/preparation/retry')
    def retry_preparation():
        data_root=os.environ.get('CUTOUT_DATA_DIR')
        if not data_root:raise HTTPException(409,'Use the desktop shortcut.')
        (Path(data_root)/'retry-model').touch()
        return {'ok':True}

    @app.post('/api/jobs')
    async def submit(request: Request):
        nonlocal uploading
        if store.active_count()+uploading >= 3:
            raise HTTPException(429,'Three batches are active or waiting. Try again later.')
        uploading += 1
        try:
            async with request.form(max_files=50,max_fields=4) as form:
                incoming = form.getlist('files')
                if not incoming or len(incoming)>50 or not all(isinstance(x,UploadFile) for x in incoming):
                    raise HTTPException(422,'Select 1–50 images.')
                model = form.get('model','birefnet-general-lite')
                if model != 'birefnet-general-lite':
                    raise HTTPException(422,'Invalid model')
                edge = form.get('edge','natural')
                if not isinstance(edge,str):
                    raise HTTPException(422,'Invalid edge mode')
                if model=='birefnet-general-lite' and preparation_state().get('phase')!='ready':
                    raise HTTPException(409,'Default model loading. See progress above. History remains available.')
                compute=form.get('compute','cpu')
                if not isinstance(compute,str) or compute not in {'auto','cpu'}:raise HTTPException(422,'Invalid processing mode')
                compute='cpu'
                require_space(store.root, sum(f.size or 0 for f in incoming))
                with tempfile.TemporaryDirectory(prefix='upload-',dir=store.root) as staging:
                    files=[]
                    for i,upload in enumerate(incoming):
                        path=Path(staging)/str(i)
                        size=0
                        with path.open('wb') as output:
                            while chunk := await upload.read(1024*1024):
                                size+=len(chunk)
                                if size>MAX_BYTES:
                                    raise HTTPException(422,'Maximum 20 MB per image')
                                output.write(chunk)
                        files.append((upload.filename or 'Image.png',path))
                    return {'id':await asyncio.to_thread(store.submit_staged,files,model,edge,compute,form.get('dpi','source'))}
        except OSError as exc:
            raise HTTPException(503,'Upload failed. Check free disk space and folder permissions.') from exc
        except ValueError as exc:
            raise HTTPException(422,str(exc)) from exc
        except StarletteHTTPException as exc:
            # Multipart file-count limits arrive as a parser 400.
            if exc.status_code==400:
                raise HTTPException(422,'Limit each batch to 50 images.') from exc
            raise
        finally:
            uploading -= 1

    @app.get('/api/history')
    def history(offset: int=0,limit: int=30):
        if offset<0 or not 1<=limit<=100:raise HTTPException(422,'Invalid history page')
        return store.history(offset,limit)

    @app.post('/api/jobs/{jid}/cancel')
    async def cancel(jid: str):
        try:
            accepted=await asyncio.to_thread(store.cancel,jid)
            return {'ok':True,'requested':accepted}
        except KeyError:raise HTTPException(404,'Job not found')

    @app.get('/api/jobs/{jid}')
    def status(jid: str):
        try:
            return store.status(jid)
        except KeyError:
            raise HTTPException(404,'Job removed. Add the images again.')

    @app.get('/api/jobs/{jid}/original/{index}')
    def original(jid: str,index: int):
        try:
            return LeasedFileResponse(store,jid,'original',index)
        except KeyError:
            raise HTTPException(404,'Image not found')

    # Bound decode memory even when a history page contains twenty large PNGs.
    from threading import Lock
    thumbnail_lock=Lock()
    previewing=None

    @app.get('/api/jobs/{jid}/thumbnail/{index}')
    def thumbnail(jid: str,index: int):
        nonlocal previewing
        from PIL import Image
        with thumbnail_lock:
            try:
                path=store.download_path(jid,'result',index)
                previewing=jid
            except KeyError:
                raise HTTPException(404,'Preview unavailable')
            try:
                with Image.open(path,formats=['PNG']) as im:
                    if im.width*im.height>25_000_000:
                        raise HTTPException(422,'Preview too large')
                    im.thumbnail((144,144),Image.Resampling.LANCZOS)
                    buf=io.BytesIO()
                    im.save(buf,format='PNG')
                return Response(buf.getvalue(),media_type='image/png',headers={'Cache-Control':'no-store'})
            except (OSError,ValueError,Image.DecompressionBombError):
                raise HTTPException(404,'Preview unavailable')
            finally:
                store.release_download(jid)
                previewing=None

    @app.get('/api/jobs/{jid}/result/{index}')
    def result(jid: str,index: int,download: bool=False):
        try:
            return LeasedFileResponse(store,jid,'result',index,download=download)
        except KeyError:
            raise HTTPException(404,'Result not ready')

    @app.get('/api/jobs/{jid}/zip')
    def archive(jid: str):
        try:
            return LeasedFileResponse(store,jid,'zip')
        except KeyError:
            raise HTTPException(404,'Job not found')
        except ValueError as exc:
            raise HTTPException(409,str(exc))
        except OSError:
            raise HTTPException(503,'Cannot create ZIP. Check free space and close open files, then retry.')

    @app.delete('/api/jobs/{jid}')
    def clear(jid: str):
        try:
            # A newly opened history tab may still be reading this thumbnail.
            # Wait only for this preview and never bypass active download leases.
            if previewing == jid and thumbnail_lock.acquire(timeout=1.0):
                try:
                    cleared=store.clear(jid)
                finally:
                    thumbnail_lock.release()
            else:
                cleared=store.clear(jid)
            if not cleared:
                raise HTTPException(409,'Wait for processing and downloads to finish.')
            return {'ok':True}
        except KeyError:
            raise HTTPException(404,'Job not found')

    app.mount('/static',StaticFiles(directory=static),name='static')
    return app

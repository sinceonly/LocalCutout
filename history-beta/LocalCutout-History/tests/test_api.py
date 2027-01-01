import io
import time
import threading
import zipfile
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from app.jobs import JobStore
from app.server import create_app
from test_jobs import photo, cutout


def finished(client,jid):
    for _ in range(200):
        result = client.get(f'/api/jobs/{jid}').json()
        if result['state']=='done':
            return result
        time.sleep(.01)
    raise AssertionError('timeout')


def test_http_batch_downloads_and_clear(tmp_path):
    store = JobStore(tmp_path, cutout)
    with TestClient(create_app(store), base_url="http://localhost") as client:
        assert client.get('/api/health').json()['app']=='local-cutout'
        assert client.get('/').status_code==200
        result = client.post('/api/jobs', data={'model':'birefnet-general-lite'}, files=[('files',('产品.jpg',photo(),'image/jpeg')),('files',('坏图.png',b'bad','image/png'))])
        assert result.status_code==200, result.text
        jid = result.json()['id']
        s = finished(client,jid)
        assert s['completed']==2
        assert s['items'][0]['state']=='done'
        assert s['items'][1]['state']=='failed'
        response = client.get(f'/api/jobs/{jid}/result/0')
        assert response.headers['content-type']=='image/png'
        with Image.open(io.BytesIO(response.content)) as im:
            assert im.size==(12,8)
            assert im.getchannel('A').getextrema()==(0,255)
        with zipfile.ZipFile(io.BytesIO(client.get(f'/api/jobs/{jid}/zip').content)) as archive:
            assert archive.namelist()==['产品.png']
        assert client.get(f'/api/jobs/{jid}/result/99').status_code==404
        assert client.get('/api/jobs/does-not-exist').status_code==404
        assert client.delete(f'/api/jobs/{jid}').status_code==200
        assert client.get(f'/api/jobs/{jid}').status_code==404


@pytest.mark.parametrize('headers,expected', [({'origin':'https://evil.example'},403),({'host':'evil.example'},400),({'content-length':str(50*20*1024*1024+1024*1024+1)},413)])
def test_unsafe_requests_rejected(tmp_path,headers,expected):
    with TestClient(create_app(JobStore(tmp_path,cutout)), base_url="http://localhost") as client:
        response = client.post('/api/jobs',headers=headers,files={'files':('x.png',photo(),'image/png')})
        assert response.status_code==expected


def test_invalid_inputs_and_same_origin(tmp_path):
    with TestClient(create_app(JobStore(tmp_path,cutout)), base_url="http://localhost") as client:
        assert client.post('/api/jobs',data={'model':'cloud'},files={'files':('x.png',photo())}).status_code==422
        assert client.post('/api/jobs').status_code==422
        assert client.post('/api/jobs',files=[('files',('x.png',photo()))]*51).status_code==422
        result = client.post('/api/jobs',headers={'origin':'http://localhost'},files={'files':('x.png',photo())})
        assert result.status_code==200
        jid = result.json()['id']
        finished(client,jid)
        assert client.delete(f'/api/jobs/{jid}',headers={'origin':'https://evil.example'}).status_code==403


def test_cannot_delete_active_batch(tmp_path):
    entered, release = threading.Event(), threading.Event()
    def blocking(src,dst,model):
        entered.set()
        release.wait(2)
        cutout(src,dst,model)
    with TestClient(create_app(JobStore(tmp_path,blocking)), base_url="http://localhost") as client:
        jid = client.post('/api/jobs',files={'files':('x.png',photo())}).json()['id']
        assert entered.wait(1)
        assert client.delete(f'/api/jobs/{jid}').status_code==409
        release.set()
        assert finished(client,jid)['completed']==1


def test_streamed_upload_does_not_rebuild_entire_batch_in_memory(tmp_path):
    import asyncio,tracemalloc,json
    block=photo()+b'\0'*(4*1024*1024)
    parts=[]
    for i in range(6):
        parts.append(f'--BOUNDARY\r\nContent-Disposition: form-data; name="files"; filename="{i}.png"\r\nContent-Type: image/png\r\n\r\n'.encode()+block+b'\r\n')
    body=b''.join(parts)+b'--BOUNDARY--\r\n'
    store=JobStore(tmp_path,cutout)
    app=create_app(store)
    async def request():
        offset=0
        messages=[]
        async def receive():
            nonlocal offset
            chunk=body[offset:offset+65536];offset+=len(chunk)
            return {'type':'http.request','body':chunk,'more_body':offset<len(body)}
        async def send(message):messages.append(message)
        scope={'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':'POST','scheme':'http','path':'/api/jobs','raw_path':b'/api/jobs','query_string':b'','root_path':'','server':('127.0.0.1',8765),'client':('127.0.0.1',12345),'headers':[(b'host',b'127.0.0.1:8765'),(b'content-type',b'multipart/form-data; boundary=BOUNDARY'),(b'content-length',str(len(body)).encode())]}
        await app(scope,receive,send)
        assert messages[0]['status']==200
    tracemalloc.start()
    try:
        asyncio.run(request())
        _,peak=tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop();store.shutdown()
    assert peak<20*1024*1024, f'upload allocated {peak} bytes for a 24 MiB batch'


def test_inflight_uploads_are_admitted_before_reading_body(tmp_path):
    import asyncio
    store=JobStore(tmp_path,cutout)
    app=create_app(store)
    body=b'--X\r\nContent-Disposition: form-data; name="files"; filename="image.png"\r\nContent-Type: image/png\r\n\r\n'+photo()+b'\r\n--X--\r\n'
    async def scenario():
        release=asyncio.Event()
        async def one(block=False,forbid_read=False):
            sent=[]
            async def receive():
                if forbid_read:raise AssertionError('saturated uploads must be rejected before reading')
                if block:await release.wait()
                return {'type':'http.request','body':body,'more_body':False}
            async def send(message):sent.append(message)
            scope={'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':'POST','scheme':'http','path':'/api/jobs','raw_path':b'/api/jobs','query_string':b'','root_path':'','server':('127.0.0.1',8765),'client':('127.0.0.1',12345),'headers':[(b'host',b'127.0.0.1:8765'),(b'content-type',b'multipart/form-data; boundary=X')]}
            await app(scope,receive,send)
            return sent[0]['status']
        uploading=[asyncio.create_task(one(block=True)) for _ in range(3)]
        await asyncio.sleep(.01)
        try:
            assert await one(forbid_read=True)==429
        finally:
            release.set()
            assert await asyncio.gather(*uploading)==[200,200,200]
    try:asyncio.run(scenario())
    finally:store.shutdown()


def test_edge_mode_roundtrip_and_invalid_mode(tmp_path):
    with TestClient(create_app(JobStore(tmp_path,cutout)), base_url='http://localhost') as client:
        result=client.post('/api/jobs',data={'model':'birefnet-general-lite','edge':'clean'},files={'files':('a.png',photo())})
        assert result.status_code==200
        assert finished(client,result.json()['id'])['edge']=='clean'
        bad=client.post('/api/jobs',data={'edge':'unknown'},files={'files':('a.png',photo())})
        assert bad.status_code==422



def test_delete_during_preview_respects_downloads(tmp_path,monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    store=JobStore(tmp_path,cutout)
    with TestClient(create_app(store),base_url='http://localhost') as client:
        jid=client.post('/api/jobs',files={'files':('image.png',photo(),'image/png')}).json()['id']
        finished(client,jid)
        path='/api/jobs/'+jid
        store.download_path(jid,'result',0)
        try:
            assert client.delete(path).status_code==409
        finally:
            store.release_download(jid)
        started,finish=threading.Event(),threading.Event()
        original=Image.Image.thumbnail
        def busy(self,*args,**kwargs):
            started.set()
            assert finish.wait(3)
            return original(self,*args,**kwargs)
        monkeypatch.setattr(Image.Image,'thumbnail',busy)
        with ThreadPoolExecutor(max_workers=2) as pool:
            thumb=pool.submit(client.get,path+'/thumbnail/0')
            assert started.wait(3)
            delete=pool.submit(client.delete,path)
            try:
                time.sleep(.12)
                assert not delete.done()
            finally:
                finish.set()
            assert thumb.result().status_code==200
            assert delete.result().status_code==200
            assert client.get(path).status_code==404

def test_free_rejects_other_models(tmp_path):
    with TestClient(create_app(JobStore(tmp_path,cutout)),base_url='http://localhost') as c:
        for name in ['birefnet-general','birefnet-portrait','isnet-anime']:
            assert c.post('/api/jobs',data={'model':name},files={'files':('x.png',photo())}).status_code==422
        assert c.get('/api/models').status_code==404

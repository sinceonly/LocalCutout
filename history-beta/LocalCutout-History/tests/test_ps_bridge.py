from fastapi.testclient import TestClient
from app.server import create_app
from app.jobs import JobStore
from app import ps_bridge as ps,engine
from test_jobs import cutout
import time,sys,threading
from types import SimpleNamespace
from PIL import Image

def test_plugin(tmp_path,monkeypatch):
    monkeypatch.setenv('CUTOUT_DATA_DIR',str(tmp_path))
    store=JobStore(tmp_path/'history',cutout)
    def infer(src,dst,model,progress,**kwargs):
        assert Image.open(src).size==(3,2)
        assert kwargs['compute']=='cpu'
        progress({'phase':'inference'})
        dst.write_bytes(bytes(range(6)))
    monkeypatch.setattr(ps,'remove_image',infer)
    with TestClient(create_app(store),base_url='http://localhost') as c:
        path='/api/ps/v1'
        assert c.get(path+'/status').status_code==401
        (tmp_path/'ps-pair.txt').write_text('a'*32)
        headers={'x-pair':'a'*32,'origin':'null'}
        key=c.post(path+'/pair',headers=headers).json()['token']
        assert c.post(path+'/pair',headers=headers).status_code==403
        c.headers.update({'Authorization':'Bearer '+key,'Origin':'null'})
        assert c.post('/api/preparation/retry').status_code==403
        url=path+'/jobs?w=3&h=2&c=4'
        assert c.post(url,content=b'0').status_code==422
        jid=c.post(url,content=bytes(24)).json()['id']
        p=path+'/jobs/'+jid
        for _ in range(200):
            if c.get(p).json()['phase']=='done':break
            time.sleep(.01)
        assert c.get(p+'/mask').content==bytes(range(6))
        assert not list(tmp_path.glob('ps-*/*'))
        assert not store._jobs
        assert c.delete(p).status_code==200
        assert c.get(p).status_code==404
        monkeypatch.setattr(ps,'memory_ok',lambda:False)
        assert c.post(url,content=bytes(24)).status_code==409

def test_mask_no_double_alpha(tmp_path,monkeypatch):
    src=tmp_path/'input.png';dst=tmp_path/'test.mask'
    Image.new('RGBA',(3,2),(120,30,4,128)).save(src)
    monkeypatch.setitem(sys.modules,'onnxruntime',SimpleNamespace())
    monkeypatch.setitem(sys.modules,'rembg',SimpleNamespace(new_session=None,remove=lambda im,**kw:Image.new('L',im.size,255)))
    monkeypatch.setattr(engine,'_sessions',{('birefnet-general-lite','cpu'):(object(),'CPU','cached')})
    engine.infer_local(src,dst,'birefnet-general-lite')
    assert dst.read_bytes()==bytes([255]*6)

def test_idle_release_only_current_timer(monkeypatch):
    calls=[]
    monkeypatch.setattr(engine,'stop_engine',lambda:calls.append(1))
    monkeypatch.setattr(engine,'_idle_timer',object())
    engine._expire()
    assert not calls
    monkeypatch.setattr(engine,'_idle_timer',threading.current_thread())
    engine._expire()
    assert calls==[1]

import sys
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from PIL import Image,ImageChops
from app import engine
from app.jobs import JobStore
from app.server import create_app
from app.edges import compose_cutout
from test_api import finished
from test_jobs import cutout,photo

@pytest.mark.parametrize('mode',['natural','clean'])
def test_alpha_unchanged_input(mode):
    im=Image.new('RGBA',(350,600),(30,70,99,150))
    mask=Image.new('L',im.size,128)
    out=compose_cutout(im,mask,mode)
    assert im.getpixel((0,0))==(30,70,99,150)
    assert mask.getpixel((0,0))==128
    assert out.getpixel((1,1))[:3]==(30,70,99)
    if mode=='natural':
        assert out.getchannel('A').tobytes()==ImageChops.multiply(im.getchannel('A'),mask).tobytes()

@pytest.mark.parametrize('choice',['source','72','300','999','-1'])
def test_http_resolution(tmp_path,choice):
    s=JobStore(tmp_path,cutout,persistent=True)
    with TestClient(create_app(s),base_url='http://localhost') as c:
        response=c.post('/api/jobs',data={'dpi':choice},files={'files':('x.png',photo(),'image/png')})
        if choice not in ('source','72','300'):
            assert response.status_code==422
            assert s.history()['total']==0
            return
        j=response.json()['id']
        assert finished(c,j)['dpi']==choice
    s=JobStore(tmp_path,cutout,persistent=True)
    try:assert s.status(j)['dpi']==choice
    finally:s.shutdown()

@pytest.mark.parametrize('choice',['source','72','300'])
def test_forced_dpi(tmp_path,monkeypatch,choice):
    src=tmp_path/'in.png'
    out=tmp_path/'out.png'
    Image.new('RGBA',(32,19),(10,20,30,150)).save(src,dpi=(144,144))
    monkeypatch.setitem(sys.modules,'onnxruntime',SimpleNamespace())
    monkeypatch.setitem(sys.modules,'rembg',SimpleNamespace(new_session=None,remove=lambda im,**kw:Image.new('L',im.size,255)))
    model='birefnet-general-lite'
    monkeypatch.setattr(engine,'_sessions',{(model,'cpu'):(object(),'CPU','test')})
    engine.infer_local(src,out,model,resolution=choice)
    with Image.open(out) as result:
        expected=144 if choice=='source' else int(choice)
        assert result.info['dpi']==pytest.approx((expected,expected),abs=.03)
        assert result.size==(32,19) and result.getpixel((0,0))==(10,20,30,150)


def test_silent_worker_timeout():
    import subprocess
    proc=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'],stdout=subprocess.PIPE,text=True)
    try:
        with pytest.raises(RuntimeError,match='timed out'):
            engine.read_reply(proc,timeout=.15)
        proc.wait(timeout=3)
    finally:
        proc.kill()
        proc.wait()
        proc.stdout.close()


def test_completed_worker_not_killed_later():
    import subprocess,time
    proc=subprocess.Popen([sys.executable,'-u','-c','import time; print(\'{"ok":true}\');time.sleep(5)'],stdout=subprocess.PIPE,text=True)
    try:
        assert engine.read_reply(proc,timeout=.6)['ok']
        time.sleep(.7)
        assert proc.poll() is None
    finally:
        proc.kill()
        proc.wait()
        proc.stdout.close()


def test_rotated_non_square_dpi(tmp_path,monkeypatch):
    src=tmp_path/'in.jpg'
    dst=tmp_path/'out.png'
    exif=Image.Exif()
    exif[274]=6
    Image.new('RGB',(39,19),'white').save(src,exif=exif,dpi=(100,200))
    monkeypatch.setitem(sys.modules,'onnxruntime',SimpleNamespace())
    monkeypatch.setitem(sys.modules,'rembg',SimpleNamespace(new_session=None,remove=lambda im,**kw:Image.new('L',im.size,255)))
    model='birefnet-general-lite'
    monkeypatch.setattr(engine,'_sessions',{(model,'cpu'):(object(),'CPU','test')})
    engine.infer_local(src,dst,model)
    with Image.open(dst) as im:
        assert im.size==(19,39)
        assert im.info['dpi']==pytest.approx((200,100),abs=.03)


def test_clean_strip_boundaries_match_reference(monkeypatch):
    from PIL import ImageFilter
    import numpy as np
    import pymatting
    rng=np.random.default_rng(123)
    h,w=680,1024
    im=Image.fromarray(rng.integers(0,256,(h,w,4),dtype=np.uint8))
    raw=np.zeros((h,w),dtype=np.uint8)
    raw[:,205:800]=rng.integers(0,256,(h,595),dtype=np.uint8)
    raw[:,800:]=255
    mask=Image.fromarray(raw)
    fg=rng.uniform(-.1,1.1,(h,w,3)).astype(np.float32)
    monkeypatch.setattr(pymatting,'estimate_foreground_ml',lambda *args:fg)
    out=compose_cutout(im,mask,'clean')
    smooth=mask.filter(ImageFilter.GaussianBlur(.4)).point([max(0,min(255,round((v-127.5)*1.08+127.5))) for v in range(256)])
    boundary=(np.asarray(smooth)>0)&(np.asarray(smooth)<255)
    expected=np.array(im)
    expected[:,:,:3][boundary]=np.clip(np.round(fg*255),0,255).astype('uint8')[boundary]
    expected[:,:,3]=np.asarray(ImageChops.multiply(im.getchannel('A'),smooth))
    assert np.array_equal(np.asarray(out),expected)


def test_worker_windows_metrics(monkeypatch,capsys):
    import ctypes
    from app import worker
    def fake_info(handle,p,size):
        assert size==8+8*ctypes.sizeof(ctypes.c_size_t)
        p._obj.peak=1024**2*909
        p._obj.current=1024**2*421
        return True
    monkeypatch.setattr(worker,'os',SimpleNamespace(name='nt'))
    monkeypatch.setattr(ctypes,'windll',SimpleNamespace(psapi=SimpleNamespace(GetProcessMemoryInfo=fake_info)),raising=False)
    worker.log_memory()
    assert 'current_MiB=421 peak_MiB=909' in capsys.readouterr().err

import pytest
from PIL import Image
from app import engine, ps_memory as ram
from app.server import create_app
from fastapi.testclient import TestClient

@pytest.mark.parametrize('free,pixels,auto,allowed',[
    (None, 1, True, False), (511,1,True,False),
    (640,1920000,True,True), (640,25000000,True,False),
    (1024,1920000,False,False), (2048,25000000,False,True),
])
def test_budget(monkeypatch,free,pixels,auto,allowed):
    monkeypatch.setattr(ram,'available',lambda: None if free is None else free*1024**2)
    if allowed:
        ram.check(pixels,auto)
    else:
        with pytest.raises(ram.MemoryLimit):
            ram.check(pixels,auto)

def test_api_admission(tmp_path,monkeypatch):
    import threading
    monkeypatch.setattr(engine,"_engine_closing",threading.Event())
    monkeypatch.setenv('CUTOUT_DATA_DIR',str(tmp_path))
    (tmp_path/'ps-device.key').write_text('b'*64)
    monkeypatch.setattr(ram,'available',lambda: 768*1024**2)
    with TestClient(create_app(),base_url='http://localhost',headers={'authorization':'Bearer '+'b'*64,'x-localcutout-panel':'2.0'}) as c:
        api='/api/ps/v1/'
        status=c.get(api+'status').json()
        assert status['memory'] and not status['aiMemory']
        assert 1920000<status['quickPixels']<25000000
        assert c.post(api+'jobs?w=5000&h=5000&c=4&auto=true').status_code==409
        assert c.post(api+'jobs?w=100&h=100&c=4&auto=false').status_code==409
        monkeypatch.setattr(ram,'available',lambda:None)
        assert c.get(api+'status').json()['memoryKnown'] is False
        assert c.post(api+'jobs?w=100&h=100&c=4&auto=true').status_code==409

@pytest.mark.parametrize('mode',['white','complex','force','drop'])
def test_worker_low_ram(tmp_path,monkeypatch,mode):
    from PIL import ImageDraw
    values=iter([768,400] if mode=='drop' else [768,768])
    monkeypatch.setattr(ram,'available',lambda:next(values)*1024**2)
    source=tmp_path/'input.png'
    im=Image.new('RGB',(600,600),'white' if mode=='white' else 'blue')
    ImageDraw.Draw(im).rectangle((100,100,500,500),fill='black')
    im.save(source)
    target=tmp_path/('out.mask' if mode=='force' else 'auto.mask')
    events=[]
    def run():
        engine.infer_local(source,target,'birefnet-general-lite',events.append)
    if mode=='white':
        run()
        assert events[-1]['route']=='white' and target.stat().st_size==360000
    else:
        with pytest.raises(ram.MemoryLimit,match='AI needs'):
            run()
        assert not target.exists()
    assert 'model_loading' not in events and 'inference' not in events

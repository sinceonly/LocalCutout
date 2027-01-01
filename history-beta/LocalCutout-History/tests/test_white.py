from PIL import Image,ImageDraw
from app.white import white_mask
from app.acceleration import thread_limit
from app import engine
import os

def test_white(tmp_path):
    im=Image.new('RGB',(128,128),'white')
    draw=ImageDraw.Draw(im)
    draw.rectangle((30,30,90,90),fill='black')
    draw.rectangle((45,45,55,55),fill='white')
    draw.line((29,30,29,90),fill=(127,127,127))
    src=tmp_path/'input.png';dst=tmp_path/'auto.mask'
    im.save(src)
    events=[]
    engine.infer_local(src,dst,'birefnet-general-lite',events.append)
    assert {'phase':'white_done','route':'white'} in events and 'model_loading' not in events
    m=Image.frombytes('L',im.size,dst.read_bytes())
    assert [m.getpixel(pt) for pt in [(0,0),(29,42),(35,35),(50,50)]]==[0,128,255,255]
    draw.rectangle((10,10,18,18),fill=(215,215,215))
    assert white_mask(im) is None

def test_reject():
    for bg,fg in [('gray','black'),('white',(223,223,223)),('white',(0,0,0,100)),('white','white')]:
        im=Image.new('RGBA',(128,128),bg)
        ImageDraw.Draw(im).ellipse((24,24,88,88),fill=fg)
        assert white_mask(im) is None

def test_limit(monkeypatch):
    for n,expected in [(4,2),(12,4),(32,4)]:
        monkeypatch.setattr(os,'cpu_count',lambda:n)
        assert thread_limit('birefnet-general-lite')==expected


def test_solid_edge_with_53_levels_of_contrast():
    im=Image.new('RGBA',(128,128),'white')
    ImageDraw.Draw(im).ellipse((24,24,88,88),fill=(202,202,202))
    m=white_mask(im)
    assert m.getpixel((56,56))==255 and m.getpixel((0,0))==0

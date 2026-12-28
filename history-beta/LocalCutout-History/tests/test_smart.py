import io,time
from pathlib import Path
from types import SimpleNamespace
import pytest
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from app.white import white_mask
from app import engine,lite

def product(bg=250,fg=130,n=600):
    im=Image.new('RGB',(n,n),(bg,)*3)
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((n*.2,n*.2,n*.8,n*.8),n*.04,fill=(fg,)*3)
    d.rectangle((n*.37,n*.45,n*.63,n*.55),fill='white')
    return im

@pytest.mark.parametrize('bg',[255,250,244,238])
def test_backgrounds(bg):
    info={}
    mask=white_mask(product(bg),info)
    assert info['route']==('white' if bg==255 else 'neutral')
    assert mask.getpixel((10,10))==0 and mask.getpixel((300,300))==255
    assert mask.getbbox()==(120,120,481,481)

def test_jpeg():
    stream=io.BytesIO()
    product(249,135,1200).save(stream,'JPEG',quality=90)
    stream.seek(0)
    m=white_mask(Image.open(stream))
    assert m is not None and m.getpixel((600,600))==255 and m.getpixel((30,30))==0

@pytest.mark.parametrize('mode',['pale','soft','transparent','coloured','touching','shadow'])
def test_uncertain_goes_to_ai(mode):
    im=product()
    if mode=='pale':im=product(fg=232)
    if mode=='soft':im=im.filter(ImageFilter.GaussianBlur(7))
    if mode=='transparent':im.putalpha(220)
    if mode=='coloured':im=product(bg=215)
    if mode=='touching':ImageDraw.Draw(im).rectangle((0,10,130,210),fill='black')
    if mode=='shadow':ImageDraw.Draw(im).rectangle((120,481,480,535),fill=(240,)*3)
    info={}
    assert white_mask(im,info) is None and info.get('reason')

def test_worker_route(tmp_path):
    src=tmp_path/'input.png'
    product().save(src)
    out=tmp_path/'auto.mask'
    events=[]
    try:
        engine.remove_image(src,out,'birefnet-general-lite',events.append,compute='cpu')
        assert len(out.read_bytes())==600*600 and events[-1]['route']=='neutral'
        assert not any(x['phase']=='initializing' for x in events)
    finally:engine.stop_engine()

def test_adapter():
    class Fake:
        def get_inputs(self):return [SimpleNamespace(name='input')]
        def run(self,keys,data):
            assert data['input'].shape==(1,3,1024,1024)
            assert data['input'].dtype==np.float32
            return [np.array([[[[-5,5],[-5,5]]]],np.float32)]
    mask=lite.predict(Fake(),product())
    assert mask.size==(600,600) and mask.getpixel((0,300))==0 and mask.getpixel((599,300))==255

def test_force_and_auto(tmp_path,monkeypatch):
    import sys
    src=tmp_path/'input.png'
    monkeypatch.setitem(sys.modules,'onnxruntime',SimpleNamespace())
    monkeypatch.setitem(sys.modules,'rembg',SimpleNamespace(remove=lambda im,**kw:Image.new('L',im.size,190)))
    model='birefnet-general-lite'
    monkeypatch.setattr(engine,'_sessions',{(model,'cpu'):(object(),'CPU','test')})
    for filename,bg in [('out.mask',255),('auto.mask',195)]:
        product(bg).save(src)
        events=[]
        engine.infer_local(src,tmp_path/filename,model,events.append)
        assert 'inference' in events and ('white_check' in events)==(filename=='auto.mask')

def test_resampled_edge_and_enclosed_white_label():
    # A light outer row can be adjacent to a sharp, solid interior.
    im=product(255,140)
    draw=ImageDraw.Draw(im)
    draw.rounded_rectangle((120,120,480,480),24,outline=(222,)*3)
    draw.ellipse((290,290,310,310),fill=(140,)*3)
    layer=Image.new('RGBA',(800,850))
    layer.paste(im,(50,100))
    info={}
    mask=white_mask(layer,info)
    assert info=={'route':'white'}
    assert mask.getpixel((50,100))==0 and mask.getpixel((0,0))==0
    assert mask.getpixel((300,400))==255
    assert 0<mask.getpixel((170,400))<255
    assert mask.getpixel((175,400))==255

@pytest.mark.parametrize('mode',['soft','shadow','multiple'])
def test_light_rim_still_rejects_uncertain_shapes(mode):
    im=product(255,140)
    draw=ImageDraw.Draw(im)
    draw.rounded_rectangle((120,120,480,480),24,outline=(222,)*3)
    if mode=='soft':
        im=im.filter(ImageFilter.GaussianBlur(1.75))
    elif mode=='shadow':
        draw.rectangle((120,481,480,535),fill=(245,)*3)
    else:
        draw.rectangle((25,40,75,100),fill=(120,)*3)
    assert white_mask(im) is None

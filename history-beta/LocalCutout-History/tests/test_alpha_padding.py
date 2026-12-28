from PIL import Image, ImageDraw
import pytest
from app.white import white_mask
from app import engine

def jar(bg=250):
    im=Image.new('RGBA',(620,614),(0,0,0,0))
    d=ImageDraw.Draw(im)
    d.rectangle((1,1,618,612),fill=(bg,bg,bg,127))
    d.rectangle((2,2,617,611),fill=(bg,bg,bg,255))
    d.rounded_rectangle((74,243,543,545),20,fill='#a0a091')
    d.rounded_rectangle((74,144,543,237),7,fill='#898478')
    d.rectangle((193,321,410,343),fill='white')
    return im

@pytest.mark.parametrize('bg',[255,250,240])
@pytest.mark.parametrize('padding',[False,True])
def test_alpha_padding(bg,padding):
    im=jar(bg)
    if padding:
        larger=Image.new('RGBA',(1350,1500),(99,66,22,0))
        larger.paste(im,(73,211))
        im=larger
    original=im.tobytes()
    info={}
    mask=white_mask(im,info)
    assert mask.size==im.size and im.tobytes()==original
    assert info['route']==('white' if bg==255 else 'neutral')
    x,y=(73,211) if padding else (0,0)
    expected=white_mask(jar(bg).crop((2,2,618,612)).convert('RGB'))
    assert mask.crop((x+2,y+2,x+618,y+612)).tobytes()==expected.tobytes()
    assert mask.getbbox()==(x+74,y+144,x+544,y+546)
    assert mask.getpixel((x+280,y+332))==255

@pytest.mark.parametrize('alpha',[0,1,127,249,254])
def test_single_bad_pixel(alpha):
    im=jar().crop((2,2,618,612))
    im.putpixel((1,1),(250,250,250,alpha))
    assert white_mask(im) is not None

@pytest.mark.parametrize('kind',['glass','hole','outside','empty','isolated','shadow','background'])
def test_protect_subject(kind):
    im=jar()
    if kind=='glass': im.putalpha(160)
    if kind=='hole': im.putpixel((290,290),(45,70,90,100))
    if kind=='outside': im.putpixel((1,1),(20,70,30,170))
    if kind=='empty': im.putalpha(0)
    if kind=='isolated':
        im=Image.new('RGBA',im.size)
        ImageDraw.Draw(im).ellipse((120,95,470,480),fill='white')
    if kind=='shadow': ImageDraw.Draw(im).rectangle((72,545,550,580),fill=(240,240,240,255))
    if kind=='background': im=jar(155)
    assert white_mask(im) is None

def test_worker(tmp_path):
    source=tmp_path/'input.png'
    jar().save(source)
    target=tmp_path/'auto.mask'
    events=[]
    try:
        engine.remove_image(source,target,'birefnet-general-lite',events.append,compute='cpu')
        assert events[-1]['route']=='neutral' and target.stat().st_size==620*614
        assert not any(e['phase']=='initializing' for e in events)
    finally:engine.stop_engine()

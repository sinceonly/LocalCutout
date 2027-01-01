import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFilter
from test_jobs import photo, cutout, wait
from app.jobs import JobStore


def test_clean_mode_recovers_edge_colour_and_preserves_interior():
    from app.edges import compose_cutout
    mask = Image.new('L', (64, 64))
    ImageDraw.Draw(mask).ellipse((12, 12, 51, 51), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(0.8))
    alpha = np.asarray(mask, dtype=np.float32)/255
    foreground = np.array([230, 200, 180])
    background = np.array([90, 90, 90])
    pixels = np.round(alpha[:,:,None]*foreground+(1-alpha[:,:,None])*background).astype('uint8')
    image = Image.fromarray(pixels).convert('RGBA')
    before = compose_cutout(image, mask, 'natural')
    after = compose_cutout(image, mask, 'clean')
    band = (alpha>.2)&(alpha<.8)
    old_error = np.abs(np.asarray(before)[:,:,:3].astype(float)[band]-foreground).mean()
    new_error = np.abs(np.asarray(after)[:,:,:3].astype(float)[band]-foreground).mean()
    assert new_error < old_error/2
    assert after.getpixel((32,32)) == before.getpixel((32,32))
    assert after.size == image.size
    assert after.mode == 'RGBA'
    assert after.getchannel('A').getextrema() == (0,255)
    assert len(set(np.asarray(after.getchannel('A')).ravel())-{0,255}) > 5


def test_clean_mode_preserves_existing_source_transparency():
    from app.edges import compose_cutout
    image = Image.new('RGBA', (8,8), (220,210,200,128))
    mask = Image.new('L', (8,8), 255)
    assert compose_cutout(image, mask, 'clean').getpixel((3,3)) == (220,210,200,128)


def test_edge_setting_is_saved_and_validated(tmp_path):
    store=JobStore(tmp_path, cutout)
    try:
        jid=store.submit([('a.png',photo())], 'birefnet-general-lite', edge='clean')
        assert wait(store,jid)['edge'] == 'clean'
        with pytest.raises(ValueError):
            store.submit([('a.png',photo())], 'birefnet-general-lite', edge='invalid')
    finally:
        store.shutdown()


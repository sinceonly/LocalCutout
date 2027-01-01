"""Pixel-level PNG regression; substitute inference only, exercise real output path."""
import sys
from types import SimpleNamespace
from PIL import Image
from app import engine


def test_soft_edges_keep_rgb_without_double_darkening(tmp_path, monkeypatch):
    source, target = tmp_path/'source.png', tmp_path/'result.png'
    Image.new('RGBA', (3, 1), (220, 210, 200, 255)).save(source)
    mask = Image.new('L', (3, 1))
    mask.putdata([255, 128, 0])
    def remove(image, session, **kwargs):
        # Match rembg: the default composites RGB and alpha against transparent black;
        # only_mask exposes the prediction without changing image colour.
        if kwargs.get('only_mask'):
            return mask
        return Image.composite(image, Image.new('RGBA', image.size, 0), mask)
    monkeypatch.setitem(sys.modules, 'onnxruntime', SimpleNamespace())
    monkeypatch.setitem(sys.modules, 'rembg', SimpleNamespace(new_session=None, remove=remove))
    monkeypatch.setattr(engine, '_sessions', {('birefnet-general-lite','cpu'):(object(),'CPU','test cache')})
    engine.infer_local(source, target, 'birefnet-general-lite')
    with Image.open(target) as result:
        assert result.size == (3, 1)
        assert result.getpixel((0, 0)) == (220, 210, 200, 255)
        assert result.getpixel((1, 0)) == (220, 210, 200, 128)
        assert result.getpixel((2, 0))[3] == 0
        white = Image.new('RGBA', result.size, 'white')
        white.alpha_composite(result)
        assert white.getpixel((1, 0))[0] >= 237


def test_original_transparency_is_preserved(tmp_path, monkeypatch):
    source, target = tmp_path/'source.png', tmp_path/'result.png'
    Image.new('RGBA', (1, 1), (200, 150, 100, 128)).save(source)
    mask = Image.new('L', (1, 1), 128)
    def remove(image, session, **kwargs):
        if kwargs.get('only_mask'):
            return mask
        return Image.composite(image, Image.new('RGBA', image.size, 0), mask)
    monkeypatch.setitem(sys.modules, 'onnxruntime', SimpleNamespace())
    monkeypatch.setitem(sys.modules, 'rembg', SimpleNamespace(new_session=None, remove=remove))
    monkeypatch.setattr(engine, '_sessions', {('birefnet-general-lite','cpu'):(object(),'CPU','test cache')})
    engine.infer_local(source, target, 'birefnet-general-lite')
    with Image.open(target) as result:
        assert result.getpixel((0, 0)) == (200, 150, 100, 64)


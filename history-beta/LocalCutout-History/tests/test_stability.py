import threading
import zipfile
from pathlib import Path

import pytest
from app.jobs import JobStore
from test_jobs import photo, cutout, wait

MODEL = 'birefnet-general-lite'
FILES = [('花.jpg', photo(fmt='JPEG')), ('花.png', photo())]


def settled(store, jid):
    store._executor.submit(lambda: None).result(timeout=5)
    state = store.status(jid)
    assert state['state'] == 'done'
    assert state['completed'] == state['total']
    assert store.active_count() == 0
    return [i['state'] for i in state['items']]


def lock_png(monkeypatch):
    unlink = Path.unlink
    def locked(path, *args, **kwargs):
        if path.suffix == '.png':
            raise PermissionError('busy')
        return unlink(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'unlink', locked)


def test_locked_partial_and_following_batch(tmp_path, monkeypatch):
    def process(src, dst, model):
        if dst.name == '花.png':
            dst.write_bytes(b'partial')
            raise OSError('no space')
        cutout(src, dst, model)
    lock_png(monkeypatch)
    s = JobStore(tmp_path, process, persistent=True)
    try:
        j = s.submit(FILES, MODEL)
        assert settled(s,j) == ['failed','done']
        assert zipfile.ZipFile(s.zip_path(j)).namelist() == ['花_2.png']
        assert settled(s,s.submit([('next.png',photo())], MODEL)) == ['done']
    finally:
        s.shutdown()


def test_cancel_with_busy_file(tmp_path,monkeypatch):
    entered, release = threading.Event(), threading.Event()
    def process(src,dst,model):
        cutout(src,dst,model)
        entered.set()
        release.wait(3)
    lock_png(monkeypatch)
    s = JobStore(tmp_path,process,cancel_processor=release.set)
    try:
        j = s.submit(FILES,MODEL)
        assert entered.wait(2) and s.cancel(j)
        assert settled(s,j) == ['cancelled','cancelled']
    finally:
        release.set()
        s.shutdown()


@pytest.mark.parametrize('restart',[False,True])
def test_cached_zip_after_file_loss(tmp_path,restart):
    s=JobStore(tmp_path,cutout,persistent=True)
    j=s.submit(FILES,MODEL)
    wait(s,j)
    old=s.zip_path(j).read_bytes()
    s.result_path(j,0).unlink()
    if restart:
        s.shutdown()
        s=JobStore(tmp_path,cutout,persistent=True)
    try:
        with zipfile.ZipFile(s.zip_path(j)) as z:
            assert z.namelist()==['花_2.png']
        assert s.history()['items'][0]['success']==1
        assert any(p.read_bytes()==old for p in (tmp_path/j).glob('*.zip'))
    finally:
        s.shutdown()


def test_batch_guard(tmp_path,monkeypatch):
    s=JobStore(tmp_path,cutout,persistent=True)
    def crash(*args):
        raise RuntimeError('unexpected batch exception')
    monkeypatch.setattr(s,'_process_batch',crash,raising=False)
    try:
        assert settled(s,s.submit(FILES,MODEL))==['failed','failed']
    finally:
        s.shutdown()


def test_archive_failure_retries_and_keeps_cache(tmp_path,monkeypatch):
    s=JobStore(tmp_path,cutout,persistent=True)
    try:
        j=s.submit(FILES,MODEL)
        wait(s,j)
        target=s.zip_path(j)
        old=target.read_bytes()
        s.result_path(j,0).unlink()
        with monkeypatch.context() as m:
            def full(*args,**kwargs):
                raise OSError('disk full')
            m.setattr(zipfile.ZipFile,'write',full)
            with pytest.raises(OSError):
                s.zip_path(j)
        assert target.read_bytes()==old
        assert zipfile.ZipFile(s.zip_path(j)).namelist()==['花_2.png']
    finally:
        s.shutdown()


def test_missing_all_never_serves_cached_zip(tmp_path):
    s=JobStore(tmp_path,cutout,persistent=True)
    try:
        j=s.submit(FILES,MODEL)
        wait(s,j)
        target=s.zip_path(j)
        for i in range(2):
            s.result_path(j,i).unlink()
        with pytest.raises(ValueError):
            s.zip_path(j)
        assert target.is_file() and not s.history()['items'][0]['success']
    finally:
        s.shutdown()


@pytest.mark.parametrize('dpi',[72,300,None])
def test_export_preserves_resolution(tmp_path,monkeypatch,dpi):
    import sys
    from types import SimpleNamespace
    from PIL import Image
    from app import engine
    src,dst=tmp_path/'测试.png',tmp_path/'结果.png'
    Image.new('RGB',(12,8),'red').save(src,**({'dpi':(dpi,dpi)} if dpi else {}))
    monkeypatch.setitem(sys.modules,'onnxruntime',SimpleNamespace())
    monkeypatch.setitem(sys.modules,'rembg',SimpleNamespace(new_session=None,
        remove=lambda im,**kwargs: Image.new('L',im.size,128)))
    monkeypatch.setattr(engine,'_sessions',{(MODEL,'cpu'):(object(),'CPU','test')})
    engine.infer_local(src,dst,MODEL)
    with Image.open(dst) as out:
        assert out.size==(12,8) and out.getpixel((0,0))==(255,0,0,128)
        if dpi:
            assert out.info['dpi']==pytest.approx((dpi,dpi),abs=.03)
        else:
            assert 'dpi' not in out.info


def test_desktop_versions_are_consistent():
    import portable_bootstrap
    root = Path(__file__).resolve().parents[1]
    for name in ('run.py','launcher.ps1','app/server.py','app/static/index.html','app/static/index-zh.html'):
        assert portable_bootstrap.VERSION in (root/name).read_text(encoding='utf-8'), name

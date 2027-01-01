import io
import time
import threading
import zipfile
from pathlib import Path
import pytest
from PIL import Image
from app.jobs import JobStore


def photo(size=(12, 8), fmt='PNG'):
    stream = io.BytesIO()
    Image.new('RGB', size, 'red').save(stream, fmt)
    return stream.getvalue()


def cutout(source, target, model):
    assert model == 'birefnet-general-lite'
    with Image.open(source) as im:
        result = im.convert('RGBA')
        result.putpixel((0, 0), (0, 0, 0, 0))
        result.save(target)


def wait(store, jid):
    for _ in range(200):
        s = store.status(jid)
        if s['state'] == 'done':
            return s
        time.sleep(.01)
    raise AssertionError('job did not finish')


def test_batch_outputs_unique_names_transparency_and_zip(tmp_path):
    store = JobStore(tmp_path, cutout)
    jid = store.submit([('素材.jpg', photo()), ('素材.png', photo()), ('../素材.png', photo()), ('bad.jpg', b'bad')], 'birefnet-general-lite')
    s = wait(store, jid)
    assert s['completed'] == 4
    assert [x['state'] for x in s['items']] == ['done', 'done', 'done', 'failed']
    assert len({x['output_name'].casefold() for x in s['items']}) == 4
    for i in range(3):
        path = store.result_path(jid, i)
        assert path.resolve().is_relative_to(tmp_path.resolve())
        with Image.open(path) as im:
            assert im.size == (12, 8)
            assert im.mode == 'RGBA'
            assert im.getchannel('A').getextrema() == (0, 255)
    with zipfile.ZipFile(store.zip_path(jid)) as z:
        assert len(z.namelist()) == 3
        assert all('/' not in name and name.endswith('.png') for name in z.namelist())
    assert store.clear(jid)
    with pytest.raises(KeyError):
        store.status(jid)
    store.shutdown()


@pytest.mark.parametrize('files,model', [([], 'birefnet-general-lite'), ([('a.png',photo())]*51,'birefnet-general-lite'), ([('a.png',b'x'*(20*1024*1024+1))],'birefnet-general-lite'), ([('a.png',photo())],'cloud'), ([('a.gif',photo())],'birefnet-general-lite')])
def test_reject_invalid_batch(tmp_path, files, model):
    store = JobStore(tmp_path, cutout)
    with pytest.raises(ValueError):
        store.submit(files, model)
    store.shutdown()


def test_large_pixels_fail_without_running_model(tmp_path):
    def never(*args):
        raise AssertionError('oversized image reached model')
    store = JobStore(tmp_path, never)
    jid = store.submit([('huge.png', photo((5001,5000)))], 'birefnet-general-lite')
    s = wait(store, jid)
    assert s['items'][0]['state'] == 'failed'
    assert '25 MP' in s['items'][0]['error']
    store.shutdown()


def test_serial_processing_capacity_and_active_cleanup(tmp_path):
    entered, release = threading.Event(), threading.Event()
    def blocking(source,target,model):
        entered.set()
        assert release.wait(3)
        cutout(source,target,model)
    store = JobStore(tmp_path, blocking)
    first = store.submit([('1.png',photo())], 'birefnet-general-lite')
    assert entered.wait(1)
    second = store.submit([('2.png',photo())], 'birefnet-general-lite')
    third = store.submit([('3.png',photo())], 'birefnet-general-lite')
    assert store.status(second)['state'] == 'queued'
    assert not store.clear(first)
    store.cleanup(0)
    assert store.status(first)['state'] == 'running'
    with pytest.raises(ValueError):
        store.submit([('4.png',photo())], 'birefnet-general-lite')
    release.set()
    for jid in (first,second,third):
        assert wait(store,jid)['items'][0]['state'] == 'done'
    store.cleanup(0)
    with pytest.raises(KeyError):
        store.status(first)
    store.shutdown()


def test_model_failure_does_not_poison_later_job(tmp_path):
    attempts = iter([False, True])
    def processor(source,target,model):
        if not next(attempts):
            raise RuntimeError('network failed')
        cutout(source,target,model)
    store = JobStore(tmp_path, processor)
    jid = store.submit([('x.png',photo())], 'birefnet-general-lite')
    assert wait(store,jid)['items'][0]['state'] == 'failed'
    jid = store.submit([('x.png',photo())], 'birefnet-general-lite')
    assert wait(store,jid)['items'][0]['state'] == 'done'
    store.shutdown()


def test_inference_worker_exit_becomes_recoverable_error():
    import subprocess,sys
    from app.engine import read_reply
    child=subprocess.Popen([sys.executable,'-c','import os; os._exit(9)'],stdout=subprocess.PIPE,text=True)
    with pytest.raises(RuntimeError,match='memory'):
        read_reply(child)
    child.wait()


def test_shutdown_cancels_queued_batches(tmp_path):
    entered,release=threading.Event(),threading.Event()
    calls=[]
    def blocking(source,target,model):
        calls.append(source)
        entered.set()
        release.wait(3)
        cutout(source,target,model)
    store=JobStore(tmp_path,blocking)
    store.submit([('first.png',photo())],'birefnet-general-lite')
    assert entered.wait(1)
    store.submit([('queued.png',photo())],'birefnet-general-lite')
    try:
        store.shutdown(cancel_processor=release.set)
    finally:
        release.set()
    assert len(calls)==1


def test_stop_engine_interrupts_worker_while_inference_lock_is_held(monkeypatch):
    import subprocess,sys
    import app.engine as engine
    child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    monkeypatch.setattr(engine,'_worker_process',child)
    entered,stopped=threading.Event(),threading.Event()
    def reader():
        with engine._worker_lock:
            entered.set()
            try:engine.read_reply(child)
            except (RuntimeError,ValueError):pass
    reading=threading.Thread(target=reader)
    reading.start();assert entered.wait(1)
    stopper=threading.Thread(target=lambda:(engine.stop_engine(),stopped.set()))
    stopper.start()
    try:
        assert stopped.wait(1), 'shutdown is blocked by the inference-held lock'
    finally:
        if child.poll() is None:child.terminate()
        reading.join(3);stopper.join(3)


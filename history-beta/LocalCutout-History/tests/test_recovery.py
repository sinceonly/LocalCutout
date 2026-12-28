import json
import shutil
from types import SimpleNamespace
import pytest
from app.jobs import JobStore
from test_jobs import photo,cutout,wait

MODEL='birefnet-general-lite'


def test_malformed_history_isolated(tmp_path):
    s=JobStore(tmp_path,cutout,persistent=True)
    for field in ['created','name','valid']:
        j=s.submit([('花.png',photo())],MODEL)
        wait(s,j)
        p=tmp_path/j/'job.json'
        data=json.loads(p.read_text())
        if field=='created': del data['created']
        if field=='name': del data['items'][0]['name']
        p.write_text(json.dumps(data))
    s.shutdown()
    recovered=JobStore(tmp_path,cutout,persistent=True)
    assert recovered.history()['total']==1
    assert recovered.result_path(j,0).exists()
    recovered.shutdown()


def test_no_space_no_batch(tmp_path,monkeypatch):
    s=JobStore(tmp_path,cutout,persistent=True)
    monkeypatch.setattr(shutil,'disk_usage',lambda path:SimpleNamespace(free=0))
    try:
        with pytest.raises(ValueError,match='space'):
            s.submit([('x.png',photo())],MODEL)
        assert not list(tmp_path.iterdir())
    finally:s.shutdown()


def test_long_unicode_output(tmp_path):
    s=JobStore(tmp_path/('设计'*22),cutout)
    try:
        j=s.submit([('🎁'*80+ext,photo()) for ext in ('.png','.jpg')],MODEL)
        results=wait(s,j)['items']
        assert all(i['state']=='done' for i in results)
        assert len(set(i['output_name'] for i in results))==2
        assert all(len(str(s.result_path(j,i)).encode('utf-16le'))<=490 for i in range(2))
    finally:s.shutdown()


def test_staging_does_not_rename_original(tmp_path):
    s=JobStore(tmp_path,cutout)
    try:
        f=tmp_path/'photo.png'
        f.write_bytes(photo())
        with pytest.raises(ValueError):
            s.submit_staged([('a.png',f)],MODEL,'natural','cpu')
        j=s.submit_paths([('a.png',f)],MODEL)
        assert wait(s,j)['items'][0]['state']=='done' and f.exists()
        folder=tmp_path/'upload-test'
        folder.mkdir()
        tmp=folder/'0'
        tmp.write_bytes(photo())
        inode=tmp.stat().st_ino
        j=s.submit_staged([('b.png',tmp)],MODEL,'natural','cpu')
        assert wait(s,j)['items'][0]['state']=='done'
        assert not tmp.exists() and s.original_path(j,0).stat().st_ino==inode
    finally:s.shutdown()


def test_low_space_keeps_partial(tmp_path,monkeypatch):
    import portable_bootstrap as boot
    from test_bootstrap import Response
    target = tmp_path/'model.onnx'
    partial = target.with_suffix('.onnx.part')
    partial.write_bytes(b'old')
    monkeypatch.setattr(shutil,'disk_usage',lambda path:SimpleNamespace(free=1))
    with pytest.raises(ValueError,match='space'):
        boot.fetch_model(target,'https://example.test','0'*32,lambda _:None,lambda:False,lambda *a,**k:Response(b'data'))
    assert partial.read_bytes()==b'old'


def test_background_reuses_model(tmp_path,monkeypatch):
    import portable_bootstrap as boot
    import hashlib
    monkeypatch.setattr(boot,'MODEL_MD5',hashlib.md5(b'ok').hexdigest())
    monkeypatch.setattr(boot,'legacy_models',lambda:[])
    def never(*args,**kwargs):pytest.fail('unexpected download')
    monkeypatch.setattr(boot,'connect',never)
    path=tmp_path/'models-cache/models/birefnet-general-lite/birefnet-general-lite.onnx'
    path.parent.mkdir(parents=True)
    path.write_bytes(b'ok')
    boot.prepare_default(tmp_path,[],lambda event:None,lambda:False)
    boot.prepare_default(tmp_path,[],lambda event:None,lambda:False)


def test_automatic_connection_only_for_verified_peer(tmp_path,monkeypatch):
    from app import ps_bridge as ps
    from app.server import create_app
    from fastapi.testclient import TestClient
    monkeypatch.setenv('CUTOUT_DATA_DIR',str(tmp_path))
    path='/api/ps/v1/authorize/local'
    headers={'x-localcutout-panel':'2.0','origin':'null'}
    with TestClient(create_app(),base_url='http://localhost') as c:
        assert c.post(path,headers=headers).status_code==403
        monkeypatch.setattr(ps,'photoshop_peer',lambda req:True)
        assert c.post(path).status_code==403
        for extra in [{'origin':'https://other.test'},{'sec-fetch-site':'cross-site'},{'x-localcutout-panel':'1.8.6'}]:
            assert c.post(path,headers={**headers,**extra}).status_code==403
        key=c.post(path,headers=headers).json()['token']
        assert c.get('/api/ps/v1/status',headers={'Authorization':'Bearer '+key}).is_success
        monkeypatch.setattr(ps,'photoshop_peer',lambda req:False)
        assert c.post(path,headers=headers).status_code==403
        assert (tmp_path/'ps-device.key').read_text()==key


@pytest.mark.parametrize('available,expected',[(1,10),(8,60)])
def test_host_pressure_policy(monkeypatch,available,expected):
    import ctypes
    from pathlib import Path
    from app import engine
    def measure(data):
        data=ctypes.cast(data,ctypes.POINTER(ctypes.c_ulonglong))
        assert data[0]==64
        data[1]=32*1024**3
        data[2]=available*1024**3
        return True
    monkeypatch.setattr(ctypes,'windll',SimpleNamespace(kernel32=SimpleNamespace(GlobalMemoryStatusEx=measure)),raising=False)
    monkeypatch.setattr(engine,'os',SimpleNamespace(name='nt'))
    assert engine.idle_seconds(Path('result.png'))==expected
    assert engine.idle_seconds(Path('result.mask'))==(10 if expected==10 else 600)


def test_three_batches_of_fifty(tmp_path):
    import zipfile
    s=JobStore(tmp_path,cutout,persistent=True)
    try:
        data=[('主图.png',photo() if i%10 else b'bad') for i in range(50)]
        ids=[s.submit(data,MODEL) for _ in range(3)]
        s._executor.submit(lambda:None).result(timeout=60)
        for j in ids:
            status=s.status(j)
            assert status['completed']==50 and status['state']=='done'
            with zipfile.ZipFile(s.zip_path(j)) as archive:
                assert len(set(archive.namelist()))==45 and archive.testzip() is None
        assert s.active_count()==0
    finally:s.shutdown()
    s=JobStore(tmp_path,cutout,persistent=True)
    try:
        assert [j['success'] for j in s.history()['items']]==[45]*3
    finally:s.shutdown()

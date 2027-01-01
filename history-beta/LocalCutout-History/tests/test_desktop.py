import hashlib
import io
import threading
from pathlib import Path
from fastapi.testclient import TestClient
from PIL import Image
import portable_bootstrap as bootstrap
from app.server import create_app
from app.jobs import JobStore


def png():
    b=io.BytesIO();Image.new('RGB',(8,8),'white').save(b,'PNG');return b.getvalue()


def test_health_tracks_active_jobs_and_downloads(tmp_path):
    entered,release=threading.Event(),threading.Event()
    def process(src,dst,model):
        entered.set();release.wait(3)
        Image.open(src).convert('RGBA').save(dst,'PNG')
    store=JobStore(tmp_path,process)
    with TestClient(create_app(store),base_url='http://localhost') as client:
        assert client.get('/api/health').json().get('active_batches')==0
        jid=store.submit([('x.png',png())],'birefnet-general-lite')
        assert entered.wait(2)
        try:
            assert client.get('/api/health').json()['active_batches']==1
            store.download_path(jid,'original',0)
            try: assert client.get('/api/health').json()['active_downloads']==1
            finally: store.release_download(jid)
        finally: release.set()


def test_owned_workspace_uses_selected_directory(tmp_path,monkeypatch):
    monkeypatch.setenv('CUTOUT_DATA_DIR',str(tmp_path/'selected disk'/'data'))
    with TestClient(create_app(),base_url='http://localhost') as client:
        assert client.get('/api/health').status_code==200
        assert (tmp_path/'selected disk'/'data'/'history').is_dir()


def test_storage_environment_set_before_imports(tmp_path,monkeypatch):
    root=tmp_path/'D disk'/'拾影';root.mkdir(parents=True)
    import os
    for key in ('U2NET_HOME','REMBG_HOME','CUTOUT_DATA_DIR','NUMBA_CACHE_DIR','NUMBA_THREADING_LAYER','TEMP','TMP','TMPDIR','CUTOUT_INSTANCE_ID'):
        monkeypatch.setenv(key,os.environ.get(key,''))
    state=bootstrap.configure_storage(root)
    import os
    assert state==root/'data'
    assert Path(os.environ['REMBG_HOME'])==state/'models-cache'
    assert Path(os.environ['CUTOUT_DATA_DIR'])==state
    assert Path(os.environ['NUMBA_CACHE_DIR']).is_relative_to(state)
    assert os.environ.get('CUTOUT_INSTANCE_ID')==hashlib.sha256(str(root.resolve()).encode()).hexdigest()


def test_legacy_model_copy_verifies_and_preserves_source(tmp_path):
    source=tmp_path/'old'/'model.onnx';source.parent.mkdir();source.write_bytes(b'valid-model')
    target=tmp_path/'new'/'model.onnx'
    digest=hashlib.md5(source.read_bytes()).hexdigest()
    assert bootstrap.reuse_model([source],target,digest,lambda x:None,lambda:False)==target
    assert source.read_bytes()==target.read_bytes()==b'valid-model'


def test_bad_legacy_model_not_installed(tmp_path):
    source=tmp_path/'old.onnx';source.write_bytes(b'bad')
    target=tmp_path/'new'/'model.onnx'
    assert bootstrap.reuse_model([source],target,'0'*32,lambda x:None,lambda:False) is None
    assert not target.exists()
    assert source.read_bytes()==b'bad'


def test_model_copy_cancel_leaves_original_untouched(tmp_path):
    import pytest
    source=tmp_path/'old.onnx';source.write_bytes(b'valid')
    target=tmp_path/'new'/'model.onnx'
    with pytest.raises(bootstrap.Cancelled):
        bootstrap.reuse_model([source],target,hashlib.md5(b'valid').hexdigest(),lambda x:None,lambda:True)
    assert not target.exists()
    assert source.read_bytes()==b'valid'


def test_diagnostics_exports_only_known_logs(tmp_path,monkeypatch):
    import zipfile
    monkeypatch.setenv('CUTOUT_DATA_DIR',str(tmp_path))
    (tmp_path/'service-error.log').write_text('test error',encoding='utf-8')
    (tmp_path/'private.png').write_bytes(b'not a log')
    with TestClient(create_app(JobStore(tmp_path/'jobs')),base_url='http://localhost') as client:
        response=client.get('/api/diagnostics')
        assert response.status_code==200
        with zipfile.ZipFile(io.BytesIO(response.content)) as z:
            assert z.namelist()==['service-error.log']
            assert z.read('service-error.log')==b'test error'


def test_compute_choice_roundtrips_and_invalid_rejected(tmp_path):
    from test_jobs import cutout
    with TestClient(create_app(JobStore(tmp_path,cutout)),base_url='http://localhost') as c:
        invalid=c.post('/api/jobs',data={'compute':'invalid'},files={'files':('x.png',png(),'image/png')})
        assert invalid.status_code==422
        result=c.post('/api/jobs',data={'compute':'cpu'},files={'files':('x.png',png(),'image/png')})
        assert result.status_code==200
        assert c.get('/api/jobs/'+result.json()['id']).json()['compute']=='cpu'


def test_legacy_auto_request_is_stored_as_cpu(tmp_path):
    from test_jobs import cutout
    with TestClient(create_app(JobStore(tmp_path,cutout)),base_url='http://localhost') as c:
        result=c.post('/api/jobs',data={'compute':'auto'},files={'files':('x.png',png(),'image/png')})
        assert result.status_code==200
        assert c.get('/api/jobs/'+result.json()['id']).json()['compute']=='cpu'


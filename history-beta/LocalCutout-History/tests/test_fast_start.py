import json
import os
from pathlib import Path
from fastapi.testclient import TestClient
import portable_bootstrap as boot
from app.server import create_app
from app.jobs import JobStore
from test_jobs import photo,cutout


def test_service_becomes_available_before_model_preparation(tmp_path,monkeypatch):
    for key in ('CUTOUT_NO_BROWSER','CUTOUT_STOP_FILE','CUTOUT_PREPARATION_FILE'):monkeypatch.setenv(key,os.environ.get(key,''))
    events=[];state=tmp_path/'data';state.mkdir()
    monkeypatch.setattr(boot,'__file__',str(tmp_path/'portable_bootstrap.py'))
    monkeypatch.setattr(boot,'legacy_models',lambda:[])
    monkeypatch.setattr(boot,'configure_storage',lambda root:state)
    started=[False]
    class Server:
        def poll(self):return None
        def wait(self,timeout):return 0
    def popen(*args,**kwargs):started[0]=True;events.append('service');return Server()
    monkeypatch.setattr(boot.subprocess,'Popen',popen)
    monkeypatch.setattr(boot,'healthy',lambda:started[0])
    def emit(path,**data):events.append(data['phase'])
    monkeypatch.setattr(boot,'write_status',emit)
    def prepare(*args):
        assert 'web_ready' in events
        events.append('model')
        (state/'stop').touch()
    monkeypatch.setattr(boot,'prepare_default',prepare,raising=False)
    boot.main()
    assert events.index('service')<events.index('web_ready')<events.index('model')


def test_verified_unchanged_model_skips_full_hash(tmp_path,monkeypatch):
    target=tmp_path/'model.onnx';target.write_bytes(b'verified')
    stamp=tmp_path/'model-ready.json';digest='expected-digest'
    boot.remember_model(target,stamp,digest)
    assert boot.model_unchanged(target,stamp,digest)
    target.write_bytes(b'changed-content')
    assert not boot.model_unchanged(target,stamp,digest)
    assert not boot.model_unchanged(target,stamp,'different-digest')


def test_web_history_accessible_while_default_model_preparing(tmp_path,monkeypatch):
    monkeypatch.setenv('CUTOUT_PREPARATION_FILE',str(tmp_path/'status.json'))
    monkeypatch.setenv('CUTOUT_DATA_DIR',str(tmp_path))
    (tmp_path/'status.json').write_text(json.dumps({'phase':'downloading','message':'downloading'}))
    with TestClient(create_app(JobStore(tmp_path/'jobs',cutout)),base_url='http://localhost') as c:
        assert c.get('/').status_code==200
        assert c.get('/api/history').status_code==200
        assert c.get('/api/preparation').json()['phase']=='downloading'
        r=c.post('/api/jobs',files={'files':('x.png',photo(),'image/png')})
        assert r.status_code==409
        assert c.post('/api/preparation/retry',headers={'origin':'https://other.test'}).status_code==403
        assert c.post('/api/preparation/retry').status_code==200
        assert (tmp_path/'retry-model').exists()
        (tmp_path/'status.json').write_text(json.dumps({'phase':'ready','message':'ready'}))
        assert c.post('/api/jobs',files={'files':('x.png',photo(),'image/png')}).status_code==200


def test_background_model_error_preserves_web_available_status(tmp_path,monkeypatch):
    for key in ('CUTOUT_NO_BROWSER','CUTOUT_STOP_FILE','CUTOUT_PREPARATION_FILE'):monkeypatch.setenv(key,os.environ.get(key,''))
    state=tmp_path/'data';state.mkdir();events=[]
    monkeypatch.setattr(boot,'__file__',str(tmp_path/'portable_bootstrap.py'))
    monkeypatch.setattr(boot,'legacy_models',lambda:[])
    monkeypatch.setattr(boot,'configure_storage',lambda root:state)
    started=[False]
    class Server:
        def poll(self):return None
        def wait(self,timeout):return 0
    def popen(*a,**kw):started[0]=True;return Server()
    monkeypatch.setattr(boot.subprocess,'Popen',popen)
    monkeypatch.setattr(boot,'healthy',lambda:started[0])
    monkeypatch.setattr(boot,'write_status',lambda path,**data:events.append(data))
    def prepare(*a):
        (state/'stop').touch()
        raise TimeoutError('offline')
    monkeypatch.setattr(boot,'prepare_default',prepare)
    boot.main()
    assert events[-1]['phase']=='error'
    assert events[-1]['web_available'] is True


def test_web_retry_recovers_without_restarting_service(tmp_path,monkeypatch):
    for key in ('CUTOUT_NO_BROWSER','CUTOUT_STOP_FILE','CUTOUT_PREPARATION_FILE'):monkeypatch.setenv(key,os.environ.get(key,''))
    state=tmp_path/'data';state.mkdir();events=[];calls=[];started=[False]
    monkeypatch.setattr(boot,'__file__',str(tmp_path/'portable_bootstrap.py'))
    monkeypatch.setattr(boot,'legacy_models',lambda:[])
    monkeypatch.setattr(boot,'configure_storage',lambda root:state)
    class Server:
        def poll(self):return None
        def wait(self,timeout):return 0
    def popen(*a,**kw):started[0]=True;calls.append('server');return Server()
    monkeypatch.setattr(boot.subprocess,'Popen',popen)
    monkeypatch.setattr(boot,'healthy',lambda:started[0])
    def write(path,**data):
        events.append(data)
        if data['phase']=='error':(state/'retry-model').touch()
    monkeypatch.setattr(boot,'write_status',write)
    def prepare(*a):
        calls.append('prepare')
        if calls.count('prepare')==1:raise TimeoutError('offline')
        (state/'stop').touch()
    monkeypatch.setattr(boot,'prepare_default',prepare)
    boot.main()
    assert calls==['server','prepare','prepare']
    assert events[-1]['phase']=='ready'


def test_export_filename_and_preview_response_are_distinct(tmp_path):
    from test_jobs import wait
    store=JobStore(tmp_path,cutout)
    with TestClient(create_app(store),base_url='http://localhost') as c:
        jid=store.submit([('参考.png',photo())],'birefnet-general-lite');wait(store,jid)
        preview=c.get(f'/api/jobs/{jid}/result/0')
        assert preview.headers['content-disposition'].startswith('inline')
        saved=c.get(f'/api/jobs/{jid}/result/0?download=1')
        from urllib.parse import unquote
        assert '参考_cutout.png' in unquote(saved.headers['content-disposition'])
        assert saved.headers['content-disposition'].startswith('attachment')
        assert saved.headers['cache-control']=='no-store'


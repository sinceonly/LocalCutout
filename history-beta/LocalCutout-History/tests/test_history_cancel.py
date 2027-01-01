import threading,time,json
from app.jobs import JobStore
from test_jobs import photo,cutout,wait


def test_cancel_running_preserves_completed_and_later_queue(tmp_path):
    entered,release=threading.Event(),threading.Event();calls=[]
    def process(src,dst,model):
        calls.append(src.name)
        if len(calls)==2:
            entered.set();release.wait(3)
            raise RuntimeError('worker stopped')
        cutout(src,dst,model)
    store=JobStore(tmp_path,process,cancel_processor=release.set)
    jid=store.submit([('one.png',photo()),('two.png',photo()),('three.png',photo())],'birefnet-general-lite')
    assert entered.wait(2)
    later=store.submit([('later.png',photo())],'birefnet-general-lite')
    assert store.cancel(jid)
    state=wait(store,jid)
    assert state['cancelled']
    assert [x['state'] for x in state['items']]==['done','cancelled','cancelled']
    assert store.result_path(jid,0).is_file()
    assert store.zip_path(jid).is_file()
    assert wait(store,later)['items'][0]['state']=='done'
    store.shutdown()


def test_cancel_queued_does_not_stop_running(tmp_path):
    entered,release=threading.Event(),threading.Event();stops=[]
    def process(src,dst,model):entered.set();release.wait(3);cutout(src,dst,model)
    store=JobStore(tmp_path,process,cancel_processor=lambda:stops.append(1))
    first=store.submit([('first.png',photo())],'birefnet-general-lite');assert entered.wait(1)
    queued=store.submit([('queued.png',photo())],'birefnet-general-lite')
    try:
        assert store.cancel(queued)
        assert store.status(queued)['state']=='done'
        assert not stops
    finally:release.set()
    assert wait(store,first)['items'][0]['state']=='done'
    store.shutdown()


def test_persistent_history_recovers_result_and_original_after_restart(tmp_path):
    store=JobStore(tmp_path,cutout,persistent=True)
    jid=store.submit([('素材.png',photo())],'birefnet-general-lite');wait(store,jid)
    store.shutdown()
    recovered=JobStore(tmp_path,cutout,persistent=True)
    try:
        assert recovered.history()['items'][0]['id']==jid
        assert recovered.result_path(jid,0).is_file()
        assert recovered.original_path(jid,0).is_file()
        recovered.cleanup(0)
        assert recovered.status(jid)['items'][0]['state']=='done'
        assert recovered.clear(jid)
    finally:recovered.shutdown()
    again=JobStore(tmp_path,cutout,persistent=True)
    assert not again.history()['items']
    again.shutdown()


def test_interrupted_history_marks_unfinished_cancelled(tmp_path):
    store=JobStore(tmp_path,cutout,persistent=True)
    jid=store.submit([('x.png',photo())],'birefnet-general-lite');wait(store,jid);store.shutdown()
    p=tmp_path/jid/'job.json';meta=json.loads(p.read_text());meta['state']='running';meta['items'][0]['state']='running';p.write_text(json.dumps(meta))
    recovered=JobStore(tmp_path,cutout,persistent=True)
    assert recovered.status(jid)['cancelled']
    assert recovered.status(jid)['items'][0]['state']=='cancelled'
    assert recovered.active_count()==0
    recovered.shutdown()


def test_metadata_write_failure_does_not_leave_batch_running(tmp_path,monkeypatch):
    import app.jobs as jobs
    store=JobStore(tmp_path,cutout,persistent=True)
    original=jobs.save_job
    def fail_done(root,job):
        if any(i['state']=='done' for i in job['items']):raise OSError('disk full')
        original(root,job)
    monkeypatch.setattr(jobs,'save_job',fail_done)
    jid=store.submit([('x.png',photo())],'birefnet-general-lite')
    state=wait(store,jid)
    assert state['items'][0]['state']=='done'
    assert 'history_error' in state
    store.shutdown()


def test_cancel_route_history_and_lease_protected_delete(tmp_path):
    from fastapi.testclient import TestClient
    from app.server import create_app
    entered,release=threading.Event(),threading.Event()
    def process(src,dst,model):entered.set();release.wait(3);raise RuntimeError('stopped')
    store=JobStore(tmp_path,process,persistent=True,cancel_processor=release.set)
    with TestClient(create_app(store),base_url='http://localhost') as c:
        jid=store.submit([('x.png',photo())],'birefnet-general-lite');assert entered.wait(1)
        assert c.post(f'/api/jobs/{jid}/cancel',headers={'origin':'https://other.test'}).status_code==403
        assert c.post(f'/api/jobs/{jid}/cancel').status_code==200
        assert wait(store,jid)['cancelled']
        assert c.get('/api/history').json()['total']==1
        store.download_path(jid,'original',0)
        assert c.delete(f'/api/jobs/{jid}').status_code==409
        store.release_download(jid)
        assert c.delete(f'/api/jobs/{jid}').status_code==200
        assert c.get('/api/history').json()['total']==0
        assert c.post('/api/jobs/missing/cancel').status_code==404


def test_bad_history_path_is_not_restored(tmp_path):
    folder=tmp_path/('a'*32);folder.mkdir()
    (folder/'job.json').write_text(json.dumps({'id':folder.name,'total':1,'items':[{'index':0,'output_name':'../outside.png'}],'state':'done'}))
    store=JobStore(tmp_path,cutout,persistent=True)
    assert store.history()['total']==0
    store.shutdown()


def test_cancel_between_validation_and_worker_start_never_spawns(monkeypatch,tmp_path):
    import pytest
    from app import engine
    event=threading.Event()
    monkeypatch.setattr(engine,'validate_image',lambda source:event.set())
    monkeypatch.setattr(engine,'_worker_process',None)
    monkeypatch.setattr(engine,'_engine_closing',threading.Event())
    def forbidden(*args,**kwargs):raise AssertionError('cancelled work spawned a process')
    monkeypatch.setattr(engine.subprocess,'Popen',forbidden)
    with pytest.raises(RuntimeError,match='cancelled'):
        engine.remove_image(tmp_path/'source',tmp_path/'target','birefnet-general-lite',cancel_event=event)


def test_failed_zip_creation_never_cached_and_can_retry(tmp_path,monkeypatch):
    import pytest,zipfile
    store=JobStore(tmp_path,cutout,persistent=True)
    jid=store.submit([('x.png',photo())],'birefnet-general-lite');wait(store,jid)
    original=zipfile.ZipFile.write
    def disk_full(*a,**kw):raise OSError('disk full')
    monkeypatch.setattr(zipfile.ZipFile,'write',disk_full)
    with pytest.raises(OSError):store.zip_path(jid)
    assert not (tmp_path/jid/'results.zip').exists()
    monkeypatch.setattr(zipfile.ZipFile,'write',original)
    with zipfile.ZipFile(store.zip_path(jid)) as z:assert z.namelist()==['x.png']
    store.shutdown()


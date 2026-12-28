import hashlib
import io
import pytest
from portable_bootstrap import fetch_model

class Response(io.BytesIO):
    def __init__(self,data,status=200,headers=None):
        super().__init__(data);self.status=status;self.headers=headers or {'Content-Length':str(len(data))}

def test_model_resume_and_commit_only_after_checksum(tmp_path):
    payload=b'complete-model';target=tmp_path/'model.onnx'
    target.with_suffix('.onnx.part').write_bytes(payload[:5])
    def opener(request,timeout):
        assert request.get_header('Range')=='bytes=5-'
        return Response(payload[5:],206,{'Content-Range':f'bytes 5-{len(payload)-1}/{len(payload)}'})
    events=[]
    fetch_model(target,'https://example.test/model',hashlib.md5(payload).hexdigest(),events.append,lambda:False,opener)
    assert target.read_bytes()==payload
    assert not target.with_suffix('.onnx.part').exists()
    assert events[-1]['phase']=='cached'

def test_server_ignoring_range_restarts_cleanly(tmp_path):
    payload=b'full';target=tmp_path/'model.onnx'
    target.with_suffix('.onnx.part').write_bytes(b'old-part')
    fetch_model(target,'https://example.test/model',hashlib.md5(payload).hexdigest(),lambda e:None,lambda:False,lambda r,timeout:Response(payload))
    assert target.read_bytes()==payload

def test_incomplete_download_keeps_resume_without_final_model(tmp_path):
    target=tmp_path/'model.onnx'
    with pytest.raises(ValueError,match='Incomplete download'):
        fetch_model(target,'https://example.test/model','0'*32,lambda e:None,lambda:False,lambda r,timeout:Response(b'partial',headers={'Content-Length':'999'}))
    assert not target.exists()
    assert target.with_suffix('.onnx.part').read_bytes()==b'partial'

def test_bad_checksum_never_installed(tmp_path):
    target=tmp_path/'model.onnx'
    with pytest.raises(ValueError,match='verification failed'):
        fetch_model(target,'https://example.test/model','0'*32,lambda e:None,lambda:False,lambda r,timeout:Response(b'wrong'))
    assert not target.exists()
    assert not target.with_suffix('.onnx.part').exists()

def test_existing_model_verified_without_network(tmp_path):
    target=tmp_path/'model.onnx';target.write_bytes(b'complete')
    def no_network(*args,**kwargs):raise AssertionError('network should not be called')
    fetch_model(target,'https://example.test/model',hashlib.md5(b'complete').hexdigest(),lambda e:None,lambda:False,no_network)
    assert target.read_bytes()==b'complete'


def test_completed_part_after_cancel_promoted_without_network(tmp_path):
    payload=b'complete-model';target=tmp_path/'model.onnx'
    target.with_suffix('.onnx.part').write_bytes(payload)
    def no_network(*args,**kwargs):raise AssertionError('complete part must be verified locally')
    fetch_model(target,'https://example.test/model',hashlib.md5(payload).hexdigest(),lambda e:None,lambda:False,no_network)
    assert target.read_bytes()==payload


def test_range_416_discards_invalid_part_and_restarts_once(tmp_path):
    from urllib.error import HTTPError
    payload=b'complete-model';target=tmp_path/'model.onnx'
    target.with_suffix('.onnx.part').write_bytes(b'invalid old part')
    calls=[]
    def opener(request,timeout):
        calls.append(request.get_header('Range'))
        if len(calls)==1: raise HTTPError(request.full_url,416,'out of range',{},None)
        return Response(payload)
    fetch_model(target,'https://example.test/model',hashlib.md5(payload).hexdigest(),lambda e:None,lambda:False,opener)
    assert target.read_bytes()==payload
    assert calls==['bytes=16-',None]


def test_timeout_retries_keep_partial_and_reports_attempt(tmp_path,monkeypatch):
    import portable_bootstrap as b
    target=tmp_path/'model.onnx';calls=[];events=[]
    def fetch(*args,**kwargs):
        calls.append(1)
        if len(calls)==1:
            target.with_suffix('.onnx.part').write_bytes(b'partial')
            raise TimeoutError('read timed out')
        assert target.with_suffix('.onnx.part').read_bytes()==b'partial'
        return target
    monkeypatch.setattr(b,'fetch_model',fetch)
    result=b.prepare_model(target,'https://example.test/model','0'*32,events.append,lambda:False,wait=lambda n:None)
    assert result==target and len(calls)==2
    assert any(e['phase']=='retrying' and '2/5' in e['message'] for e in events)


def test_retry_during_blocked_connection_closes_late_response(tmp_path):
    import threading
    import portable_bootstrap as boot
    entered, release, closed = (threading.Event() for _ in range(3))
    class Late:
        def close(self):closed.set()
    def blocked(req,timeout):
        entered.set()
        release.wait(3)
        return Late()
    def retry():
        if entered.is_set():raise boot.RetryRequested()
        return False
    part=tmp_path/'model.onnx.part'
    part.write_bytes(b'checkpoint')
    try:
        with pytest.raises(boot.RetryRequested):
            boot.fetch_model(tmp_path/'model.onnx','https://example.test/model','0'*32,lambda e:None,retry,blocked)
    finally:
        release.set()
    assert closed.wait(2)
    assert part.read_bytes()==b'checkpoint'


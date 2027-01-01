from types import SimpleNamespace
import pytest
from app import acceleration

class Options:
    def __init__(self): self.config={}
    def add_session_config_entry(self,k,v):self.config[k]=v
ORT=SimpleNamespace(SessionOptions=Options,GraphOptimizationLevel=SimpleNamespace(ORT_DISABLE_ALL=0,ORT_ENABLE_ALL=99),ExecutionMode=SimpleNamespace(ORT_SEQUENTIAL=0))

class Session:
    def __init__(self,providers):self.inner_session=self;self.providers=providers;self.fallback_disabled=False
    def get_providers(self):return self.providers
    def disable_fallback(self):self.fallback_disabled=True


@pytest.mark.parametrize('mode', ['auto', 'cpu'])
def test_cpu_only_even_with_gpu_available(mode):
    ORT.get_available_providers=lambda:(_ for _ in ()).throw(AssertionError('must not probe GPU'))
    def factory(model,sess_opts,providers):
        assert providers==['CPUExecutionProvider']
        assert sess_opts.graph_optimization_level==99
        assert sess_opts.intra_op_num_threads==2
        assert sess_opts.config=={'session.intra_op.allow_spinning':'0','session.inter_op.allow_spinning':'0'}
        return Session(providers)
    session,backend,_=acceleration.create_session('model',mode,ORT,factory)
    assert backend=='CPU' and session.fallback_disabled


def test_unexpected_provider_fails_closed():
    with pytest.raises(RuntimeError):
        acceleration.create_session('model','cpu',ORT,lambda *a,**kw:Session(['DmlExecutionProvider']))


def test_legacy_auto_never_runs_gpu_and_reuses_cpu(tmp_path,monkeypatch):
    import sys
    from PIL import Image
    from app import engine
    src=tmp_path/'source.png';dst=tmp_path/'cutout.png'
    Image.new('RGBA',(2,2),(200,100,50,255)).save(src)
    gpu,cpu=object(),object();calls=[];events=[]
    def remove(image,session,**kwargs):
        calls.append(session)
        if session is gpu:raise RuntimeError('DML allocation failed')
        return Image.new('L',image.size,128)
    monkeypatch.setitem(sys.modules,'onnxruntime',SimpleNamespace())
    monkeypatch.setitem(sys.modules,'rembg',SimpleNamespace(new_session=None,remove=remove))
    monkeypatch.setattr(engine,'_sessions',{('birefnet-general-lite','auto'):(gpu,'DirectML','test')})
    monkeypatch.setattr(engine,'create_session',lambda model,mode,*a:(cpu,'CPU','compat'))
    engine.infer_local(src,dst,'birefnet-general-lite',events.append)
    engine.infer_local(src,dst,'birefnet-general-lite',events.append)
    assert calls==[cpu,cpu]
    timing=[e['stage_seconds'] for e in events if isinstance(e,dict) and 'stage_seconds' in e]
    assert len(timing)==2
    assert all(v>=0 for t in timing for v in t.values())
    assert Image.open(dst).getpixel((0,0))==(200,100,50,128)
    assert any(isinstance(e,dict) and e.get('backend')=='CPU' for e in events)


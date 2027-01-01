import io,json
from app import worker


def test_library_stdout_never_enters_protocol(monkeypatch):
    request={'source':'source.png','target':'target.png','model':'birefnet-general-lite'}
    inp=io.StringIO(json.dumps(request)+'\n'+json.dumps(request)+'\n')
    out,err=io.StringIO(),io.StringIO()
    monkeypatch.setattr(worker.sys,'stdin',inp)
    monkeypatch.setattr(worker.sys,'stdout',out)
    monkeypatch.setattr(worker.sys,'stderr',err)
    def infer(source,target,model,progress,**kwargs):
        print('EP Error: GPU failed, falling back to CPU')
        progress({'phase':'backend_ready','backend':'CPU'})
    monkeypatch.setattr(worker,'infer_local',infer)
    worker.main()
    replies=[json.loads(line) for line in out.getvalue().splitlines()]
    assert len(replies)==4
    assert [r.get('ok') for r in replies]==[None,True,None,True]
    assert 'EP Error' in err.getvalue()


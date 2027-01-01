import asyncio
import pytest
from app.jobs import JobStore
from app.server import LeasedFileResponse
from test_jobs import photo,cutout,wait


@pytest.mark.parametrize('kind',['result','zip','original'])
def test_clear_and_expiry_preserve_pending_download(tmp_path,kind):
    store=JobStore(tmp_path,cutout)
    jid=store.submit([('image.png',photo())],'birefnet-general-lite')
    wait(store,jid)
    response=LeasedFileResponse(store,jid,kind,0)
    assert not store.clear(jid)
    store.cleanup(0)
    assert store.status(jid)['completed']==1
    messages=[]
    async def send(message):messages.append(message)
    async def receive():return {'type':'http.request','body':b''}
    asyncio.run(response({'type':'http','method':'GET','headers':[]},receive,send))
    assert messages[0]['status']==200
    assert sum(len(m.get('body',b'')) for m in messages)>0
    assert store.clear(jid)
    store.shutdown()


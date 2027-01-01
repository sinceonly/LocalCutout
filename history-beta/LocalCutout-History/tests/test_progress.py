import io
import subprocess
import sys
import threading
from app.engine import read_reply
from app.jobs import JobStore
from test_jobs import photo, cutout, wait


def test_worker_reports_stages_before_final_reply():
    program = 'import json; print(json.dumps({"event":"progress","phase":"inference"})); print(json.dumps({"ok":True}))'
    child = subprocess.Popen([sys.executable, '-c', program], stdout=subprocess.PIPE, text=True)
    events = []
    try:
        assert read_reply(child, events.append)['ok']
        assert events == [{'event':'progress', 'phase':'inference'}]
    finally:
        child.wait()
        child.stdout.close()


def test_running_time_and_eta_available_after_success(tmp_path):
    entered, release = threading.Event(), threading.Event()
    count = 0
    def processor(source, target, model):
        nonlocal count
        count += 1
        if count == 2:
            entered.set()
            assert release.wait(3)
        cutout(source, target, model)
    store = JobStore(tmp_path, processor)
    jid = store.submit([('first.png',photo()), ('second.png',photo())], 'birefnet-general-lite')
    try:
        assert entered.wait(2)
        status = store.status(jid)
        assert status['elapsed_seconds'] >= 0
        assert status['current_elapsed_seconds'] >= 0
        assert status['eta_seconds'] is not None
        assert status['current_index'] == 1
        assert status['phase'] == 'inference'
    finally:
        release.set()
        wait(store, jid)
        store.shutdown()
    status = store.status(jid)
    assert status['eta_seconds'] == 0
    assert status['phase'] == 'done'


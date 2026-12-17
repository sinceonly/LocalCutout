"""Optional browser checks. Install playwright and its Chromium to run."""
import socket
import threading
import time
from contextlib import contextmanager
from pathlib import Path
import pytest
import uvicorn
from PIL import Image
from app.jobs import JobStore
from app.server import create_app
from test_jobs import photo,cutout
playwright = pytest.importorskip('playwright.sync_api')


@pytest.fixture(autouse=True)
def require_browser():
    with playwright.sync_playwright() as p:
        if not Path(p.chromium.executable_path).exists():
            pytest.skip('Chromium executable is not installed; browser checks unavailable')


@contextmanager
def local_server(root, processor=cutout):
    sock=socket.socket()
    sock.bind(('127.0.0.1',0))
    port=sock.getsockname()[1]
    sock.listen(16)
    server=uvicorn.Server(uvicorn.Config(create_app(JobStore(root,processor)),log_level='error'))
    thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True)
    thread.start()
    for _ in range(200):
        if server.started:break
        time.sleep(.01)
    assert server.started
    try:yield f'http://127.0.0.1:{port}'
    finally:
        server.should_exit=True
        thread.join(5)
        sock.close()


def test_browser_batch_download_refresh_and_new_selection(tmp_path):
    with local_server(tmp_path/'jobs') as url,playwright.sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1280,'height':960},accept_downloads=True)
        # Exercise the browser download fallback, not the native Save As dialog.
        page.add_init_script("window.showSaveFilePicker = undefined")
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        page.locator('#files').set_input_files([{'name':'产品.png','mimeType':'image/png','buffer':photo()},{'name':'bad.png','mimeType':'image/png','buffer':b'bad'}])
        assert page.locator('.card').count()==2
        page.locator('#start').click()
        page.wait_for_function("document.querySelector('#progress-text').textContent.includes('Finished')")
        assert page.locator('.badge.done').count()==1
        assert page.locator('.badge.failed').count()==1
        with page.expect_download() as download:
            page.locator('#download-all').click()
        target=tmp_path/'results.zip'
        download.value.save_as(target)
        assert target.stat().st_size>0
        page.reload()
        page.wait_for_selector('.badge.done')
        assert page.locator('.card').count()==2
        page.locator('#backdrop').select_option('dark')
        assert page.locator('.output.dark').count()==2
        page.locator('#files').set_input_files({'name':'new.png','mimeType':'image/png','buffer':photo()})
        # A new, unsubmitted selection must not restore the old job on reload.
        assert page.evaluate("localStorage.getItem('cutout-job')") is None
        page.reload()
        assert page.locator('.card').count()==0
        page.locator('#files').set_input_files({'name':'最后.png','mimeType':'image/png','buffer':photo()})
        page.locator('#start').click()
        page.wait_for_selector('.badge.done')
        assert page.locator('.output img').evaluate('(img)=>img.complete && img.naturalWidth>0')
        page.locator('#clear').click()
        page.wait_for_function("document.querySelectorAll('.card').length===0")
        assert not errors
        browser.close()


def test_browser_shows_elapsed_and_unknown_eta_while_first_image_runs(tmp_path):
    entered, release = threading.Event(), threading.Event()
    def slow(source, target, model):
        entered.set()
        assert release.wait(15)
        cutout(source, target, model)
    try:
        with local_server(tmp_path/'jobs', slow) as url, playwright.sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
            page = browser.new_page()
            page.goto(url)
            page.locator('#files').set_input_files({'name':'sample.png', 'mimeType':'image/png', 'buffer':photo()})
            page.locator('#start').click()
            assert entered.wait(3)
            page.wait_for_function("document.querySelector('#phase-text').textContent.includes('Image 1 / 1')")
            assert 'Estimate available' in page.locator('#timing-text').inner_text()
            assert 'Connected' in page.locator('#activity-text').inner_text()
            page.wait_for_function("!document.querySelector('#timing-text').textContent.includes('Current image 0 s')")
            release.set()
            page.wait_for_function("document.querySelector('#progress-text').textContent.includes('Finished')")
            assert 'Finished' in page.locator('#timing-text').inner_text()
            browser.close()
    finally:
        release.set()

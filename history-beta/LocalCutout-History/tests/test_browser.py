"""Optional browser checks. Install playwright and its Chromium to run."""
import os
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
        if not Path(os.environ.get("LC_BROWSER",p.chromium.executable_path)).exists():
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
        browser=p.chromium.launch(executable_path=os.environ.get("LC_BROWSER"),headless=True,args=['--no-sandbox'])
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
            browser = p.chromium.launch(executable_path=os.environ.get("LC_BROWSER"),headless=True, args=['--no-sandbox'])
            page = browser.new_page()
            page.goto(url)
            page.locator('#files').set_input_files({'name':'sample.png', 'mimeType':'image/png', 'buffer':photo()})
            page.locator('#start').click()
            assert entered.wait(3)
            page.wait_for_function("document.querySelector('#phase-text').textContent.includes('Image 1 / 1')")
            page.locator('#timing-text').scroll_into_view_if_needed()
            assert 'Estimate available' in page.locator('#timing-text').inner_text()
            assert 'Connected' in page.locator('#activity-text').inner_text()
            page.wait_for_function("!document.querySelector('#timing-text').textContent.includes('Current image 0 s')")
            release.set()
            page.wait_for_function("document.querySelector('#progress-text').textContent.includes('Finished')")
            assert 'Finished' in page.locator('#timing-text').inner_text()
            browser.close()
    finally:
        release.set()

@pytest.mark.parametrize('route',['/','/static/index-zh.html'])
def test_remove_pending_duplicates(tmp_path,route):
    with local_server(tmp_path/'jobs') as url,playwright.sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('LC_BROWSER'),headless=True,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1280,'height':920})
        page.set_default_timeout(4500)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url+route)
        f={'name':'image.png','mimeType':'image/png','buffer':photo()}
        page.locator('#files').set_input_files([f,f,f])
        cards=page.locator('.card')
        buttons=page.locator('.remove-pending')
        assert buttons.count()==3
        cards.nth(2).click()
        old=page.locator('#before').get_attribute('src')
        buttons.nth(1).click()
        assert cards.count()==2 and page.locator('#before').get_attribute('src')==old
        assert page.evaluate('selected.length===2 && urls.length===2')
        buttons.last.press('Enter')
        assert cards.count()==1 and page.locator('#before').get_attribute('src')!=old
        buttons.first.click()
        assert page.locator('#start').is_disabled() and cards.count()==0
        page.locator('#files').set_input_files([f,f])
        buttons.first.click()
        page.locator('#start').click()
        page.wait_for_selector('.badge.done')
        assert cards.count()==1 and not buttons.count() and not errors
        browser.close()

@pytest.mark.parametrize('route',['/','/static/index-zh.html'])
def test_engine_queue_and_cancel(tmp_path,route):
    with local_server(tmp_path/'jobs') as url,playwright.sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('LC_BROWSER'),headless=True,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1366,'height':768})
        page.set_default_timeout(7500)
        requests=[];errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:requests.append(r.url) if r.method=='POST' and r.url.endswith('/api/jobs') else None)
        status=dict(phase='downloading',percent=42,downloaded=94000000,total=224000000,speed=3200000,eta=41)
        page.route('**/api/preparation',lambda r:r.fulfill(json={**status,'updated':time.time()}))
        page.goto(url+route)
        page.wait_for_selector('.feedback #preparation-banner')
        assert '94 / 224 MB' in page.locator('#prep-meta').inner_text()
        page.locator('#files').set_input_files({'name':'test.png','mimeType':'image/png','buffer':photo()})
        page.locator('#start').click()
        assert page.evaluate('waiting && active') and not requests
        page.locator('#cancel').click()
        assert not page.evaluate('waiting || active') and page.locator('.card').count()==1
        status.update(phase='ready')
        page.wait_for_function('preparationReady')
        assert not requests
        status.update(phase='downloading')
        page.wait_for_function('!preparationReady')
        page.locator('#start').click()
        status.update(phase='error')
        page.wait_for_selector('#preparation-retry')
        assert not requests
        status.update(phase='ready')
        page.wait_for_selector('.badge.done')
        page.wait_for_timeout(1650)
        assert len(requests)==1 and not errors and page.locator('#download-all').is_visible()
        browser.close()

@pytest.mark.parametrize('route',['/','/static/index-zh.html'])
def test_studio_controls(tmp_path,route):
    with local_server(tmp_path/'jobs') as url,playwright.sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('LC_BROWSER'),headless=True,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1366,'height':768})
        page.set_default_timeout(5500)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url+route)
        f={'name':'product.png','mimeType':'image/png','buffer':photo((640,640))}
        page.locator('#files').set_input_files([f]*5)
        assert page.locator('.more-files').is_visible()
        assert page.locator('.rail .card').count()==5
        page.locator('.density-choice').last.click()
        assert page.locator('#dpi').input_value()=='300'
        page.locator('.edge summary').click()
        assert page.locator('#edge').is_visible()
        page.locator('.edge summary').click()
        page.locator('.swatch.ice').click()
        page.locator('#start').click()
        page.wait_for_selector('#download-all[href]')
        assert page.locator('#canvas.result.ice').is_visible()
        assert page.locator('.badge.done').count()==5
        page.locator('[data-mode=compare]').click()
        assert page.locator('#split').is_visible()
        page.locator('#plus').click()
        assert page.locator('#zoom').inner_text()=='125%'
        for width,height in [(1366,768),(1920,1080),(1105,720),(390,844)]:
            page.set_viewport_size({'width':width,'height':height})
            assert page.evaluate('document.body.scrollWidth<=window.innerWidth')
        assert not errors
        browser.close()

@pytest.mark.parametrize('route',['/','/static/index-zh.html'])
def test_history_preview_layout(tmp_path,route):
    with local_server(tmp_path/'history') as url,playwright.sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('LC_BROWSER'),headless=True,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1440,'height':900})
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url+route)
        page.locator('#files').set_input_files([dict(name='微信图片_20261228_'+('product-'*10)+'.png',mimeType='image/png',buffer=photo((2600,1400)))])
        page.click('#start')
        page.wait_for_selector('.badge.done')
        page.click('[data-tab=history]')
        page.wait_for_function("document.querySelector('.history-preview img')?.naturalWidth>0")
        assert page.locator('.history-preview img').evaluate('el=>el.naturalWidth')==144
        for w in (1920,1366,820,720,390,320):
            page.set_viewport_size({'width':w,'height':800})
            assert page.evaluate('document.body.scrollWidth<=innerWidth')
            assert page.locator('.history-preview img').bounding_box()['width']<=68
            assert page.locator('.history-meta strong').bounding_box()['height']<32
            assert page.locator('.history-row .actions').evaluate('el=>el.scrollWidth<=el.clientWidth')
        page.set_viewport_size({'width':1366,'height':768})
        page.locator('.history-row .actions button').first.click()
        page.wait_for_selector('#work.loaded')
        page.click('[data-tab=history]')
        page.once('dialog',lambda d:d.accept())
        page.click('.remove-history')
        page.wait_for_selector('#history-list.blank')
        assert not errors
        browser.close()

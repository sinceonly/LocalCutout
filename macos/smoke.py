import sys,os,subprocess,tempfile,json,urllib.request,time,platform
from pathlib import Path
assert platform.machine()=='arm64'
app=Path(sys.argv[1]).resolve()
root=app/'Contents/Resources/service'
sys.path.insert(0,str(root))
import portable_bootstrap as boot
from PIL import Image,ImageDraw
from app import engine,ps_memory,panel_check
import certifi,rembg,onnxruntime
assert panel_check.package()
assert ps_memory.available()>0
assert Path(sys.executable).resolve().is_relative_to(app)
with tempfile.TemporaryDirectory(prefix='LocalCutout test ') as temp:
    os.environ.update(HOME=temp,SSL_CERT_FILE=certifi.where(),OPENBLAS_NUM_THREADS='2',NUMBA_NUM_THREADS='2')
    state=boot.configure_storage(Path(temp)/'Library/Application Support/LocalCutout')
    assert state.is_relative_to(Path(temp))
    child=subprocess.Popen([sys.executable,'-B','-u','portable_bootstrap.py'],cwd=root)
    try:
        deadline=time.monotonic()+300
        while not boot.healthy():
            assert child.poll() is None and time.monotonic()<deadline
            time.sleep(.5)
        with urllib.request.urlopen(boot.URL+'/static/index-zh.html') as page:
            assert b'LocalCutout' in page.read()
        while time.monotonic()<deadline:
            progress=json.loads((state/'status.json').read_text())
            if progress['phase']=='ready':break
            if progress['phase']=='error':raise Exception(progress)
            time.sleep(1)
        assert progress['phase']=='ready',progress
        image=Image.new('RGB',(512,512),'white')
        ImageDraw.Draw(image).rounded_rectangle((96,120,416,392),24,fill='red')
        src=state/'test.png'
        image.save(src)
        events=[]
        engine.remove_image(src,state/'auto.mask','birefnet-general-lite',events.append,compute='cpu')
        assert events[-1]['route']=='white'
        print('White mask OK')
        engine.remove_image(src,state/'result.png','birefnet-general-lite',compute='cpu',edge='clean')
        with Image.open(state/'result.png') as result:
            assert result.mode=='RGBA' and result.size==image.size
            lo,hi=result.getchannel('A').getextrema()
            assert lo<64 and hi>192
        print('AI and clean edge export OK')
    finally:
        engine.stop_engine()
        (state/'stop').touch()
        child.wait(timeout=25)
        for name in ('service-out.log','service-error.log'):
            if (state/name).exists(): print((state/name).read_text()[-1200:])

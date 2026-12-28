"""Run with the installed Python on a disposable Windows runner."""
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
import zipfile

import portable_bootstrap as boot

root = Path(sys.executable).parent.parent
os.chdir(root)
state = boot.configure_storage(root)
with zipfile.ZipFile(root / "LocalCutout-PS-2.0.ccx") as panel:
    assert {"manifest.json", "main.js", "index.html"} <= set(panel.namelist())
    assert panel.testzip() is None

stop = state / "stop"
os.environ.update(CUTOUT_NO_BROWSER="1", CUTOUT_STOP_FILE=str(stop))
with subprocess.Popen([sys.executable, "run.py"]) as service:
    try:
        for _ in range(120):
            if boot.healthy():
                break
            if service.poll() is not None:
                raise RuntimeError("Installed service exited")
            time.sleep(0.5)
        assert boot.healthy()
        with urllib.request.urlopen(boot.URL, timeout=10) as page:
            assert page.status == 200 and b"LocalCutout" in page.read()
    finally:
        stop.touch()
        try:
            service.wait(timeout=15)
        except subprocess.TimeoutExpired:
            service.kill()
            raise

boot.prepare_default(state, [], lambda event: None, lambda: False)
from PIL import Image, ImageDraw
from app.engine import infer_local

picture = Image.new("RGB", (384, 384), "white")
ImageDraw.Draw(picture).ellipse((65, 65, 320, 320), fill="red")
picture.save(state / "input.png")
infer_local(state / "input.png", state / "result.png", "birefnet-general-lite")
with Image.open(state / "result.png") as result:
    assert result.mode == "RGBA" and result.size == picture.size
    lo, hi = result.getchannel("A").getextrema()
    assert lo < 64 and hi > 192, (lo, hi)
print("Installed service, panel archive and CPU inference passed")


"""Assemble a self-contained Windows x64 runtime for a clean checkout."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
import zipfile

root = Path(__file__).resolve().parents[1]
app = root / "history-beta/LocalCutout-History"
runtime = app / "runtime"
runtime.mkdir()
cache = root / "build-cache"
cache.mkdir(exist_ok=True)
manifest_path = app / "RUNTIME_MANIFEST.json"
manifest = json.loads(manifest_path.read_text())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


archive = cache / "python.zip"
urllib.request.urlretrieve("https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip", archive)
if sha256(archive) != manifest["python_sha256"]:
    raise ValueError("Python checksum mismatch")
with zipfile.ZipFile(archive) as bundle:
    bundle.extractall(runtime)

lock = cache / "requirements.lock"
with lock.open("w") as output:
    for entry in manifest["wheels"]:
        package, version, _ = entry["wheel"].split("-", 2)
        print(f"{package}=={version} --hash=sha256:{entry['sha256']}", file=output)
subprocess.run([sys.executable, "-m", "pip", "install", "--no-deps", "--no-compile",
                "--require-hashes", "--only-binary=:all:", "--target", str(runtime / "Lib/site-packages"),
                "-r", str(lock)], check=True)
(runtime / "python312._pth").write_text("python312.zip\n.\nLib/site-packages\n..\nimport site\n")

# A build host's system DLLs can hide missing dependencies on a fresh PC.
vs = Path(os.environ["ProgramFiles"]) / "Microsoft Visual Studio"
crt = max(vs.glob("*/*/VC/Redist/MSVC/14.*/x64/Microsoft.VC*.CRT"),
          key=lambda path: tuple(map(int, path.parents[1].name.split("."))))
for directory in (crt, crt.with_suffix(".OpenMP")):
    for dll in directory.glob("*.dll"):
        shutil.copy2(dll, runtime / dll.name)
for name in ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll", "concrt140.dll", "vcomp140.dll"):
    if not (runtime / name).is_file():
        raise FileNotFoundError(name)
manifest["microsoft_runtime"] = {
    "source": f"Visual Studio x64 redistributable {crt.parents[1].name}",
    "files": [{"file": dll.name, "size": dll.stat().st_size, "sha256": sha256(dll)}
              for dll in sorted(runtime.glob("*.dll")) if "140" in dll.name],
}
manifest_path.write_text(json.dumps(manifest, indent=2))


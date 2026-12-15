"""Assemble a complete Windows x64 runtime, verifying the original wheel hashes."""
from pathlib import Path
import hashlib, json, shutil, subprocess, sys, urllib.request, zipfile
root=Path(__file__).resolve().parents[1]
app=root/'history-beta/LocalCutout-History'
runtime=app/'runtime'
runtime.mkdir(exist_ok=True)
cache=root/'build-cache'
cache.mkdir(exist_ok=True)
manifest=json.loads((app/'RUNTIME_MANIFEST.json').read_text())
archive=cache/'python.zip'
urllib.request.urlretrieve('https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip',archive)
assert hashlib.sha256(archive.read_bytes()).hexdigest()==manifest['python_sha256'],'Python checksum mismatch'
with zipfile.ZipFile(archive) as z:z.extractall(runtime)
wheels=cache/'wheels'
wheels.mkdir(exist_ok=True)
for entry in manifest['wheels']:
    name=entry['wheel']
    package,version=name.split('-')[:2]
    destination=wheels/name
    result=subprocess.run([sys.executable,'-m','pip','download','--no-deps','--only-binary=:all:','--dest',str(wheels),package+'=='+version],check=True)
    assert destination.exists(),name
    assert hashlib.sha256(destination.read_bytes()).hexdigest()==entry['sha256'],name+' checksum mismatch'
target=runtime/'Lib/site-packages'
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps','--target',str(target),*[str(p) for p in wheels.glob('*.whl')]],check=True)
(runtime/'python312._pth').write_text('python312.zip\n.\nLib/site-packages\n..\nimport site\n')
# App-local Microsoft runtime comes from the trusted setup-python distribution.
base=Path(sys.base_prefix)
for pattern in ('vcruntime140*.dll','msvcp140*.dll','concrt140.dll','vcomp140.dll'):
    candidates=list(base.glob(pattern))+list((base/'DLLs').glob(pattern))
    for file in candidates:shutil.copy2(file,runtime/file.name)
print('Runtime ready:',runtime)

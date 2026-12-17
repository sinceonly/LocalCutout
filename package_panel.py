"""Validate the exact release asset, or rebuild it from the checked-in sources."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
import hashlib
import io

root = Path(__file__).resolve().parent
(root / 'deliverables').mkdir(exist_ok=True)
app = root / 'history-beta/LocalCutout-History/app'
out = root / 'LocalCutout-PS-1.8.5.ccx'
files = {name: (root/'plugin'/name).read_bytes() for name in
         ('manifest.json','index.html','main.js','support-qr.png','brand.png')}
if not out.exists():
    buf = io.BytesIO()
    with ZipFile(buf, 'w') as archive:
        for name, data in files.items():
            entry = ZipInfo(name, (2026,12,17,6,1,30))
            entry.create_system = 3
            archive.writestr(entry, data, ZIP_DEFLATED)
    out.write_bytes(buf.getvalue())
with ZipFile(out) as archive:
    if archive.namelist() != list(files) or any(archive.read(k) != v for k,v in files.items()):
        raise RuntimeError('Panel archive differs from plugin sources')
digest = hashlib.sha256(out.read_bytes()).hexdigest()
if digest not in (app/'panel_check.py').read_text(encoding='utf8'):
    raise RuntimeError(f'Bundled panel checksum mismatch: {digest}')
print(digest)

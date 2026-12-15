from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
(root / 'deliverables').mkdir(exist_ok=True)
with ZipFile(root / 'LocalCutout-PS-1.8.ccx', 'w', ZIP_DEFLATED) as archive:
    for filename in ('manifest.json', 'index.html', 'main.js', 'support-qr.png'):
        archive.write(root / 'plugin' / filename, filename)

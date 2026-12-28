"""Sign native payloads from the inside out, without following external links."""
from pathlib import Path
import subprocess, sys
root = Path(sys.argv[1]).resolve()
for p in root.rglob('*'):
    if p.is_symlink():
        if not p.resolve().is_relative_to(root) or p.readlink().is_absolute():
            raise ValueError(f'Non-portable link: {p}')
        continue
    if not p.is_file():
        continue
    with p.open('rb') as f:
        magic=f.read(4).hex()
    if magic in ('cffaedfe','cafebabe','cafebabf','feedfacf'):
        subprocess.run(['codesign','--force','--sign','-','--timestamp=none',str(p)],check=True)

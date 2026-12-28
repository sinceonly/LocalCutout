import sys,subprocess
"""Read stable Photoshop assets from the project's GitHub Releases on demand."""
import hashlib
import io
import json
import os
import re
import tempfile
import time
import urllib.request
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit
from zipfile import ZipFile

BUNDLED = '2.0'
API = 'https://api.github.com/repositories/1497770879/releases'
VERSION = r'(?:0|[1-9]\d{0,4})(?:\.(?:0|[1-9]\d{0,4})){1,2}'
MAX_SIZE = 2 * 1024 * 1024


def number(v):
    if not isinstance(v, str) or not re.fullmatch(VERSION, v):
        raise ValueError('Invalid version')
    return tuple(map(int, v.split('.'))) + ((0,) if v.count('.')==1 else ())


class GitHubOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlsplit(newurl)
        if url.scheme != 'https' or url.hostname not in (
                'api.github.com', 'release-assets.githubusercontent.com',
                'objects.githubusercontent.com', 'github-releases.githubusercontent.com'):
            raise ValueError('Unexpected release host')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(path, binary=False):
    req = urllib.request.Request(API+path, headers={
        'User-Agent': 'LocalCutout-Desktop',
        'Accept': 'application/octet-stream' if binary else 'application/vnd.github+json'})
    with urllib.request.build_opener(GitHubOnly()).open(req, timeout=6) as response:
        data = response.read(MAX_SIZE+1)
    if len(data) > MAX_SIZE:
        raise ValueError('Unexpected size')
    return data


def latest(releases):
    valid = []
    for release in releases:
        if release.get('draft', True) or release.get('prerelease', True):
            continue
        for asset in release.get('assets', []):
            match = re.fullmatch(r'LocalCutout-PS-('+VERSION+r')\.ccx', asset.get('name',''))
            if not match or asset.get('state') != 'uploaded':
                continue
            version = match[1]
            digest = asset.get('digest') or ''
            notes = {}
            for line in (release.get('body') or '').splitlines():
                if line[:3].lower() in ('zh:', 'en:'):
                    notes[line[:2].lower()] = line[3:].strip()[:160]
                if line.startswith(asset['name']+' SHA256: '):
                    digest = 'sha256:'+line.split(': ',1)[1].strip()
            valid.append(dict(version=version, notes=notes, digest=digest, id=int(asset['id'])))
    return max(valid, key=lambda a:number(a['version']), default=None)


class Releases:
    def __init__(self):
        self.lock = Lock()
        self.asset = None
        self.until = 0

    def check(self, refresh=False):
        with self.lock:
            if refresh or self.until < time.monotonic():
                self.asset = latest(json.loads(fetch('?per_page=100')))
                self.until = time.monotonic()+900
            return self.asset

    def download(self, version):
        asset = self.asset
        if not asset or asset['version'] != version or self.until < time.monotonic():
            raise ValueError('Check again')
        if number(version) <= number(BUNDLED):
            raise ValueError('Older release')
        data = fetch('/assets/'+str(asset['id']), True)
        if 'sha256:'+hashlib.sha256(data).hexdigest() != asset['digest']:
            raise ValueError('Invalid checksum')
        with ZipFile(io.BytesIO(data)) as archive:
            if len(archive.infolist()) > 128 or sum(f.file_size for f in archive.infolist()) > 8*MAX_SIZE:
                raise ValueError('Oversized package')
            for name in archive.namelist():
                if name.startswith('/') or '\\' in name or ':' in name or '..' in name.split('/'):
                    raise ValueError('Invalid file name')
            m = json.loads(archive.read('manifest.json'))
            if (m['id'] != 'com.riva.localcutout.local14' or m['host']['app'] != 'PS'
                    or m['main'] not in archive.namelist() or number(m['version']) <= (2,0,20)
                    or archive.testzip() is not None):
                raise ValueError('Invalid panel')
            return data, m['host']['minVersion']


def open_ccx(data, version, directory):
    # Pass only verified bytes to the Windows CCX handler; never accept a user path.
    if os.name != 'nt' and sys.platform!='darwin':
        raise OSError('Windows only')
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / ('LocalCutout-PS-'+version+'.ccx')
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
        tmp.write(data)
    try:
        os.replace(tmp.name, target)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    if sys.platform=='darwin':
        if subprocess.call(['/usr/bin/open',str(target)])!=0:
            raise OSError('Creative Cloud unavailable')
    else:
        os.startfile(str(target), 'open')

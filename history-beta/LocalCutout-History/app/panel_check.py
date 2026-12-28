import sys
"""On-demand Windows preflight. No executable or path is supplied by the browser."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from threading import Lock
from zipfile import ZipFile, BadZipFile
from http.client import HTTPException as TransportError
from . import panel_release as release

from fastapi import HTTPException, Request, Response

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / 'LocalCutout-PS-2.0.ccx'
EXPECTED = '3bf5b4a72728b1e4e2f904ddd2f4e116aa6f8f810f3c8d502c0771e86a73d7a8'


def package():
    if not PANEL.is_file() or PANEL.stat().st_size > 1024*1024:
        return None
    data = PANEL.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        return None
    return data


def windows_probe():
    if sys.platform=='darwin':
        from .mac_peer import probe
        return probe()
    if os.name != 'nt':
        return None
    shell = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    proc = subprocess.run([str(shell), '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'RemoteSigned', '-File',
                           str(ROOT/'app'/'ps-probe.ps1')],
                          capture_output=True, timeout=12, check=True,
                          creationflags=subprocess.CREATE_NO_WINDOW)
    return json.loads(proc.stdout.decode('utf-8-sig'))


def mount(app, last_contact, panel_version):
    updates = release.Releases()
    install_lock = Lock()

    def local_action(request):
        if (request.headers.get('x-localcutout') != 'panel' or
                request.headers.get('origin') != str(request.base_url).rstrip('/')):
            raise HTTPException(403)

    @app.post('/api/plugins/photoshop/releases')
    def releases(request: Request, refresh: bool = False):
        local_action(request)
        try:
            asset = updates.check(refresh)
        except (ValueError, KeyError, TypeError, OSError, TransportError, AttributeError):
            raise HTTPException(503, 'offline')
        return dict(bundled=release.BUNDLED, connected=panel_version(),
                    latest=asset and asset['version'], notes=asset and asset['notes'])

    @app.post('/api/plugins/photoshop/install')
    def install(request: Request, version: str):
        local_action(request)
        if not install_lock.acquire(False):
            raise HTTPException(409,'busy')
        try:
            try:
                if panel_version() and release.number(panel_version()) > release.number(version):
                    raise HTTPException(409,'older')
                if version == release.BUNDLED:
                    data, minimum = package(), '25.0.0'
                else:
                    data, minimum = updates.download(version)
                if not data:
                    raise ValueError()
                required = release.number(minimum)
            except (ValueError, KeyError, TypeError, BadZipFile, OSError, TransportError, RuntimeError):
                raise HTTPException(422,'verify')
            try:
                probe = windows_probe()
            except (OSError, subprocess.SubprocessError, ValueError, KeyError):
                probe = None
            if probe and probe['versions'] and not any(release.number(v)>=required for v in probe['versions']):
                raise HTTPException(409,'photoshop')
            try:
                folder=Path(os.environ['CUTOUT_DATA_DIR']) if sys.platform=='darwin' and os.environ.get('CUTOUT_DATA_DIR') else ROOT/'data'
                release.open_ccx(data,version,folder/'panel-installs')
            except OSError:
                raise HTTPException(409,'handler')
            return {'state':'opened'}
        finally:
            install_lock.release()

    lock = Lock()

    @app.get('/api/plugins/photoshop/package')
    def download():
        data = package()
        if not data:
            raise HTTPException(409, 'Reinstall LocalCutout to restore the panel.')
        return Response(data, media_type='application/octet-stream', headers={
            'Content-Disposition':'attachment; filename="LocalCutout-PS-2.0.ccx"',
            'Cache-Control':'no-store'})

    @app.post('/api/plugins/photoshop/check')
    def preflight(request: Request):
        if request.headers.get('x-localcutout') != 'check':
            raise HTTPException(403)
        if not lock.acquire(False):
            raise HTTPException(409)
        try:
            data = package()
            report = None
            try:
                report = windows_probe()
            except (OSError, subprocess.SubprocessError, ValueError, KeyError):
                pass
            minimum = None
            if data:
                from io import BytesIO
                with ZipFile(BytesIO(data)) as z:
                    minimum = json.loads(z.read('manifest.json'))['host']['minVersion']
            return dict(minimum=minimum, report=report, contact=last_contact())
        finally:
            lock.release()

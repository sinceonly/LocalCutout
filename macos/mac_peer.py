"""Match one loopback connection to a running, Adobe-signed Photoshop process."""
import os
import plistlib
import subprocess
import psutil
from pathlib import Path

def _owns(process, local, remote):
    return any(c.status==psutil.CONN_ESTABLISHED and c.laddr==local and c.raddr==remote
               for c in process.net_connections(kind='tcp4'))

def trusted(request):
    server=request.scope.get('server')
    if not request.client or not server or server[0]!='127.0.0.1' or request.client.host!='127.0.0.1':
        return False
    client=(request.client.host,request.client.port)
    for p in psutil.process_iter(['name','username']):
        if not (p.info.get('name') or '').startswith('Adobe Photoshop'):
            continue
        try:
            if p.uids().effective!=os.geteuid() or not _owns(p,client,tuple(server)):
                continue
            # Validate the dynamic guest, never a path supplied by the panel.
            rule='anchor apple generic and identifier "com.adobe.Photoshop" and certificate leaf[subject.O] = "Adobe Inc."'
            result=subprocess.run(['/usr/bin/codesign','--verify','-R',rule,str(p.pid)],
                                  timeout=4,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            return result.returncode==0 and p.is_running() and _owns(p,client,tuple(server))
        except (psutil.Error,OSError,subprocess.TimeoutExpired):
            continue
    return False

def probe():
    versions=[]
    for root in (Path('/Applications'),Path.home()/'Applications'):
        for f in root.glob('Adobe Photoshop*/*.app/Contents/Info.plist'):
            try:
                obj=plistlib.loads(f.read_bytes())
                if obj.get('CFBundleIdentifier')=='com.adobe.Photoshop':
                    import re
                    match=re.fullmatch(r'(\d+\.\d+(?:\.\d+)?)',obj.get('CFBundleShortVersionString',''))
                    if match: versions.append(match[1])
            except (OSError,ValueError,plistlib.InvalidFileException):
                continue
    return dict(versions=versions,cloud=Path('/Applications/Utilities/Adobe Creative Cloud').exists(),
                association=None,running=any((p.info.get('name') or '').startswith('Adobe Photoshop')
                                            for p in psutil.process_iter(['name'])))

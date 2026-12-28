"""Persistent inference subprocess keeps model OOM away from the web service."""
import json
from contextlib import redirect_stdout
import sys
import os
import traceback
from pathlib import Path
from .engine import infer_local
from .ps_memory import MemoryLimit


def report(phase,stream=None):
    event=phase if isinstance(phase,dict) else {'phase':phase}
    print(json.dumps({'event':'progress',**event},ensure_ascii=True),flush=True,file=stream)


def log_memory():
    """Best-effort local worker statistics, without image identifiers."""
    if os.name != 'nt':
        return
    try:
        import ctypes as ct
        class Counters(ct.Structure):
            _fields_ = [('size',ct.c_uint32),('faults',ct.c_uint32),
                        ('peak',ct.c_size_t),('current',ct.c_size_t),
                        ('other',ct.c_size_t*6)]
        data=Counters()
        data.size=ct.sizeof(data)
        if ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1),ct.byref(data),data.size):
            print(f'WORKER_MEMORY current_MiB={data.current//1048576} peak_MiB={data.peak//1048576}',
                  file=sys.stderr,flush=True)
    except Exception:  # An optional measurement must never fail a completed job.
        pass


def main():
    protocol=sys.stdout
    for line in sys.stdin:
        try:
            data=json.loads(line)
            with redirect_stdout(sys.stderr):
                infer_local(Path(data['source']),Path(data['target']),data['model'],lambda event:report(event,protocol),edge=data.get('edge','natural'),compute=data.get('compute','auto'),resolution=data.get('dpi','source'))
            reply={'ok':True}
        except MemoryLimit as exc:
            reply={'ok':False,'error':str(exc)}
        except Exception as exc:
            print(f'Inference failed: {type(exc).__name__}: {exc}',file=sys.stderr,flush=True)
            traceback.print_exc(file=sys.stderr)
            reply={'ok':False,'error':f'Processing failed ({type(exc).__name__}): {str(exc)[:100]}. Export logs below for details.'}
        log_memory()
        print(json.dumps(reply,ensure_ascii=True),flush=True,file=protocol)


if __name__=='__main__':
    main()

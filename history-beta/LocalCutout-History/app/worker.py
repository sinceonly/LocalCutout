"""Persistent inference subprocess keeps model OOM away from the web service."""
import json
from contextlib import redirect_stdout
import sys
import traceback
from pathlib import Path
from .engine import infer_local


def report(phase,stream=None):
    event=phase if isinstance(phase,dict) else {'phase':phase}
    print(json.dumps({'event':'progress',**event},ensure_ascii=True),flush=True,file=stream)


def main():
    protocol=sys.stdout
    for line in sys.stdin:
        try:
            data=json.loads(line)
            with redirect_stdout(sys.stderr):
                infer_local(Path(data['source']),Path(data['target']),data['model'],lambda event:report(event,protocol),edge=data.get('edge','natural'),compute=data.get('compute','auto'))
            reply={'ok':True}
        except Exception as exc:
            print(f'Inference failed: {type(exc).__name__}: {exc}',file=sys.stderr,flush=True)
            traceback.print_exc(file=sys.stderr)
            reply={'ok':False,'error':f'Processing failed ({type(exc).__name__}): {str(exc)[:100]}. Export logs below for details.'}
        print(json.dumps(reply,ensure_ascii=True),flush=True,file=protocol)


if __name__=='__main__':
    main()

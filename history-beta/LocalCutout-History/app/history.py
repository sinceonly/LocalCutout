"""Atomic local job metadata, validated before restoring file references."""
import json
import math
import re
import sys
import time
from pathlib import Path


def save_job(root,job):
    path=Path(root)/job['id']/'job.json'
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(job,ensure_ascii=False),encoding='utf-8')
    for attempt in range(10):
        try:temporary.replace(path);return
        except PermissionError:
            if attempt==9:raise
            time.sleep(.03)


def load_jobs(root):
    restored={}
    for directory in Path(root).iterdir():
        if not re.fullmatch('[a-f0-9]{32}',directory.name) or not directory.is_dir() or directory.is_symlink() or getattr(directory,'is_junction',lambda:False)():continue
        path=directory/'job.json'
        if not path.is_file():continue
        try:
            if path.stat().st_size>1024*1024:raise ValueError('metadata too large')
            job=json.loads(path.read_text(encoding='utf-8'))
            if job['id']!=directory.name or not 1<=len(job['items'])<=50:raise ValueError('invalid job id/count')
            if not isinstance(job['items'],list) or 'created' not in job or not isinstance(job.get('model'),str):
                raise ValueError('missing history fields')
            if job['total']!=len(job['items']):raise ValueError('invalid total')
            for stamp in ('created','started','finished'):
                if stamp in job and (not isinstance(job[stamp],(int,float)) or not math.isfinite(job[stamp])):raise ValueError('invalid timestamp')
            if not isinstance(job.get('size_bytes',0),int) or job.get('size_bytes',0)<0:raise ValueError('invalid saved size')
            for index,item in enumerate(job['items']):
                if not isinstance(item,dict) or not isinstance(item.get('name'),str) or item.get('state') not in ('queued','running','done','cancelled','failed'):
                    raise ValueError('invalid history item')
                name=item['output_name']
                if item['index']!=index or not isinstance(name,str) or Path(name).name!=name or any(c in name for c in '\\/:') or not name.endswith('.png'):
                    raise ValueError('invalid saved filename')
            interrupted=job['state']!='done'
            changed=interrupted
            if interrupted:
                job.update(state='done',phase='cancelled',cancelled=True,cancel_requested=True,finished=time.time())
            for item in job['items']:
                if item['state'] in ('queued','running'):
                    item.update(state='cancelled',error='Previous session ended early. Add this image again.')
                    changed=True
                elif item['state']=='done' and not (directory/item['output_name']).is_file():
                    item.update(state='failed',error='Saved result moved or deleted.')
                    changed=True
            job['completed']=sum(i['state'] in ('done','failed','cancelled') for i in job['items'])
            restored[job['id']]=job
            if changed:save_job(root,job)
        except (OSError,ValueError,KeyError,TypeError,OverflowError,RecursionError) as exc:
            print(f'History record skipped: {path}: {exc}',file=sys.stderr,flush=True)
    return restored

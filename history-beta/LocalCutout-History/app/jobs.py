"""Serial batches, safe temporary files and downloadable results."""
import copy
import sys
import traceback
import re
import shutil
from collections import defaultdict
import threading
import time
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import UnidentifiedImageError, Image
from .history import save_job, load_jobs
from .acceleration import COMPUTE_MODES
from .edges import EDGE_MODES
from .engine import MODELS, validate_image, remove_image, stop_engine

MAX_BYTES = 20 * 1024 * 1024
MAX_FILES = 50


def require_space(folder, size):
    if shutil.disk_usage(folder).free < size + 8 * 1024**2:
        raise ValueError('Not enough disk space. Free space on the installation drive and retry.')


def safe_name(name: str, used: set, units=90) -> str:
    name = name.replace('\\', '/').split('/')[-1]
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', Path(name).stem).strip(' .')[:90] or 'Image'
    # Windows counts UTF-16 units. Also bound encoded bytes on POSIX.
    stem = stem.encode('utf-16-le')[:2*units].decode('utf-16-le','ignore')
    stem = stem.encode()[:230].decode('utf8','ignore').rstrip(' .') or 'Image'
    if stem.upper().split('.')[0] in {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1,10)), *(f'LPT{i}' for i in range(1,10))}:
        stem = '_' + stem
    candidate, counter = stem + '.png', 2
    while candidate.casefold() in used:
        candidate = f'{stem}_{counter}.png'
        counter += 1
    used.add(candidate.casefold())
    return candidate


def discard_partial(path):
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        print(f'Could not remove incomplete output: {exc}', file=sys.stderr, flush=True)


class JobStore:
    def __init__(self, root: Path, processor=remove_image, *, persistent=False, cancel_processor=None):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.processor = processor
        self.persistent=persistent
        self.cancel_processor=cancel_processor
        self._jobs = load_jobs(self.root) if persistent else {}
        self._leases = defaultdict(int)
        self._cancel_events={}
        self._closing = threading.Event()
        self._lock = threading.RLock()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='cutout')

    def _save(self,job):
        if self.persistent:
            try:
                job['size_bytes']=sum(p.stat().st_size for p in (self.root/job['id']).iterdir() if p.is_file() and p.name not in ('job.json','job.tmp'))
                job.pop('history_error',None)
                save_job(self.root,job)
            except OSError as exc:
                job['history_error']='History could not be saved. Check disk space and permissions. Download finished results now.'
                print(f'History save failed: {exc}',file=sys.stderr,flush=True)

    def history(self,offset=0,limit=30):
        with self._lock:
            jobs=sorted(self._jobs.values(),key=lambda j:j.get('created',0),reverse=True)
            items=[]
            for j in jobs[offset:offset+limit]:
                items.append({'id':j['id'],'created':j.get('created',0),'state':j['state'],
                              'cancelled':j.get('cancelled',False),'total':j['total'],
                              'success':sum(i['state']=='done' for i in j['items']),
                              'failed':sum(i['state']=='failed' for i in j['items']),
                              'name':j['items'][0]['name'],'size_bytes':j.get('size_bytes',0),
                              'preview_index':next((i['index'] for i in j['items'] if i['state']=='done'),None)})
            return {'items':items,'total':len(jobs),'size_bytes':sum(j.get('size_bytes',0) for j in jobs)}

    def cancel(self,jid):
        with self._lock:
            job=self._jobs[jid]
            if job['state']=='done':return False
            if job.get('cancel_requested'):return True
            job['cancel_requested']=True
            self._cancel_events.setdefault(jid,threading.Event()).set()
            if job['state']=='queued':
                for item in job['items']:item.update(state='cancelled',error='Cancelled before processing')
                job.update(state='done',phase='cancelled',cancelled=True,completed=job['total'],finished=time.time())
                self._save(job)
                return True
            job['phase']='cancelling'
            self._save(job)
            # Keep the store lock until interruption is requested, so this serial
            # executor cannot advance to another batch before stop_engine runs.
            if self.cancel_processor:self.cancel_processor()
            elif self.processor is remove_image:stop_engine()
            return True

    def submit(self, files: list[tuple[str, bytes]], model: str, edge='natural', compute='auto') -> str:
        return self._submit(files,model,edge,compute)

    def submit_paths(self, files: list[tuple[str, Path]], model: str, edge='natural', compute='auto') -> str:
        return self._submit(files,model,edge,compute)

    def submit_staged(self, files, model, edge, compute, dpi='source'):
        # Only consume server-owned temporary uploads, never the user's originals.
        return self._submit(files, model, edge, compute, staged=True, dpi=dpi)

    def active_downloads(self) -> int:
        with self._lock:
            return sum(self._leases.values())

    def active_count(self) -> int:
        with self._lock:
            return sum(j['state'] != 'done' for j in self._jobs.values())

    def _submit(self, files, model: str, edge='natural', compute='auto', *, staged=False, dpi='source') -> str:
        if dpi not in ('source','72','300'):
            raise ValueError('Invalid export resolution')
        if self._closing.is_set():
            raise ValueError('Shutting down. Restart LocalCutout.')
        if compute not in COMPUTE_MODES:
            raise ValueError('Choose CPU mode.')
        if edge not in EDGE_MODES:
            raise ValueError('Choose a supported edge mode.')
        if model not in MODELS:
            raise ValueError('Choose a supported model.')
        if not 1 <= len(files) <= MAX_FILES:
            raise ValueError('Select 1–50 images.')
        total_bytes = 0
        for name, data in files:
            if Path(name).suffix.lower() not in {'.jpg','.jpeg','.png','.webp'}:
                raise ValueError('Only JPG, PNG and WebP are supported.')
            if staged and (data.parent.parent != self.root or not data.parent.name.startswith('upload-')
                           or not data.name.isdecimal() or data.is_symlink() or data.parent.is_symlink()):
                raise ValueError('Invalid temporary upload.')
            size = data.stat().st_size if isinstance(data,Path) else len(data)
            total_bytes += size
            if size == 0 or size > MAX_BYTES:
                raise ValueError('Choose nonempty images up to 20 MB each.')
        with self._lock:
            self.cleanup()
            if sum(j['state'] != 'done' for j in self._jobs.values()) >= 3:
                raise ValueError('Three batches are waiting. Let one finish first.')
            jid = uuid.uuid4().hex
            directory = self.root / jid
            units = min(90, 232 - len(str(directory.absolute()).encode('utf-16-le'))//2)
            if units < 8:
                raise ValueError('Installation path too long. Choose a shorter folder.')
            require_space(self.root, 0 if staged else total_bytes)
            directory.mkdir()
            items, used = [], set()
            try:
                for i, (name, data) in enumerate(files):
                    destination = directory / f'input-{i}'
                    if staged:
                        data.replace(destination)
                    elif isinstance(data,Path):
                        shutil.copyfile(data,destination)
                    else:
                        destination.write_bytes(data)
                    items.append({'index':i, 'name':name.replace('\\','/').split('/')[-1], 'output_name':safe_name(name,used,units), 'state':'queued', 'error':None})
                self._jobs[jid] = {'id':jid, 'state':'queued','total':len(items),'completed':0,'items':items,'created':time.time(),'model':model,'edge':edge,'compute':compute,'dpi':dpi,'phase':'queued'}
                self._cancel_events[jid]=threading.Event()
                self._save(self._jobs[jid])
                self._executor.submit(self._run, jid)
            except Exception:
                self._jobs.pop(jid, None)
                self._cancel_events.pop(jid,None)
                shutil.rmtree(directory, ignore_errors=True)
                raise
            return jid

    def _run(self, jid):
        # Executor exceptions otherwise stay in an unobserved Future.
        try:
            self._process_batch(jid)
        except Exception:
            traceback.print_exc()
            with self._lock:
                job = self._jobs.get(jid)
                if not job or job['state'] == 'done':
                    return
                cancelled = bool(job.get('cancel_requested') or self._closing.is_set())
                for item in job['items']:
                    if item['state'] in ('queued', 'running'):
                        item.update(state='cancelled' if cancelled else 'failed',
                                    error='Batch interrupted. Add this image again.')
                job.update(state='done', completed=job['total'], finished=time.time(),
                           phase='cancelled' if cancelled else 'done', cancelled=cancelled)
                self._save(job)

    def _process_batch(self, jid):
        with self._lock:
            if jid not in self._jobs or self._closing.is_set() or self._jobs[jid]['state']=='done':
                return
            self._jobs[jid]['state'] = 'running'
            self._jobs[jid]['started'] = time.time()
            self._save(self._jobs[jid])
        job = self._jobs[jid]
        for item in job['items']:
            with self._lock:
                if self._closing.is_set() or job.get('cancel_requested'):
                    item['state'],item['error']='cancelled','Cancelled before processing'
                    job['completed']+=1
                    self._save(job)
                    continue
                item['state'] = 'running'
                item['started'] = time.time()
                job['current_index'] = item['index']
                job['phase'] = 'inference'
            source = self.root / jid / f"input-{item['index']}"
            target = self.root / jid / item['output_name']
            try:
                if self.processor is not remove_image:
                    validate_image(source)
                def report(event):
                    with self._lock:
                        if job.get('cancel_requested'):return
                        job['phase'] = event['phase']
                        if 'stage_seconds' in event:
                            item['stage_seconds'] = event['stage_seconds']
                        if 'backend' in event:
                            job['backend']=item['backend']=event['backend']
                            job['backend_reason']=event.get('backend_reason','')
                        if event['phase']=='model_loading':
                            item['load_started']=time.time()
                        if event['phase']=='backend_ready' and 'load_started' in item:
                            item['model_load_seconds']=time.time()-item.pop('load_started')
                        if event['phase'] == 'inference':
                            item['inference_started'] = time.time()
                        elif event['phase'] == 'exporting' and 'inference_started' in item:
                            item['inference_seconds'] = time.time() - item['inference_started']
                if self.processor is remove_image:
                    self.processor(source, target, job['model'], progress=report, edge=job['edge'],compute=job['compute'],cancel_event=self._cancel_events[jid],resolution=job['dpi'])
                else:
                    item['inference_started'] = time.time()
                    self.processor(source, target, job['model'])
                    item['inference_seconds'] = time.time() - item['inference_started']
                with Image.open(target) as result:
                    if result.mode != 'RGBA' or result.format != 'PNG':
                        raise ValueError('Result is not a transparent PNG.')
                with self._lock:
                    if not job.get('cancel_requested'):
                        item['state'] = 'done'
            except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
                with self._lock:
                    item['state'], item['error'] = 'failed', 'Check image format, disk space and network, then retry.'
            except Exception as exc:
                error = str(exc)
                if isinstance(exc, ValueError):
                    message = error[:180]
                else:
                    message = error[:180] if isinstance(exc, RuntimeError) else 'Model download or processing failed. Check network and available RAM, or try Lite.'
                with self._lock:
                    item['state'], item['error'] = 'failed', message
            finally:
                with self._lock:
                    if job.get('cancel_requested') and item['state']!='done':
                        item.update(state='cancelled',error='Current image cancelled')
                    if item['state'] != 'done':
                        discard_partial(target)
                    job['completed'] += 1
                    self._save(job)
        with self._lock:
            job['state'] = 'done'
            job['cancelled']=bool(job.get('cancel_requested') or self._closing.is_set())
            job['phase'] = 'cancelled' if job['cancelled'] else 'done'
            job['finished'] = time.time()
            self._save(job)

    def status(self, job_id: str) -> dict:
        with self._lock:
            job = copy.deepcopy(self._jobs[job_id])
            now = job.get('finished', time.time())
            job['elapsed_seconds'] = max(0, now - job.get('started', now))
            current = next((i for i in job['items'] if i['state'] == 'running'), None)
            job['current_elapsed_seconds'] = max(0, now - current['started']) if current else 0
            samples = [i['inference_seconds'] for i in job['items'] if i['state'] == 'done' and 'inference_seconds' in i]
            job['eta_seconds'] = None
            if job['state'] == 'done':
                job['eta_seconds'] = 0
            elif samples and job['phase'] in {'inference', 'refining', 'exporting'}:
                average = sum(samples) / len(samples)
                remaining = job['total'] - job['completed']
                spent = now - current.get('inference_started', now) if current else 0
                # Do not include model download/load time in image speed estimates.
                job['eta_seconds'] = max(0, average - spent) + max(0, remaining - 1) * average
            for item in job['items']:
                item.pop('inference_started', None)
                item.pop('started', None)
            job.pop('started', None)
            job.pop('created', None)
            job.pop('finished', None)
            return job

    def _item(self, jid, index):
        job = self._jobs[jid]
        if not 0 <= index < len(job['items']):
            raise KeyError(index)
        return job['items'][index]

    def original_path(self, jid: str, index: int) -> Path:
        with self._lock:
            self._item(jid,index)
            return self.root / jid / f'input-{index}'

    def result_path(self, job_id: str, index: int) -> Path:
        with self._lock:
            item = self._item(job_id,index)
            if item['state'] != 'done':
                raise KeyError(index)
            return self.root / job_id / item['output_name']

    def zip_path(self, job_id: str) -> Path:
        with self._lock:
            job = self._jobs[job_id]
            if job['state'] != 'done' or not any(i['state']=='done' for i in job['items']):
                raise ValueError('Wait for at least one successful result.')
            target = self.root / job_id / 'results.zip'
            outputs = []
            for item in job['items']:
                if item['state'] != 'done':
                    continue
                path = target.parent / item['output_name']
                try:
                    stat = path.stat()
                except FileNotFoundError:
                    item.update(state='failed', error='Saved result moved or deleted.')
                    self._save(job)
                else:
                    outputs.append((path, stat))
            if not outputs:
                raise ValueError('No saved results remain. Check the history folder.')
            cached = target.exists()
            if cached:
                try:
                    stamp = target.stat().st_mtime_ns
                    with zipfile.ZipFile(target) as z:
                        if ([(i.filename, i.file_size) for i in z.infolist()] ==
                                [(p.name, st.st_size) for p, st in outputs]
                                and all(st.st_mtime_ns <= stamp for _, st in outputs)):
                            return target
                except zipfile.BadZipFile:
                    pass
                if self._leases.get(job_id, 0):
                    raise ValueError('Wait for current downloads to finish and retry.')
            require_space(target.parent, sum(st.st_size for _,st in outputs))
            temporary=target.with_suffix('.zip.part')
            try:
                with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED) as archive:
                    for path, _ in outputs:
                        archive.write(path, arcname=path.name)
                # The old ZIP may hold the last copy of a missing PNG.
                if cached:
                    target.rename(target.with_name(f'recovery-{uuid.uuid4().hex}.zip'))
                temporary.replace(target)
            finally:
                discard_partial(temporary)
            self._save(job)
            return target

    def clear(self, job_id: str) -> bool:
        with self._lock:
            if self._jobs[job_id]['state'] != 'done' or self._leases.get(job_id,0):
                return False
            shutil.rmtree(self.root/job_id)
            del self._jobs[job_id]
            self._leases.pop(job_id,None)
            self._cancel_events.pop(job_id,None)
            return True

    def cleanup(self, max_age_seconds: int = 86400) -> None:
        if self.persistent:return
        with self._lock:
            now = time.time()
            for jid, job in list(self._jobs.items()):
                if job['state']=='done' and now-job.get('finished',now) >= max_age_seconds:
                    self.clear(jid)

    def download_path(self, jid: str, kind: str, index: int | None = None) -> Path:
        with self._lock:
            if kind=='zip':
                path=self.zip_path(jid)
            elif kind=='result':
                path=self.result_path(jid,index)
            elif kind=='original':
                path=self.original_path(jid,index)
            else:
                raise ValueError('Unknown download type')
            self._leases[jid]+=1
            return path

    def release_download(self, jid: str) -> None:
        with self._lock:
            if self._leases.get(jid,0)>0:
                self._leases[jid]-=1

    def shutdown(self, cancel_processor=None) -> None:
        self._closing.set()
        with self._lock:
            for job in self._jobs.values():
                if job['state']=='queued':
                    for item in job['items']:
                        item['state'],item['error']='failed','Stopped before processing this image.'
                    job['state'],job['completed']='done',job['total']
                    job['finished']=time.time()
                    job.update(cancelled=True,phase='cancelled')
                    for item in job['items']:item.update(state='cancelled',error='Exited before processing')
                    self._save(job)
        if cancel_processor:
            cancel_processor()
        elif self.processor is remove_image:
            stop_engine(permanent=True)
        self._executor.shutdown(wait=True,cancel_futures=True)

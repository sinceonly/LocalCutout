"""Local rembg inference; only allow explicitly chosen local model names."""
import atexit
import gc
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from PIL import Image, ImageOps
from .edges import EDGE_MODES, compose_cutout
from .acceleration import COMPUTE_MODES, create_session

MODELS = {'birefnet-general', 'birefnet-portrait', 'isnet-anime', 'birefnet-general-lite'}
MAX_PIXELS = 25_000_000
_sessions = {}
_worker_process = None
_worker_lock = threading.Lock()
_process_lock = threading.Lock()
_engine_closing = threading.Event()


def validate_image(source: Path) -> None:
    with Image.open(source) as image:
        if image.format not in {'JPEG', 'PNG', 'WEBP'}:
            raise ValueError('Use JPG, PNG or WebP.')
        if image.width * image.height > MAX_PIXELS:
            raise ValueError('Resize this image to 25 MP or less.')
        image.verify()


def infer_local(source: Path, target: Path, model: str, progress=None, edge='natural', compute='auto') -> None:
    if compute not in COMPUTE_MODES:
        raise ValueError('Choose CPU mode.')
    if model not in MODELS:
        raise ValueError('Unsupported model')
    if edge not in EDGE_MODES:
        raise ValueError('Unsupported edge mode')
    compute = 'cpu'  # Normalize legacy auto jobs before cache lookup.
    validate_image(source)
    report = progress or (lambda phase: None)
    if target.name=='auto.mask':
        report('white_check')
        from .white import white_mask
        with Image.open(source) as frame:
            quick=white_mask(frame)
        if quick is not None:
            target.write_bytes(quick.tobytes())
            report('white_done')
            return
    report("initializing")
    started = time.perf_counter()
    import onnxruntime as ort
    from rembg import new_session, remove
    key=(model,compute)
    if key not in _sessions:
        report('model_loading')
        _sessions.clear()
        gc.collect()
        _sessions[key]=create_session(model,compute,ort,new_session)
    session,backend,reason=_sessions[key]
    report({'phase':'backend_ready','backend':backend,'backend_reason':reason})
    loaded = time.perf_counter()
    with Image.open(source) as image:
        image = ImageOps.exif_transpose(image).convert('RGBA')
        report("inference")
        infer_started = time.perf_counter()
        # PNG expects straight RGB, not RGB multiplied by alpha. rembg's
        # default composite attenuates both colour and opacity against black,
        # producing dark fringes when the PNG is composited a second time.
        mask = remove(image, session=session, only_mask=True).convert('L')
        inferred = time.perf_counter()
        report("refining" if edge == 'clean' else "exporting")
        if target.suffix == '.mask':
            from PIL import ImageFilter
            if mask.size != image.size:
                mask=mask.resize(image.size,Image.Resampling.LANCZOS)
            mask=mask.filter(ImageFilter.GaussianBlur(0.4)).point(
                [max(0,min(255,round((v-127.5)*1.08+127.5))) for v in range(256)])
            target.write_bytes(mask.tobytes())
            return
        result = compose_cutout(image, mask, edge)
        refined = time.perf_counter()
        report("exporting")
        result.save(target, format='PNG', compress_level=1)
        timings = dict(load=loaded-started, inference=inferred-infer_started, edges=refined-inferred, export=time.perf_counter()-refined)
        report({'phase':'exporting', 'stage_seconds':timings})
        print('CPU_TIMING '+json.dumps(timings), file=sys.stderr, flush=True)


def read_reply(process, progress=None) -> dict:
    while True:
        line = process.stdout.readline()
        if not line:
            raise RuntimeError('The model stopped, possibly due to low memory. Try the Lite model.')
        try:
            reply = json.loads(line)
        except ValueError as exc:
            raise RuntimeError('Unexpected model response. Restart LocalCutout.') from exc
        if reply.get('event') == 'progress':
            if progress:
                progress(reply)
            continue
        if not reply.get('ok'):
            raise RuntimeError(reply.get('error','Model processing failed'))
        return reply


def stop_engine(*, permanent=False) -> None:
    global _worker_process
    with _process_lock:
        if permanent:
            _engine_closing.set()
        process, _worker_process = _worker_process, None
        if process:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            for stream in (process.stdin,process.stdout):
                if stream:
                    stream.close()


def remove_image(source: Path, target: Path, model: str, progress=None, edge='natural', compute='auto', cancel_event=None) -> None:
    global _worker_process
    if compute not in COMPUTE_MODES:
        raise ValueError('Choose CPU mode.')
    if model not in MODELS:
        raise ValueError('Unsupported model')
    if edge not in EDGE_MODES:
        raise ValueError('Unsupported edge mode')
    validate_image(source)
    global _idle_timer
    with _worker_lock:
        with _process_lock:
            if cancel_event is not None and cancel_event.is_set():
                raise RuntimeError('Task cancelled')
            if _engine_closing.is_set():
                raise RuntimeError('Shutting down')
            if _idle_timer: _idle_timer.cancel()
            if _worker_process is None or _worker_process.poll() is not None:
                if _worker_process:
                    _worker_process.stdin.close()
                    _worker_process.stdout.close()
                _worker_process = subprocess.Popen(
                    [sys.executable,'-X','utf8','-u','-m','app.worker'],
                    cwd=str(Path(__file__).resolve().parents[1]),
                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                    text=True,encoding='utf-8',bufsize=1,
                    creationflags=(subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name=='nt' else 0,
                    env={**os.environ, 'OMP_NUM_THREADS':'2', 'OPENBLAS_NUM_THREADS':'2', 'MKL_NUM_THREADS':'2', 'NUMBA_NUM_THREADS':'2'},
                )
            process = _worker_process
        try:
            payload={'source':str(source.resolve()),'target':str(target.resolve()),'model':model,'edge':edge,'compute':compute}
            process.stdin.write(json.dumps(payload,ensure_ascii=True)+'\n')
            process.stdin.flush()
            read_reply(process, progress)
        except (OSError,ValueError) as exc:
            raise RuntimeError('Model unavailable. Try Lite.') from exc



        finally:
            _idle_timer=threading.Timer(180 if target.suffix=='.mask' else 60,_expire)
            _idle_timer.daemon=True
            _idle_timer.start()

_idle_timer=None
def _expire():
    with _worker_lock:
        if threading.current_thread() is _idle_timer:
            stop_engine()

atexit.register(stop_engine)

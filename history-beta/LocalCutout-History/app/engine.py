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


def infer_local(source: Path, target: Path, model: str, progress=None, edge='natural', compute='auto', resolution='source') -> None:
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
        from . import ps_memory
        with Image.open(source) as header:
            ps_memory.check(header.width*header.height,True)
        report('white_check')
        from .white import white_mask
        details={}
        with Image.open(source) as frame:
            quick=white_mask(frame,details)
        if quick is not None:
            target.write_bytes(quick.tobytes())
            report(dict(phase='white_done',**details))
            return
    else:
        details={}
    if target.suffix=='.mask':
        # Check again before either loading or reusing a model. A failed
        # fast-path classification never grants permission to start AI.
        from . import ps_memory
        ps_memory.check(0,False)
    report(dict(phase='initializing',**details))
    started = time.perf_counter()
    import onnxruntime as ort
    key=(model,compute)
    if key not in _sessions:
        report('model_loading')
        _sessions.clear()
        gc.collect()
        from .lite import prepared_path
        path=prepared_path() if target.suffix=='.mask' and model=='birefnet-general-lite' else None
        if path:
            from types import SimpleNamespace
            def direct(name,sess_opts,providers):
                return SimpleNamespace(inner_session=ort.InferenceSession(str(path),sess_options=sess_opts,providers=providers),direct_lite=True)
            try:
                _sessions[key]=create_session(model,compute,ort,direct)
            except Exception:
                print('Lite adapter unavailable, using standard session',file=sys.stderr)
        if key not in _sessions:
            from rembg import new_session
            _sessions[key]=create_session(model,compute,ort,new_session)
    session,backend,reason=_sessions[key]
    report({'phase':'backend_ready','backend':backend,'backend_reason':reason})
    loaded = time.perf_counter()
    with Image.open(source) as image:
        dpi = image.info.get('dpi')
        if isinstance(dpi, (tuple,list)) and len(dpi) == 2 and all(
                isinstance(v,(int,float)) and 0 < v <= 1000000 for v in dpi):
            if dpi[0] != dpi[1] and image.getexif().get(274) in (5,6,7,8):
                dpi = dpi[::-1]
        else:
            dpi = None
        if resolution in ('72','300'):
            dpi = (int(resolution),)*2
        elif resolution != 'source':
            raise ValueError('Invalid export resolution')
        ImageOps.exif_transpose(image, in_place=True)
        if image.mode != 'RGBA':
            image = image.convert('RGBA')
        report("inference")
        infer_started = time.perf_counter()
        # PNG expects straight RGB, not RGB multiplied by alpha. rembg's
        # default composite attenuates both colour and opacity against black,
        # producing dark fringes when the PNG is composited a second time.
        if getattr(session,'direct_lite',False):
            from .lite import predict
            try:
                mask=predict(session.inner_session,image)
            except (ValueError,IndexError,TypeError):
                _sessions.clear()
                del session
                from rembg import new_session
                _sessions[key]=create_session(model,compute,ort,new_session)
                session=_sessions[key][0]
        if not getattr(session,'direct_lite',False):
            from rembg import remove
            mask = remove(image, session=session, only_mask=True)
        if mask.mode != 'L':
            mask = mask.convert('L')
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
        result.save(target, format='PNG', compress_level=1, dpi=dpi)
        timings = dict(load=loaded-started, inference=inferred-infer_started, edges=refined-inferred, export=time.perf_counter()-refined)
        report({'phase':'exporting', 'stage_seconds':timings})
        print('CPU_TIMING '+json.dumps(timings), file=sys.stderr, flush=True)


def read_reply(process, progress=None, *, timeout=600) -> dict:
    """Bound silent stages. Never leave a watchdog attached to a reused worker."""
    expired = threading.Event()
    def interrupt():
        if process.poll() is None:
            expired.set()
            try:
                process.kill()
            except OSError:
                pass

    def arm(delay):
        timer = threading.Timer(delay, interrupt)
        timer.daemon = True
        timer.start()
        return timer

    timer = arm(timeout)
    def update(event):
        nonlocal timer
        timer.cancel()
        timer.join()
        if expired.is_set():
            raise RuntimeError('Worker timed out')
        # Optional models can require a substantial download on first use.
        timer = arm(max(1800, timeout) if event.get('phase') == 'model_loading' else timeout)
        if progress:
            progress(event)

    try:
        return _read_messages(process, update)
    finally:
        timer.cancel()
        timer.join()
        if expired.is_set():
            process.wait(timeout=5)
            raise RuntimeError('Processing timed out. Retry this image. The next image starts a fresh engine.')


def _read_messages(process, progress) -> dict:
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


def idle_seconds(target):
    # Release sooner between jobs under Windows memory pressure.
    if sys.platform == 'darwin':
        from .ps_memory import available
        if (available() or 0) < 2*1024**3:
            return 10
    if os.name == 'nt':
        import ctypes
        memory = (ctypes.c_ulonglong * 8)()
        memory[0] = ctypes.sizeof(memory)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
            if memory[2] < max(2 * 1024**3, memory[1] // 6):
                return 10
    return 600 if target.suffix == '.mask' else 60


def remove_image(source: Path, target: Path, model: str, progress=None, edge='natural', compute='auto', cancel_event=None, resolution='source') -> None:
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
            payload={'source':str(source.resolve()),'target':str(target.resolve()),'model':model,'edge':edge,'compute':compute,'dpi':resolution}
            process.stdin.write(json.dumps(payload,ensure_ascii=True)+'\n')
            process.stdin.flush()
            read_reply(process, progress)
        except (OSError,ValueError) as exc:
            raise RuntimeError('Model unavailable. Try Lite.') from exc



        finally:
            _idle_timer=threading.Timer(min(60,idle_seconds(target)),_expire,args=(target,time.monotonic()+idle_seconds(target)))
            _idle_timer.daemon=True
            _idle_timer.start()

_idle_timer=None
def _expire(target,deadline):
    global _idle_timer
    with _worker_lock:
        if threading.current_thread() is not _idle_timer:
            return
        remaining=deadline-time.monotonic()
        if remaining<=0 or idle_seconds(target)<=10:
            stop_engine()
        else:
            _idle_timer=threading.Timer(min(60,remaining),_expire,args=(target,deadline))
            _idle_timer.daemon=True
            _idle_timer.start()

atexit.register(stop_engine)

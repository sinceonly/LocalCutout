"""Single local service, opens the browser after health becomes ready."""
import json
import os
import socket
import threading
import time
import urllib.request
import webbrowser

HOST, PORT = '127.0.0.1', 8769
URL = f'http://{HOST}:{PORT}'


def healthy() -> bool:
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(URL+'/api/health',timeout=1) as response:
            data = json.load(response)
            return data.get('app')=='local-cutout' and data.get('local') is True and data.get('version')=='2.0' and data.get('instance_id')==os.environ.get('CUTOUT_INSTANCE_ID')
    except Exception:
        return False


def main() -> None:
    import uvicorn
    from app.server import create_app
    sock = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    try:
        sock.bind((HOST,PORT))
    except OSError:
        sock.close()
        if healthy():
            print('Local Cutout is already running. Opening browser.')
            webbrowser.open(URL)
            return
        raise RuntimeError(f'Port {PORT} is occupied by another program. Close that program and retry.')
    sock.listen(128)
    stop = threading.Event()
    def open_when_ready():
        for _ in range(100):
            if stop.is_set():
                return
            if healthy():
                if os.environ.get('CUTOUT_NO_BROWSER')!='1':
                    webbrowser.open(URL)
                return
            time.sleep(.2)
    threading.Thread(target=open_when_ready,daemon=True).start()
    print(f'Local Cutout: {URL}\nKeep this window open. Press Ctrl+C to stop.\nFirst use of each model downloads model files; please wait.')
    try:
        server = uvicorn.Server(uvicorn.Config(create_app(),host=HOST,port=PORT,proxy_headers=False,log_level='info',access_log=False,limit_concurrency=8))
        def watch_stop():
            from pathlib import Path
            marker = os.environ.get('CUTOUT_STOP_FILE')
            while not stop.is_set():
                if marker and Path(marker).exists():
                    server.should_exit = True
                    return
                time.sleep(.3)
        threading.Thread(target=watch_stop,daemon=True).start()
        server.run(sockets=[sock])
    finally:
        stop.set()
        sock.close()


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        print('Startup failed:',exc)
        raise SystemExit(1)

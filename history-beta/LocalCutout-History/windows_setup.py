"""Install into a project-local Windows virtual environment."""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path


def select_python() -> list[str]:
    for command in (['py','-3.12'], ['py','-3.11'], ['python']):
        try:
            result = subprocess.run(command+['-c','import sys,json; print(json.dumps(list(sys.version_info[:2])))'],capture_output=True,text=True,timeout=15,shell=False)
            if result.returncode==0 and json.loads(result.stdout.strip()) in ([3,11],[3,12]):
                return command
        except (OSError,subprocess.SubprocessError,ValueError):
            continue
    raise RuntimeError('Python 3.11 or 3.12 is required. Install 64-bit Python from https://www.python.org/downloads/windows/ and enable the Python launcher / Add python.exe to PATH.')


def install(root: Path) -> None:
    command = select_python()
    venv = root/'.venv'
    if not (venv/'Scripts'/'python.exe').exists():
        subprocess.run(command+['-m','venv',str(venv)],check=True,shell=False)
    python = str(venv/'Scripts'/'python.exe')
    subprocess.run([python,'-m','pip','install','--upgrade','pip'],check=True,shell=False)
    subprocess.run([python,'-m','pip','install','-r',str(root/'requirements.txt')],check=True,shell=False)


def main() -> int:
    try:
        install(Path(__file__).resolve().parent)
    except (RuntimeError,OSError,subprocess.SubprocessError) as exc:
        print('\nInstallation failed:',exc)
        print('Check Python version and Internet connection, then run install.bat again.')
        return 1
    print('\nInstallation complete. Double-click start.bat to open Local Cutout.')
    return 0


if __name__=='__main__':
    sys.exit(main())

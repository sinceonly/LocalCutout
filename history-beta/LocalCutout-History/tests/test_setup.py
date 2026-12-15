import subprocess
from pathlib import Path
import pytest
import windows_setup


def test_supported_python_selected_without_shell(monkeypatch):
    def probe(argv,**kwargs):
        assert kwargs.get('shell',False) is False
        return subprocess.CompletedProcess(argv,0,'[3, 12]')
    monkeypatch.setattr(windows_setup.subprocess,'run',probe)
    assert windows_setup.select_python()==['py','-3.12']


def test_unsupported_python_reported(monkeypatch):
    monkeypatch.setattr(windows_setup.subprocess,'run',lambda argv,**kwargs: subprocess.CompletedProcess(argv,0,'[3, 10]'))
    with pytest.raises(RuntimeError,match='3.11'):
        windows_setup.select_python()


def test_setup_keeps_spaces_and_stops_on_dependency_failure(tmp_path,monkeypatch):
    root = tmp_path/'中文 project'
    root.mkdir()
    calls = []
    monkeypatch.setattr(windows_setup,'select_python',lambda:['py','-3.12'])
    def run(argv,**kwargs):
        calls.append(argv)
        assert isinstance(argv,list)
        assert kwargs['check'] is True
        if '-r' in argv:
            raise subprocess.CalledProcessError(1,argv)
        return subprocess.CompletedProcess(argv,0)
    monkeypatch.setattr(windows_setup.subprocess,'run',run)
    with pytest.raises(subprocess.CalledProcessError):
        windows_setup.install(root)
    assert calls[0]==['py','-3.12','-m','venv',str(root/'.venv')]
    assert calls[-1][-1]==str(root/'requirements.txt')

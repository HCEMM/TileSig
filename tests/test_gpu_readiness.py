"""Readiness must require a working device, not only an importable module.
Fault injection below simulates unavailable CUDA; it is not hardware evidence.
"""
import sys
from types import SimpleNamespace
import pytest
from tilesig import gpu_bridge as gb, _gpu_linkage_worker as worker


def test_importable_cupy_without_device_is_not_available(monkeypatch):
    def no_device():raise RuntimeError('CUDA driver unavailable')
    monkeypatch.setitem(sys.modules,'cupy',SimpleNamespace(cuda=SimpleNamespace(runtime=SimpleNamespace(getDeviceCount=no_device))))
    monkeypatch.setattr(gb,'_AVAILABLE',None)
    assert gb.is_available(force=True) is False


def test_worker_never_says_ready_without_a_cuda_device(monkeypatch,capsys):
    def no_cuda(*a,**k):raise RuntimeError('No CUDA device')
    monkeypatch.setitem(sys.modules,'cupy',SimpleNamespace(zeros=no_cuda))
    monkeypatch.setattr(sys,'stdin',__import__('io').StringIO('QUIT\n'))
    worker.serve()
    assert 'READY' not in capsys.readouterr().out


def test_unc_path_rejects_unmapped_wsl_storage(monkeypatch):
    import ntpath
    monkeypatch.setattr(gb,'os',SimpleNamespace(path=ntpath))
    with pytest.raises(ValueError,match='UNC'):gb._to_wsl_path(r'\\server\share\matrix.npy')


def test_windows_drive_path_keeps_spaces(monkeypatch):
    import ntpath
    monkeypatch.setattr(gb,'os',SimpleNamespace(path=ntpath))
    assert gb._to_wsl_path(r'C:\heatmap data\X.npy')=='/mnt/c/heatmap data/X.npy'


def test_wsl_python_is_portable_and_configurable(monkeypatch):
    monkeypatch.delenv('HEATMAP_WSL_PYTHON', raising=False)
    assert gb._wsl_python() == 'python3'

    monkeypatch.setenv('HEATMAP_WSL_PYTHON', '/opt/tilesig/bin/python')
    assert gb._wsl_python() == '/opt/tilesig/bin/python'

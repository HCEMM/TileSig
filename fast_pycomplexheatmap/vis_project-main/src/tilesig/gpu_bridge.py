"""Local CUDA or Windows -> WSL bridge for Ward/complete linkage.

cuML/cupy are only available inside WSL on this machine, while the pipeline
runs on Windows.  This module keeps a *persistent* WSL Python worker alive (so
the expensive cupy/CUDA initialisation happens once), ships the input matrix to
it as ``.npy``, and receives back only the small linkage matrix.

The worker computes the condensed pairwise distances on the GPU and runs the
(CPU) hierarchical merge, so the result is exact Ward/complete with the full
dendrogram preserved.  If WSL/GPU is unavailable the caller falls back to CPU.
"""
import atexit
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time

_WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_gpu_linkage_worker.py')
_DEFAULT_WSL_PYTHON = 'python3'

_LOCK = threading.Lock()
_SERVER = None
_SERVER_TMP = None
_AVAILABLE = None


def _wsl_python():
    return os.environ.get('HEATMAP_WSL_PYTHON', _DEFAULT_WSL_PYTHON)


def _wsl_distro():
    return os.environ.get('HEATMAP_WSL_DISTRO', 'Ubuntu')


def _to_wsl_path(path):
    path = os.path.abspath(path)
    drive, rest = os.path.splitdrive(path)
    rest = rest.replace('\\', '/')
    if drive.startswith(('\\\\', '//')):
        raise ValueError('UNC paths need an explicitly mounted local drive for the WSL GPU bridge')
    if drive:
        return f'/mnt/{drive[0].lower()}{rest}'
    return rest


def _readline_timeout(proc, timeout):
    q = queue.Queue()

    def _reader():
        try:
            q.put(proc.stdout.readline())
        except Exception:
            q.put('')

    threading.Thread(target=_reader, daemon=True).start()
    try:
        return q.get(timeout=timeout)
    except queue.Empty:
        return None


def _start_server(timeout=120):
    global _SERVER, _SERVER_TMP
    if _SERVER is not None and _SERVER.poll() is None:
        return True
    _kill_server()
    try:
        _SERVER_TMP = tempfile.mkdtemp(prefix='heatmap_gpu_')
        cmd = ['wsl', '-d', _wsl_distro(), '--', _wsl_python(), _to_wsl_path(_WORKER), '--serve']
        _SERVER = subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            bufsize=1,
        )
        line = _readline_timeout(_SERVER, timeout)
        if line is None or line.strip() != 'READY':
            print(f" [GPU] WSL worker did not become ready: {line!r}")
            _kill_server()
            return False
        return True
    except Exception as e:
        print(f" [GPU] failed to start WSL worker: {e}")
        _kill_server()
        return False


def _kill_server():
    global _SERVER, _SERVER_TMP
    if _SERVER is not None:
        try:
            if _SERVER.poll() is None and _SERVER.stdin is not None:
                _SERVER.stdin.write('QUIT\n')
                _SERVER.stdin.flush()
                _SERVER.wait(timeout=5)
        except Exception:
            pass
        try:
            if _SERVER.poll() is None:
                _SERVER.kill()
        except Exception:
            pass
        for stream in (_SERVER.stdin, _SERVER.stdout):
            try:
                if stream is not None:
                    stream.close()
            except Exception:
                pass
        _SERVER = None
    if _SERVER_TMP is not None:
        shutil.rmtree(_SERVER_TMP, ignore_errors=True)
        _SERVER_TMP = None


atexit.register(_kill_server)


def is_available(force=False):
    """True if a CUDA allocation succeeds locally or in the WSL worker (cached)."""
    global _AVAILABLE
    if _AVAILABLE is not None and not force:
        return _AVAILABLE

    if sys.platform != 'win32':
        _AVAILABLE = _cupy_importable()
        return _AVAILABLE

    if shutil.which('wsl') is None:
        _AVAILABLE = False
        return _AVAILABLE

    with _LOCK:
        _AVAILABLE = _start_server()
    return _AVAILABLE


def _cupy_importable():
    try:
        import cupy as cp
        if cp.cuda.runtime.getDeviceCount() < 1:
            return False
        probe = cp.zeros(1)
        cp.cuda.Stream.null.synchronize()
        del probe
        return True
    except Exception:
        return False


def _local_linkage(data, method, pca_n, tile):
    from . import _gpu_linkage_worker as worker
    return worker.compute_linkage(data, method=method, pca_n=pca_n, tile=tile)


def _server_linkage(data, method, pca_n, tile, timeout=1800):
    import numpy as np

    if not _start_server():
        return None

    in_path = os.path.join(_SERVER_TMP, 'X.npy')
    out_path = os.path.join(_SERVER_TMP, 'Z.npy')
    np.save(in_path, np.ascontiguousarray(data, dtype=np.float32))
    if os.path.exists(out_path):
        os.remove(out_path)

    req = '\t'.join([
        _to_wsl_path(in_path), _to_wsl_path(out_path),
        method, str(int(pca_n or 0)), str(int(tile)),
    ])
    t0 = time.time()
    try:
        _SERVER.stdin.write(req + '\n')
        _SERVER.stdin.flush()
    except Exception as e:
        print(f" [GPU] WSL worker write failed: {e}")
        _kill_server()
        return None

    line = _readline_timeout(_SERVER, timeout)
    if line is None:
        print(" [GPU] WSL worker timed out")
        _kill_server()
        return None
    line = line.strip()
    if line.startswith('ERR') or line != 'OK' or not os.path.exists(out_path):
        print(f" [GPU] WSL worker error: {line}")
        return None

    Z = np.load(out_path)
    print(f" [GPU] WSL exact {method} linkage: {time.time() - t0:.2f}s (wall)")
    return Z


def gpu_linkage(data, method='ward', pca_n=0, tile=4096, timeout=1800):
    """Exact linkage matrix via GPU distances, or ``None`` on any failure.

    ``data`` is the observation matrix (n x d).  Returns a scipy/fastcluster
    compatible ``(n-1, 4)`` array.
    """
    if data is None or data.shape[0] < 2:
        return None
    if not is_available():
        return None
    try:
        if sys.platform == 'win32':
            with _LOCK:
                return _server_linkage(data, method, pca_n, tile, timeout=timeout)
        return _local_linkage(data, method, pca_n, tile)
    except Exception as e:
        print(f" [GPU] linkage failed, falling back to CPU: {e}")
        return None

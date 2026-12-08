import os
import sys
from pathlib import Path

os.environ.setdefault('MPLCONFIGDIR', '/tmp/fast_heatmap_matplotlib')
os.environ.setdefault('OMP_NUM_THREADS', '2')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

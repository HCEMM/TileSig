"""Operational documented workflows and optional dependency isolation."""
import os
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'src'


def test_documented_p09_workflows_export_from_real_backed_h5ad(tmp_path):
    script=ROOT/'workbench/examples/p09_workflows.py'
    result=subprocess.run([sys.executable,str(script),str(tmp_path)],cwd=ROOT,capture_output=True,text=True,timeout=60)
    assert result.returncode==0,result.stdout+result.stderr
    for name in ['configured.png','configured.svg','configured.pdf','pheatmap.svg','backed.png','settings.yaml','small.h5ad']:
        assert (tmp_path/name).stat().st_size>0


def test_optional_anndata_absence_keeps_core_rendering_available(tmp_path):
    script='''
import builtins
original=builtins.__import__
def without_anndata(name,*args,**kwargs):
    if name=='anndata' or name.startswith('anndata.'):
        raise ImportError('optional anndata intentionally absent')
    return original(name,*args,**kwargs)
builtins.__import__=without_anndata
import numpy as np
import tilesig as ts
p=ts.Heatmap(np.arange(6).reshape(2,3),row_cluster=False,col_cluster=False,z_score=False,dpi=96,width_mm=40)
p.save(OUTPUT)
try:ts.H5Data()
except ImportError as e:assert 'pip install anndata' in str(e)
else:raise AssertionError('missing optional dependency did not fail clearly')
'''.replace('OUTPUT',repr(str(tmp_path/'without-anndata.png')))
    env=dict(os.environ,PYTHONPATH=str(SRC))
    result=subprocess.run([sys.executable,'-c',script],env=env,capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stdout+result.stderr
    assert (tmp_path/'without-anndata.png').stat().st_size>0

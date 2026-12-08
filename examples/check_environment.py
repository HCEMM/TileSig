"""Small reproducible platform checks; never executes the scATAC harness.
Run with an installed tilesig, --out DIR [--gpu] [--tk].
"""
import argparse,contextlib,io,json,os,platform,sys,subprocess,importlib.metadata as md
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--gpu',action='store_true');p.add_argument('--tk',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
import numpy as np,pandas as pd,cv2
from scipy.spatial.distance import pdist
from scipy.cluster.hierarchy import linkage
import tilesig as ts
from tilesig import gpu_bridge as gb, _gpu_linkage_worker as worker
from threadpoolctl import threadpool_info
report={'platform':platform.platform(),'python':sys.version,'executable':sys.executable,'package':ts.__file__,'packages':{},'checks':{},'env':{k:os.environ.get(k) for k in ['DISPLAY','WAYLAND_DISPLAY','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','CUDA_PATH']}}
for pkg in ['numpy','pandas','scipy','fastcluster','opencv-python','cupy-cuda13x','cuml','umap-learn','anndata','numexpr','bottleneck']:
 try:report['packages'][pkg]=md.version(pkg)
 except md.PackageNotFoundError:report['packages'][pkg]=None
report['threadpools']=threadpool_info();report['opencv_threads']=cv2.getNumThreads()
import numexpr;report['numexpr_threads']=numexpr.get_num_threads()
def check(name,fun):
 try: report['checks'][name]={'status':'pass','detail':fun()}
 except Exception as e: report['checks'][name]={'status':'fail','error':repr(e)}
X=np.random.default_rng(210).normal(size=(29,9)).astype('float32')
def cpu():
 outputs=[]
 for threads in (1,2):
  cv2.setNumThreads(threads)
  ht=ts.Heatmap(pd.DataFrame(X),row_split=1,column_split=1,cluster_method='complete',z_score=False,use_gpu=False,dpi=96,width=65,height=42)
  ht.save(a.out/f'threads-{threads}.png');outputs.append(cv2.imread(str(a.out/f'threads-{threads}.png')))
  ht.save(a.out/'static.svg')
 np.testing.assert_array_equal(outputs[0],outputs[1])
 return 'Native PNG byte pixels identical with OpenCV threads 1/2; static SVG saved'
check('cpu_threads_native',cpu)
def fallback():
 result=gb.gpu_linkage(X,method='complete');actual=gb.is_available(force=True)
 if not actual:assert result is None
 ht=ts.Heatmap(pd.DataFrame(X),row_split=1,column_split=1,cluster_method='complete',z_score=False,use_gpu=True)
 cpu=ts.Heatmap(pd.DataFrame(X),row_split=1,column_split=1,cluster_method='complete',z_score=False,use_gpu=False)
 ht._compute_clustering();cpu._compute_clustering()
 np.testing.assert_allclose(ht.row_linkage,cpu.row_linkage,rtol=2e-5,atol=2e-5)
 return {'bridge_available':actual,'forced_path_matches_cpu':True,'hardware_execution_claim':False if not a.gpu else 'see dedicated GPU check'}
check('forced_gpu_or_cpu_fallback',fallback)
if a.gpu:
 def gpu():
  import cupy as cp
  props=cp.cuda.runtime.getDeviceProperties(0)
  # Prohibit the worker from hiding device failure behind scipy pdist.
  import scipy.spatial.distance as sd
  original=sd.pdist
  def forbidden(*args,**kwargs):raise AssertionError('GPU test fell back to CPU distances')
  sd.pdist=forbidden
  try:D=worker._condensed_euclidean_gpu(X,tile=7)
  finally:sd.pdist=original
  np.testing.assert_allclose(D,pdist(X),rtol=2e-5,atol=2e-5)
  for method in ['ward','complete']:
   Z=gb.gpu_linkage(X,method=method,tile=7)
   assert Z is not None
   np.testing.assert_allclose(Z,linkage(X,method=method),rtol=2e-5,atol=2e-5)
  cp.cuda.Stream.null.synchronize()
  return {'device':str(props['name']),'cupy':cp.__version__,'cuda_runtime':cp.cuda.runtime.runtimeGetVersion(),'driver':cp.cuda.runtime.driverGetVersion(),'no_cpu_distance_fallback':True,'max_distance_abs_error':float(np.max(np.abs(D-pdist(X)))),'fixture':list(X.shape),'tile':7,'methods':['ward','complete'],'precision':'float32 distances; compared to scipy, tolerance 2e-5; no speed claim'}
 check('real_cuda_distances_and_linkage',gpu)
if a.tk:
 def tk():
  import tkinter as tk,importlib.util
  script=Path(__file__).resolve().parents[1]/'workbench/scripts/heatmap_app.py'
  spec=importlib.util.spec_from_file_location('heatmap_app_probe',script);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
  root=tk.Tk()
  try:
   app=mod.HeatmapApp(root);root.update_idletasks();root.update()
   cfg=app._plot_config();cfg.use_gpu=False;cfg.row_split=1;cfg.col_split=1
   # Actual widget settings -> native engine -> export. Dataset loader not exercised.
   ts.ClusterMapPlotter(df=pd.DataFrame(X),config=cfg).save(a.out/'tk-settings.png')
   return {'tk':root.tk.call('info','patchlevel'),'screen':[root.winfo_screenwidth(),root.winfo_screenheight()],'window':[root.winfo_width(),root.winfo_height()],'widget_config_native_export':True,'legacy_dataset_loader_tested':False}
  finally:root.destroy()
 check('real_tk_window',tk)
(a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2));sys.exit(any(v['status']=='fail' for v in report['checks'].values()))

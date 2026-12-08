"""Configurable, restartable experiment controller. One measured worker at a time."""
import argparse
from collections import Counter
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import time

import numpy as np
import psutil

from benchmarks.synthetic.data import (
    COMMON_MEAN_TASKS, COMMON_ORDER_TASKS, ENGINES, NATIVE_TASKS, canonical_engine,
    expand, finite_overview, generate, identity, load_profile, matrix_digest, mean_orders, overview, preflight,
)
from validation.benchmark_suite import runner as shared

ROOT=Path(__file__).resolve().parents[2]
BASE=Path(__file__).resolve().parent
digest=shared.digest
atomic=shared.atomic
STATUSES=['success','timeout','memory_limit','oom_confirmed','unsupported','missing_dependency','missing_input',
          'preflight_rejected','validation_failed','error','interrupted']


def checkpoint(path, fingerprint):
    if path.exists():
        state=json.loads(path.read_text())
        if state['identity']!=fingerprint:raise ValueError('resume identity changed; select a new output directory')
        return state
    state={'identity':fingerprint,'runs':{}};atomic(path,state);return state


def config_identity(cfg):
    return identity({k:v for k,v in cfg.items() if k not in ('retry_failed','retain_inputs')})


def reusable(record):
    if record.get('status')!='success':return False
    p=Path(record.get('output_path',''))
    return p.is_file() and digest(p)==record.get('output_sha256')


def supervise(command, log_path, cfg):
    env={**os.environ,'MPLBACKEND':'Agg','MPLCONFIGDIR':'/tmp/tilesig-synthetic-mpl',
         **{k:str(cfg['threads']) for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','OPENCV_FOR_THREADS_NUM']}}
    start=time.monotonic();peak=None;phase_peak=None;threads=None;status='success';error='';p=None
    phase_path=log_path.parent/'phase.json'
    observed_phases=set()
    with log_path.open('w') as log:
        try:
            fd=shared._LEASE_FD
            p=subprocess.Popen(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=() if fd is None else (fd,))
            while p.poll() is None:
                try:
                    parent=psutil.Process(p.pid);tree=[parent]+parent.children(recursive=True)
                    rss=sum(q.memory_info().rss for q in tree if q.is_running())/1024**2
                    nt=sum(q.num_threads() for q in tree if q.is_running())
                    peak=max(peak or 0,rss);threads=max(threads or 0,nt)
                    phase=json.loads(phase_path.read_text())['phase'] if phase_path.exists() else 'imports'
                    observed_phases.add(phase)
                    if phase in ('render','clustering') or phase=='read' and cfg.get('mode')=='read_to_png':phase_peak=max(phase_peak or 0,rss)
                    if rss>cfg['memory_limit_mib']:status='memory_limit';error='sampled process-tree RSS exceeded configured watchdog limit';break
                except (psutil.NoSuchProcess,psutil.AccessDenied,json.JSONDecodeError):pass
                if time.monotonic()-start>cfg['timeout_s']:status='timeout';error='worker wall-clock limit exceeded';break
                time.sleep(cfg['sample_interval_s'])
            if status=='success' and p.returncode:status='error';error=f'worker exit {p.returncode}; no OOM inferred'
        except FileNotFoundError as exc:status='missing_dependency';error=str(exc)
        except (KeyboardInterrupt,InterruptedError):status='interrupted';error='controller interrupted'
        finally:
            if p is not None:
                # Kill any remaining members of the fresh session, even if its
                # leading process exited while an R/device descendant survived.
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                p.wait()
    return dict(status=status,error=error,worker_wall_s=time.monotonic()-start,
                sampled_tree_rss_lifetime_mib=peak,sampled_tree_rss_measured_mib=phase_peak,
                observed_max_tree_threads=threads,sampled_phases=sorted(observed_phases),
                returncode=p.returncode if p is not None else None)


def validate_png(path, canvas, bbox,allow_constant=False):
    from PIL import Image
    try:
        with Image.open(path) as im:
            im.load()
            if list(im.size)!=list(canvas):raise ValueError('PNG canvas dimensions differ')
            x,y,w,h=bbox
            if min(x,y)<-1 or x+w>im.width+1 or y+h>im.height+1:raise ValueError('heatmap body outside canvas')
            pixels=np.asarray(im.convert('RGB').crop((int(x),int(y),int(x+w),int(y+h))))
            if not pixels.size or np.ptp(pixels.astype(int))<3 and not allow_constant:raise ValueError('blank numeric image')
    except (FileNotFoundError,OSError) as exc:raise ValueError('PNG missing or unreadable') from exc


def environment():
    versions={}
    for name in ['numpy','pandas','scipy','matplotlib','PyComplexHeatmap','opencv-python','fastcluster','psutil','tilesig','threadpoolctl']:
        try:versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:versions[name]=None
    rscript=shutil.which('Rscript');r={}
    if rscript:
        script='.libPaths(c(".r-library",.libPaths())); cat(R.version.string,"\\n"); for(p in c("ComplexHeatmap","circlize","jsonlite")) cat(p,if(requireNamespace(p,quietly=TRUE)) as.character(packageVersion(p)) else "MISSING","\\n")'
        r['versions']=subprocess.run([rscript,'--vanilla','-e',script],cwd=ROOT,capture_output=True,text=True,timeout=30).stdout
        r['executable_sha256']=digest(rscript)
    cpu=next((line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')),platform.processor())
    gpu=shutil.which('nvidia-smi');gpu_info=None
    if gpu:
        gpu_info=subprocess.run([gpu,'--query-gpu=name,driver_version,memory.total','--format=csv,noheader'],capture_output=True,text=True,timeout=10).stdout.strip()
    git=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True)
    return dict(cpu=cpu,logical_cpus=psutil.cpu_count(),ram_bytes=psutil.virtual_memory().total,
                os=platform.platform(),python=sys.version,python_executable=sys.executable,versions=versions,r=r,
                gpu_inventory=gpu_info,gpu_used=False,cuda_runtime=None,
                git_commit=git.stdout.strip() if git.returncode==0 else None,
                git_dirty=subprocess.run(['git','status','--porcelain'],cwd=ROOT,capture_output=True,text=True).stdout if git.returncode==0 else None,
                git_note=None if git.returncode==0 else 'not a Git checkout; exact SHA256 source manifest retained',
                file_cache='uncontrolled OS warm-cache state; no system cache flush',
                rss_method='sampled sum of process-tree RSS; shared pages may be counted more than once; monitor in controller, not in sum')


def source_manifest():
    files=list(BASE.glob('*.py'))+list(BASE.glob('*.R'))+list(BASE.glob('*.json'))
    files+=list((ROOT/'src/tilesig').glob('*.py'))
    files+=[ROOT/'validation/benchmark_suite'/name for name in ['runner.py','protocol.py']]
    # Pin actual installed Python reference source, not only its version string.
    import importlib.util
    spec=importlib.util.find_spec('PyComplexHeatmap')
    if spec and spec.origin:files+=list(Path(spec.origin).parent.glob('*.py'))
    return {str(p.resolve()):digest(p) for p in files}


def geometry(run,cfg,limits=None):
    from benchmarks.synthetic.adapters import native
    from tilesig.appearance import compute_layout
    probe={**cfg,**run,'limits':limits or [-3.,3.]}
    shape=tuple(run['shape']) if run['feature_level']=='L2' else (10,10)
    p=native(np.zeros(shape,dtype=np.float32),probe);p._compute_clustering();layout=compute_layout(p)
    # Shared body, generous common decoration margins; exact canvas for all.
    bbox=[float(layout[k]) for k in ('heatmap_x','heatmap_y','heatmap_w','heatmap_h')]
    return dict(canvas_px=[int(layout['full_w']),int(layout['full_h'])],body_bbox_px=bbox)


def control_colors(path,bbox,matrix,limits):
    """Check small finite matrices with enough room to sample cell interiors."""
    x,y,w,h=bbox
    nr,nc=matrix.shape
    if max(matrix.shape)>100 or min(w/nc,h/nr)<2 or not np.isfinite(matrix).all():return None
    from PIL import Image
    from matplotlib.colors import LinearSegmentedColormap
    from benchmarks.synthetic.adapters import COLORS
    cmap=LinearSegmentedColormap.from_list('audit',COLORS,N=256)
    pixels=np.asarray(Image.open(path).convert('RGB'))
    errors=[]
    for ri in range(matrix.shape[0]):
        for ci in range(matrix.shape[1]):
            py=min(pixels.shape[0]-1,int(y+(ri+.5)*h/matrix.shape[0]));px=min(pixels.shape[1]-1,int(x+(ci+.5)*w/matrix.shape[1]))
            v=np.clip((matrix[ri,ci]-limits[0])/(limits[1]-limits[0]),0,1)
            expected=np.asarray(cmap(float(v))[:3])*255
            errors.append(float(np.max(np.abs(pixels[py,px].astype(float)-expected))))
    error=max(errors)
    if error>12:raise ValueError(f'cell-centre colour/orientation control failed: max channel error {error:.1f}/255 >12/255')
    return error


def validate_render(matrix, run, config, record, directory):
    task = run['task']
    matched = run['profile'] == 'matrix_options'
    order_file = directory / 'source_order.i32'
    actual = matrix
    if matched and task in COMMON_ORDER_TASKS:
        orders = mean_orders(matrix)
        if not np.array_equal(np.fromfile(order_file, dtype='<i4'), np.concatenate(orders)):
            raise ValueError('worker applied a different source permutation')
        actual = matrix[np.ix_(*orders)]
    if matched and task in COMMON_MEAN_TASKS:
        actual = finite_overview(actual, run['body_px'][::-1])
    elif task == 'common_mean_overview':
        actual = overview(matrix, run['body_px'][::-1])
    if order_file.exists():
        record.update(source_order_path=str(order_file), source_order_sha256=digest(order_file))
    if matched and list(actual.shape) != record['effective_shape']:
        raise ValueError('worker rendered a different effective matrix shape')

    artifact = directory / 'output.png'
    bbox = record['body_bbox_px']
    if not np.allclose(bbox[2:], run['body_px'], atol=1, rtol=0):
        raise ValueError('numeric body dimensions differ')
    validate_png(artifact, config['canvas_px'], bbox, allow_constant=bool(np.nanmax(actual) == np.nanmin(actual)))
    if run['engine'] == 'r_complexheatmap':
        actual_file = directory / 'actual.f64'
        transmitted = np.memmap(actual_file, dtype='<f8', mode='r', shape=actual.shape, order='F')
        rendered = hashlib.sha256()
        for i in range(0, len(actual), 64):
            values = transmitted[i:i+64]
            if not np.allclose(values, actual[i:i+64], rtol=1e-6, atol=1e-7, equal_nan=True):
                raise ValueError('R binary input/overview mismatch')
            if matched:
                rendered.update(np.ascontiguousarray(values, dtype='<f4'))
        if matched:
            record['effective_input_sha256'] = rendered.hexdigest()
        del values, transmitted
        actual_file.unlink()
    if matched:
        expected = matrix_digest(actual)
        if record.get('effective_input_sha256') != expected:
            raise ValueError('effective float32 input hash differs from the common calculation')
    record['cell_center_max_error_255'] = None if task in NATIVE_TASKS else control_colors(
        artifact, bbox, actual, config['limits'],
    )
    record['png_bytes'] = artifact.stat().st_size
    record['cells_per_render_s'] = int(np.prod(run['shape'])) / record['render_png_s'] if record['render_png_s'] > 0 else None
    return artifact


def execute(cfg,out):
    from datetime import datetime,timezone
    cfg = {**cfg, 'engines': [canonical_engine(engine) for engine in cfg['engines']]}
    sys.path.insert(0,str(ROOT/'src'))
    runs=expand(cfg);out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    env=environment();hashes=source_manifest();env_id=identity(env);config_id=config_identity(cfg);code_id=identity(hashes)
    full_id=identity({'config':config_id,'environment':env_id,'code':code_id})
    with shared.runner_lease(Path('/tmp/tilesig-benchmark-lease')):
        state=checkpoint(out/'checkpoint.json',full_id)
        atomic(out/'benchmark_config.json',cfg);atomic(out/'benchmark_environment.json',{**env,'environment_id':env_id})
        atomic(out/'benchmark_manifest.json',dict(identity=full_id,config_id=config_id,code_id=code_id,source_hashes=hashes,
               planned_runs=len(runs),statuses=STATUSES,monitor_sample_interval_s=cfg['sample_interval_s'],
               session_id=state.setdefault('session_id',datetime.now(timezone.utc).isoformat()),
               timing='loaded_to_png starts after the matrix is loaded and includes ordering, block means, constructor, preparation, drawing, encoding and close when applicable; render_png isolates constructor through close; read_to_png also includes the original binary read; imports, generation and output validation are separate',
               monitor='sampled process-tree RSS; not guaranteed true peak; full-lifetime and measured-phase maxima separate',
               export_s=None,render_only='unsupported',png_compression='requested 6; actual encoder defaults differ by library',
               resampling='full_input: package rasterization (backend-specific pixel coverage); common_mean_overview: shared bin means; cell_resolution: body pixel per input cell',
               matrix_options='Stable descending means calculated on the original row and column axes, then shared floor-ended block means where enabled.',
               native_matrix_options='TileSig Heatmap angular SVD ordering and arithmetic raster block means, where enabled.'))
        cache={};geom={};current_input=None;input_path=out/'input.bin'
        try:
            for run in runs:
                key=run['run_id'];previous=state['runs'].get(key)
                if previous:
                    if reusable(previous):continue
                    if previous['status']=='success':raise ValueError('completed output missing/changed; select a fresh output directory')
                    if not cfg['retry_failed']:continue
                rec={**run,'status':'interrupted','attempted':False,'environment_id':env_id,'config_id':config_id,'code_id':code_id,
                     'session_id':state['session_id'],'timestamp_utc':datetime.now(timezone.utc).isoformat(),
                     'schedule_seed':cfg['schedule_seed'],'sample_interval_s':cfg['sample_interval_s'],
                     'rss_limit_mib':cfg['memory_limit_mib'],'timeout_s':cfg['timeout_s'],'requested_threads':cfg['threads'],
                     'storage':'dense','backend':'cpu','temperature':'fresh process; OS file cache uncontrolled',
                     'normalization':'none','resampling':run['task'],'png_compression_requested':cfg['png_compression']}
                status,reason=preflight(run,cfg)
                rec.update(status=status,error=reason)
                if status=='ready':
                    dest=out/'logs'/key;dest.mkdir(parents=True,exist_ok=True)
                    if current_input!=run['input_id']:
                        x=generate(tuple(run['shape']),run['family'],run['dataset_seed'],run['requested_dtype'],run['parameters'])
                        x.T.astype('<f4' if x.dtype==np.float32 else '<f8').tofile(input_path)
                        current_input=run['input_id']
                        finite=x[np.isfinite(x)];lo=float(finite.min());hi=float(finite.max())
                        if lo==hi:lo-=.5;hi+=.5
                        cache=dict(input_sha256=digest(input_path),limits=[lo,hi])
                    config={**cfg,**run,**cache,'run_dir':str(dest),'input_path':str(input_path)}
                    # L2 deliberately bounded: all labels only for <=100 rows/cols.
                    if run['feature_level']=='L2' and max(run['shape'])>100:
                        rec.update(status='unsupported',error='all-label task restricted to <=100 per axis; sparse tick rule not validated')
                    else:
                        gkey=(tuple(run['body_px']),run['feature_level'],tuple(run['shape']) if run['feature_level']=='L2' else None,run['annotation_count'],tuple(cache['limits']))
                        if gkey not in geom:geom[gkey]=geometry(run,cfg,cache['limits'])
                        config.update(geom[gkey]);atomic(dest/'config.json',config)
                        for name in ['phase.json','worker.json','output.png','actual.f64','linkage.npy','linkage.json','source_order.i32']:(dest/name).unlink(missing_ok=True)
                        command=[sys.executable,str(BASE/'worker.py'),str(dest/'config.json')]
                        if run['engine']=='r_complexheatmap':command=[shutil.which('Rscript') or 'Rscript','--vanilla',str(BASE/'worker.R'),str(dest/'config.json')]
                        measured=supervise(command,dest/'process.log',config);rec.update(measured,**cache,log_path=str(dest/'process.log'),attempted=measured['returncode'] is not None)
                        if measured['status']=='success':
                            try:
                                worker=json.loads((dest/'worker.json').read_text())
                                rec.update(worker)
                                if rec['status']=='success':
                                    if run['mode']=='clustering_only':
                                        artifact=dest/('linkage.json' if run['engine']=='r_complexheatmap' else 'linkage.npy')
                                    else:
                                        artifact=validate_render(x,run,config,rec,dest)
                                    rec.update(output_path=str(artifact),output_sha256=digest(artifact),validation_pass=True)
                            except Exception as exc:rec.update(status='validation_failed',error=str(exc))
                if rec['status']!='success':
                    for name in ['loaded_to_png_s','render_png_s','read_to_png_s','clustering_s']:rec.pop(name,None)
                state['runs'][key]=rec;atomic(out/'checkpoint.json',state)
                print(f"{run['profile']} {run['shape']} {run['family']} seed={run['dataset_seed']} repeat={run['repeat_id']} {run['engine']}: {rec['status']} {rec.get('error','')}",flush=True)
                if rec['status']=='interrupted':break
        finally:
            if not cfg['retain_inputs']:input_path.unlink(missing_ok=True)
        return state


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile',default='smoke');p.add_argument('--config',type=Path)
    p.add_argument('--output',type=Path);p.add_argument('--dry-run',action='store_true')
    p.add_argument('--engines',nargs='+',type=canonical_engine,choices=ENGINES)
    p.add_argument('--enable-stress',action='store_true');p.add_argument('--retry-failed',action='store_true')
    args=p.parse_args();cfg=json.loads(args.config.read_text()) if args.config else load_profile(args.profile)
    cfg['engines'] = args.engines or [canonical_engine(engine) for engine in cfg['engines']]
    if args.enable_stress:cfg['enable_stress']=True
    if args.retry_failed:cfg['retry_failed']=True
    runs=expand(cfg)
    if args.dry_run:
        print(json.dumps(dict(planned_runs=len(runs),dataset_seeds=cfg['dataset_seeds'],schedule_seed=cfg['schedule_seed'],
              engines=cfg['engines'],limits={k:cfg[k] for k in ['timeout_s','memory_limit_mib','sample_interval_s','max_canvas_pixels','max_input_bytes']},
              cases=list({r['case_id']:{k:v for k,v in r.items() if k not in ['run_id','engine','schedule_order','dataset_seed','repeat_id','input_id']} for r in runs}.values()),
              preflight_counts=dict(Counter(preflight(r,cfg)[0] for r in runs))),indent=2));return
    if args.output is None:p.error('--output is required for execution; select a new experiment directory')
    def stop(signum,frame):raise InterruptedError('controller terminated')
    signal.signal(signal.SIGTERM,stop)
    execute(cfg,args.output)


if __name__=='__main__':main()

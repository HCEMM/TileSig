"""Timing is eligible for comparison only after numeric and geometry gates."""
import importlib.util
from pathlib import Path
import numpy as np
import pytest

def module():
    path=Path(__file__).resolve().parents[1]/'validation/benchmark_suite/runner.py'
    s=importlib.util.spec_from_file_location('benchmark_runner',path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def test_validation_accepts_equivalent_reordered_values(tmp_path):
    expected=np.arange(12,dtype=np.float32).reshape(3,4)
    c=dict(display_shape=[3,4],cluster='both',body_px=[40,30],canvas_px=[60,50])
    r=dict(row_order=[2,0,1],column_order=[1,3,0,2],body_bbox_px=[10,10,40,30])
    expected[np.ix_(r['row_order'],r['column_order'])].T.tofile(tmp_path/'actual.f32')
    assert module().validate_numeric(c,r,tmp_path,expected)['numeric_pass']

def test_validation_rejects_duplicate_order_and_wrong_values(tmp_path):
    expected=np.arange(12,dtype=np.float32).reshape(3,4)
    c=dict(display_shape=[3,4],cluster='both',body_px=[40,30],canvas_px=[60,50])
    r=dict(row_order=[0,0,2],column_order=[0,1,2,3],body_bbox_px=[10,10,40,30])
    expected.T.tofile(tmp_path/'actual.f32')
    with pytest.raises(ValueError,match='permutation'):module().validate_numeric(c,r,tmp_path,expected)
    r['row_order']=[0,1,2];(expected+1).T.tofile(tmp_path/'actual.f32')
    with pytest.raises(ValueError,match='values'):module().validate_numeric(c,r,tmp_path,expected)

def test_resume_fingerprint_detects_changed_worker_and_input():
    m=module();a={'worker':'a','input':'b'}
    assert m.fingerprint(a)==m.fingerprint(dict(reversed(list(a.items()))))
    assert m.fingerprint(a)!=m.fingerprint({**a,'worker':'changed'})

def test_clustering_gate_rejects_valid_but_different_hierarchy():
    from scipy.cluster.hierarchy import linkage
    x=np.array([[0,0],[1,0],[5,0],[5,2]],dtype=float)
    z=linkage(x,method='complete');c=dict(cluster='rows');r=dict(trees={'row':z.tolist()})
    assert module().validate_clustering(c,r,x)['cluster_axes_checked']==['row']
    z[-1,2]+=1;r['trees']['row']=z.tolist()
    with pytest.raises(ValueError,match='hierarchy differs'):module().validate_clustering(c,r,x)

def test_body_size_alone_cannot_hide_clipped_data(tmp_path):
    x=np.zeros((3,4),np.float32);x.T.tofile(tmp_path/'actual.f32')
    c=dict(display_shape=[3,4],cluster='none',body_px=[40,30],canvas_px=[60,50])
    r=dict(row_order=[0,1,2],column_order=[0,1,2,3],body_bbox_px=[-5,10,40,30])
    with pytest.raises(ValueError,match='clipped'):module().validate_numeric(c,r,tmp_path,x)

def test_r_partition_edges_do_not_overflow_32bit_integer_products():
    import shutil,subprocess
    if not shutil.which('Rscript'):pytest.skip('Optional R benchmark adapter')
    helper=Path(__file__).resolve().parents[1]/'validation/benchmark_suite/protocol.R'
    expr=f"source('{helper}');e=partition_edges(1000000L,2400L);stopifnot(all(is.finite(e)),length(e)==2401,tail(e,1)==1000000,all(diff(e)>0))"
    subprocess.run(['Rscript','--vanilla','-e',expr],check=True,capture_output=True)

def test_only_one_runner_can_own_the_measurement_directory(tmp_path):
    m=module()
    with m.runner_lease(tmp_path):
        with pytest.raises(RuntimeError,match='active'):
            with m.runner_lease(tmp_path):pass
    with m.runner_lease(tmp_path):pass

def test_launch_timing_includes_interpreter_and_excludes_validation():
    m=module();r=dict(measured_seconds=2.5)
    assert m.export_timing('B',r,100.,dict(unix_seconds=104.))['measured_seconds']==4.
    assert m.export_timing('A',r,100.,dict(unix_seconds=104.))['measured_seconds']==2.5

def test_interrupted_polling_terminates_worker_before_releasing_lease(tmp_path,monkeypatch):
    import subprocess,sys
    m=module();original=subprocess.Popen;children=[]
    def start(cmd,**kw):
        p=original([sys.executable,'-c','import time;time.sleep(60)'],**kw);children.append(p);return p
    monkeypatch.setattr(m.subprocess,'Popen',start)
    monkeypatch.setattr(m,'memory_tree',lambda pid:(_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        with m.runner_lease(tmp_path):
            with pytest.raises(KeyboardInterrupt):m.run_worker({},'native',tmp_path/'run')
            assert children[0].poll() is not None
    finally:
        for p in children:
            if p.poll() is None:p.kill();p.wait()

def test_abrupt_controller_exit_leaves_lease_owned_by_live_child(tmp_path):
    import subprocess,sys,os,signal,time
    path=Path(__file__).resolve().parents[1]/'validation/benchmark_suite/runner.py'
    script=f"""import importlib.util,subprocess,sys,os
from pathlib import Path
s=importlib.util.spec_from_file_location('r',{str(path)!r});m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
with m.runner_lease({str(tmp_path)!r}):
 p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'],pass_fds=(m._LEASE_FD,),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 Path({str(tmp_path/'pid')!r}).write_text(str(p.pid))
 os._exit(0)
"""
    subprocess.run([sys.executable,'-c',script],check=True,capture_output=True)
    pid=int((tmp_path/'pid').read_text())
    try:
        with pytest.raises(RuntimeError,match='active'):
            with module().runner_lease(tmp_path):pass
    finally:os.kill(pid,signal.SIGTERM)
    for _ in range(100):
        try:
            with module().runner_lease(tmp_path):return
        except RuntimeError:time.sleep(.02)
    pytest.fail('Lease remained held after worker exit')

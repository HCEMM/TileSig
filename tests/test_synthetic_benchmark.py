"""Synthetic experiments: catch false pairing, allocation and recovery claims."""
import importlib
import json
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_requested_size_series_has_exact_six_squares():
    m=data_module();cfg=m.load_profile('requested_sizes');runs=m.expand(cfg)
    assert len(runs)==18
    assert {tuple(r['shape']) for r in runs}=={(10,10),(100,100),(1000,1000),(2500,2500),(5000,5000),(10000,10000)}
    assert {r['dataset_seed'] for r in runs}=={1001}


def test_matrix_option_series_pairs_all_engines_on_the_same_inputs():
    m = data_module()
    cfg = m.load_profile('matrix_options')
    runs = m.expand(cfg)
    assert len(runs) == len({run['run_id'] for run in runs}) == 36
    for size in (2500, 5000, 10000):
        batch = [run for run in runs if run['shape'] == [size, size]]
        assert {run['task'] for run in batch} == {
            'full_input', 'common_mean_overview', 'common_ordered', 'common_ordered_mean_overview',
        }
        assert len({run['input_id'] for run in batch}) == 1
        assert [run['schedule_order'] for run in batch] == list(range(12))
        assert all(m.preflight(run, cfg)[0] == 'ready' for run in batch)
    assert m.expand(cfg) == runs


def test_shared_order_has_stable_ties_and_is_applied_before_block_means():
    m = data_module()
    matrix = np.array([[0, 4, 0, 6], [1, 3, 1, 5], [8, 2, 8, 8]], dtype=np.float32)
    orders = m.mean_orders(matrix)
    np.testing.assert_array_equal(orders[0], [2, 0, 1])
    np.testing.assert_array_equal(orders[1], [3, 0, 1, 2])
    np.testing.assert_array_equal(m.finite_overview(matrix[np.ix_(*orders)], (2, 2)), [[8, 5], [3, 2]])


def test_cell_centre_colour_audit_requires_resolvable_cells(tmp_path):
    from PIL import Image
    from benchmarks.synthetic.run import control_colors

    path = tmp_path / 'single-pixel.png'
    Image.new('RGB', (4, 4), 'black').save(path)
    matrix = np.arange(16, dtype=np.float32).reshape(4, 4)
    assert control_colors(path, (0, 0, 4, 4), matrix, [0, 15]) is None


def test_r_legend_small_midpoint_does_not_clip_numeric_body(tmp_path):
    import subprocess
    import shutil
    from benchmarks.synthetic.run import geometry
    if not shutil.which('Rscript'):pytest.skip('Rscript missing')
    cfg={**data_module().load_profile('smoke'),**data_module().expand(data_module().load_profile('smoke'))[0]}
    cfg.update(engine='r_complexheatmap',run_dir=str(tmp_path),shape=[10,10],body_px=[512,512],limits=[-5.283358097076416,5.301699638366699])
    cfg.update(geometry(cfg,cfg,cfg['limits']))
    cfg['input_path']=str(tmp_path/'input.bin')
    np.arange(100,dtype='<f4').reshape(10,10).T.tofile(cfg['input_path'])
    path=tmp_path/'config.json';path.write_text(json.dumps(cfg))
    subprocess.run(['Rscript','--vanilla',str(ROOT/'benchmarks/synthetic/worker.R'),str(path)],cwd=ROOT,check=True,capture_output=True)
    result=json.loads((tmp_path/'worker.json').read_text())
    assert result['status']=='success',result
    x,y,w,h=result['body_bbox_px'];cw,ch=cfg['canvas_px']
    assert x>=0 and y>=0 and x+w<=cw and y+h<=ch


def data_module():
    return importlib.import_module('benchmarks.synthetic.data')


def test_generators_repeat_exactly_and_distinguish_independent_datasets():
    m = data_module()
    for family in ['uniform', 'normal', 'block_structured', 'zero_inflated', 'biological_like']:
        a = m.generate((17, 23), family, 1001, 'float32', {})
        np.testing.assert_array_equal(a, m.generate((17, 23), family, 1001, 'float32', {}))
        assert not np.array_equal(a, m.generate((17, 23), family, 1002, 'float32', {}))
        assert a.dtype == np.float32
    x = m.generate((100, 100), 'zero_inflated', 1, 'float64', {'zero_fraction': .99})
    assert .98 < (x == 0).mean() < 1
    assert m.generate((10, 10), 'biological_like', 1, 'float32', {}).min() >= 0


def test_profile_counts_keep_seeds_separate_from_technical_repeats():
    m = data_module()
    smoke = m.load_profile('smoke')
    runs = m.expand(smoke)
    assert len(runs) == 9
    assert {r['dataset_seed'] for r in runs} == {1001}
    assert {r['repeat_id'] for r in runs} == {1}
    assert {tuple(r['shape']) for r in runs} == {(10, 10), (100, 100), (1000, 1000)}
    scaling = m.expand(m.load_profile('scaling'))
    assert len(scaling) == 1080  # 4 small * 30 + 6 larger * 10, 2 families, 3 engines
    assert any(r['shape'] == [10000, 10000] for r in scaling)
    assert len(m.expand(m.load_profile('repeatability'))) == 270
    shapes = m.expand(m.load_profile('shapes'))
    assert {tuple(r['shape']) for r in shapes} >= {(100, 1000), (1000, 100), (10000, 100000)}
    assert m.expand(smoke) == runs


def test_preflight_rejects_before_allocating_and_requires_explicit_stress():
    m = data_module()
    c = m.load_profile('smoke')
    assert m.preflight({**m.expand(c)[0], 'shape': [100000, 100000]}, c)[0] == 'preflight_rejected'
    with pytest.raises(ValueError, match='stress'):
        m.expand(m.load_profile('stress'))
    assert len(m.expand({**m.load_profile('stress'), 'enable_stress': True})) > 0
    for bad in [0, -1, True]:
        with pytest.raises(ValueError):
            m.expand({**c, 'repeats': bad})


def test_shared_overview_mean_includes_all_values():
    m = data_module()
    x = np.arange(24, dtype=np.float32).reshape(4, 6)
    np.testing.assert_allclose(m.overview(x, (2, 3)), [[3.5, 5.5, 7.5], [15.5, 17.5, 19.5]])


def test_edge_cases_are_explicit_and_float64_is_preserved():
    m = data_module()
    x = m.generate((4, 5), 'edge_cases', 1, 'float64', {'variant': 'nan'})
    assert np.isnan(x[0, 0]) and x.dtype == np.float64
    np.testing.assert_array_equal(m.generate((4, 5), 'edge_cases', 1, 'float64', {'variant': 'constant'}), np.ones((4, 5)))


def test_watchdog_reports_timeout_error_and_memory_limit(tmp_path):
    m = importlib.import_module('benchmarks.synthetic.run')
    c = data_module().load_profile('smoke')
    for command, limits, want in [
        ([sys.executable, '-c', 'import time; time.sleep(10)'], {'timeout_s': .15}, 'timeout'),
        ([sys.executable, '-c', 'raise RuntimeError("bad output")'], {}, 'error'),
        ([sys.executable, '-c', 'import time; a=bytearray(20_000_000); time.sleep(1)'], {'memory_limit_mib': 5}, 'memory_limit'),
        (['/definitely/missing/benchmark-rscript'], {}, 'missing_dependency'),
    ]:
        r=m.supervise(command,tmp_path/'process.log',{**c,**limits})
        assert r['status']==want
        assert r.get('render_png_s') is None


def test_resume_rejects_changed_identity_and_changed_outputs(tmp_path):
    m = importlib.import_module('benchmarks.synthetic.run')
    out=tmp_path/'output.png';out.write_bytes(b'abc')
    record={'status':'success','output_path':str(out),'output_sha256':m.digest(out)}
    assert m.reusable(record)
    out.write_bytes(b'def')
    assert not m.reusable(record)
    assert not m.reusable({'status':'interrupted'})
    state=tmp_path/'checkpoint.json'
    m.checkpoint(state,'first')
    with pytest.raises(ValueError,match='identity'):
        m.checkpoint(state,'second')


def test_png_validation_rejects_missing_wrong_size_and_blank(tmp_path):
    from PIL import Image
    m = importlib.import_module('benchmarks.synthetic.run')
    with pytest.raises(ValueError): m.validate_png(tmp_path/'missing.png',[10,10],[0,0,10,10])
    p=tmp_path/'a.png';Image.new('RGB',(10,10),'white').save(p)
    with pytest.raises(ValueError): m.validate_png(p,[20,20],[0,0,10,10])
    with pytest.raises(ValueError): m.validate_png(p,[10,10],[0,0,10,10])
    # A constant white numeric body is valid when the input is explicitly constant.
    m.validate_png(p,[10,10],[0,0,10,10],allow_constant=True)


def test_dry_run_does_not_generate_inputs_or_outputs(tmp_path):
    import subprocess
    target=tmp_path/'never-created'
    result=subprocess.run([sys.executable,'-m','benchmarks.synthetic.run','--profile','smoke','--dry-run','--output',str(target)],cwd=ROOT,capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    assert json.loads(result.stdout)['planned_runs']==9
    assert not target.exists()


def test_native_adapter_accepts_source_api_and_keeps_requested_body(tmp_path):
    from benchmarks.synthetic.adapters import native
    c={**data_module().load_profile('smoke'),'feature_level':'L1','limits':[-3,3],'body_px':[128,128],'annotation_count':0}
    p=native(np.arange(100,dtype=np.float32).reshape(10,10)/100,c)
    p.save(tmp_path/'native.png')
    assert p._last_layout['heatmap_w']==pytest.approx(128,abs=1)
    assert p.render_backend=='cpu_tiled'


def test_all_label_task_does_not_silently_subsample_native_labels():
    from benchmarks.synthetic.adapters import native
    c={**data_module().load_profile('smoke'),'feature_level':'L2','limits':[-3,3],'body_px':[512,512],'annotation_count':0}
    p=native(np.zeros((100,100),dtype=np.float32),c)
    assert p.label_policy=='all'


def test_summary_does_not_hide_failures_or_pair_different_inputs():
    m=importlib.import_module('benchmarks.synthetic.report')
    base=dict(case_id='a',input_id='input1',profile='scaling',task='full_input',shape=[10,10],family='normal',
              requested_dtype='float32',mode='render_png',feature_level='L1',annotation_count=0,body_px=[2048,2048],
              dataset_seed=1001,repeat_id=1,status='success',sampled_tree_rss_lifetime_mib=50,png_bytes=100)
    records=[{**base,'engine':'tilesig','render_png_s':2},
             {**base,'engine':'pycomplexheatmap','render_png_s':6},
             {**base,'engine':'r_complexheatmap','render_png_s':10},
             {**base,'engine':'tilesig','input_id':'other','repeat_id':2,'status':'timeout'},
             {**base,'engine':'pycomplexheatmap','input_id':'unpaired','repeat_id':2,'render_png_s':100}]
    summary=m.summarize(records)
    native=next(r for r in summary if r['engine']=='tilesig')
    assert native['planned_n']==2 and native['attempted_n']==2 and native['success_n']==1
    assert native['render_png_s_median']==2 and native['success_rate']==.5
    assert 'timeout' in m.html_table(summary)
    paired=m.paired_speedups(records,seed=7)
    assert {r['reference']:r['median_paired_ratio'] for r in paired}=={'pycomplexheatmap':3,'r_complexheatmap':5}
    assert all(r['pair_n']==1 and r['ci95_low'] is None for r in paired)
    # The summary must never merge another feature/mode/task under case a.
    with pytest.raises(ValueError,match='case_id'):
        m.summarize(records+[{**records[0],'task':'common_mean_overview'}])


def test_seed_clustered_bootstrap_is_reproducible():
    m=importlib.import_module('benchmarks.synthetic.report')
    rows=[{'dataset_seed':seed,'ratio':float(seed+i)} for seed in range(1,5) for i in range(3)]
    a=m.cluster_interval(rows,7,500)
    assert a==m.cluster_interval(rows,7,500)
    assert a[0]<=3.5<=a[1]


def test_three_library_binary_geometry_and_pixel_controls(tmp_path):
    m=importlib.import_module('benchmarks.synthetic.run')
    cfg={**data_module().load_profile('smoke'),'shapes':[[10,10]],'body_px':[128,128]}
    state=m.execute(cfg,tmp_path/'experiment')
    assert {r['engine']:r['status'] for r in state['runs'].values()}=={
        'tilesig':'success','pycomplexheatmap':'success','r_complexheatmap':'success'}


def test_retry_and_retention_switches_do_not_change_scientific_identity():
    m=importlib.import_module('benchmarks.synthetic.run')
    c=data_module().load_profile('smoke')
    assert m.config_identity(c)==m.config_identity({**c,'retry_failed':True,'retain_inputs':True})
    assert m.config_identity(c)!=m.config_identity({**c,'threads':4})


def test_launched_missing_dependency_counts_as_attempted():
    m=importlib.import_module('benchmarks.synthetic.report')
    rows=[dict(case_id='a',engine='tilesig',status='missing_dependency',dataset_seed=1,repeat_id=1,attempted=True)]
    assert m.summarize(rows)[0]['attempted_n']==1


def test_table_uses_primary_metric_and_identifies_each_task():
    m=importlib.import_module('benchmarks.synthetic.report')
    row=dict(shape=[10,10],family='normal',engine='tilesig',mode='read_to_png',task='common_mean_overview',requested_dtype='float64',
             feature_level='L1',annotation_count=0,body_px=[128,128],success_n=1,planned_n=1,render_png_s_median=2,
             read_to_png_s_median=7,clustering_s_median=None,sampled_tree_rss_lifetime_mib_median=50,png_bytes_median=1024)
    table=m.html_table([row])
    assert '7.000' in table and '2.000' not in table
    for value in ['read_to_png','common_mean_overview','float64','L1','128']:assert value in table


def test_label_profile_measures_actual_100_by_100_canvas(tmp_path):
    m=importlib.import_module('benchmarks.synthetic.run')
    cfg={**data_module().load_profile('smoke'),'shapes':[[100,100]],'body_px':[512,512],'feature_levels':['L2']}
    result=m.execute(cfg,tmp_path/'labeled')
    assert all(r['status']=='success' for r in result['runs'].values())


def test_clustering_phase_has_sampled_memory(tmp_path):
    m=importlib.import_module('benchmarks.synthetic.run')
    code="import pathlib,time; pathlib.Path('"+str(tmp_path/'phase.json')+"').write_text('{\"phase\":\"clustering\"}'); time.sleep(.15)"
    result=m.supervise([sys.executable,'-c',code],tmp_path/'process.log',{**data_module().load_profile('smoke'),'mode':'clustering_only'})
    assert result['sampled_tree_rss_measured_mib'] is not None


@pytest.mark.parametrize('mode,level,task',[('read_to_png','L1','common_mean_overview'),('render_png','L0','full_input'),('render_png','L3','full_input'),('clustering_only','L1','full_input')])
def test_supplemental_small_tasks_pass_all_real_adapters(tmp_path,mode,level,task):
    m=importlib.import_module('benchmarks.synthetic.run')
    cfg={**data_module().load_profile('smoke'),'shapes':[[129,257] if task=='common_mean_overview' else [10,10]],'body_px':[128,128],
         'feature_levels':[level],'modes':[mode],'task':task}
    state=m.execute(cfg,tmp_path/'experiment')
    assert {r['engine']:r['status'] for r in state['runs'].values()}=={
        'tilesig':'success','pycomplexheatmap':'success','r_complexheatmap':'success'}

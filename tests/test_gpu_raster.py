"""Static raster acceleration must preserve numeric and pixel semantics."""
import numpy as np
import pandas as pd
import pytest
from PIL import Image
from tilesig import Heatmap, HeatmapConfig


def test_render_backend_is_independent_and_validated():
    cfg=HeatmapConfig(render_backend='cuda')
    p=Heatmap(np.arange(12).reshape(3,4),config=cfg,use_gpu=False)
    assert p.render_backend=='cuda' and p.use_gpu is False
    with pytest.raises(ValueError,match='render_backend'):
        Heatmap(np.ones((2,2)),render_backend='magic')


def test_ordered_view_matches_numpy_and_owns_no_sorted_copy():
    from tilesig.gpu_raster import OrderedMatrix
    a=np.arange(35,dtype=np.float32).reshape(5,7)
    rows=np.array([4,0,3,1,2]);cols=np.array([6,0,2,3,1,5,4])
    v=OrderedMatrix(a,rows,cols);expected=a[np.ix_(rows,cols)]
    assert v.base is a
    for key in [(slice(None),slice(None)),(2,slice(None)),(slice(None),3),np.ix_([4,1],[6,0,2]),([0,2],[1,3]),(slice(1,4),[4,0]),([2,0],slice(1,5))]:
        np.testing.assert_array_equal(v[key],expected[key])
    np.testing.assert_array_equal(np.asarray(v),expected)


def test_numeric_preparation_preserves_cleaning():
    from tilesig.gpu_raster import numeric_frame
    frame=pd.DataFrame([[np.nan,1,np.nan],[np.nan,np.nan,np.nan],[np.nan,0,np.inf]],columns=['a','b','c'])
    expected=frame.apply(pd.to_numeric,errors='coerce').dropna(how='all',axis=0).dropna(how='all',axis=1).fillna(0)
    pd.testing.assert_frame_equal(numeric_frame(frame),expected)
    mixed=pd.DataFrame({'a':['1','bad'],'b':[2,3]})
    expected=mixed.apply(pd.to_numeric,errors='coerce').dropna(how='all',axis=0).dropna(how='all',axis=1).fillna(0)
    pd.testing.assert_frame_equal(numeric_frame(mixed),expected)


def test_cuda_unavailable_falls_back_with_identical_pixels(tmp_path,monkeypatch):
    from tilesig import gpu_raster
    def unavailable():raise RuntimeError('no device in test')
    monkeypatch.setattr(gpu_raster,'_cupy',unavailable)
    a=np.array([[0,1,2,3],[-1,np.nan,4,5],[2,3,1,0]],dtype=np.float32)
    kwargs=dict(z_score=False,row_cluster=False,col_cluster=False,show_rownames=True,show_colnames=True,vmin=-1,vmax=5,width_mm=45,height_mm=35,rasterized=True)
    cpu=Heatmap(a,**kwargs);cpu.save(tmp_path/'cpu.png')
    gpu=Heatmap(a,render_backend='cuda',**kwargs)
    with pytest.warns(RuntimeWarning,match='CUDA raster'):
        gpu.save(tmp_path/'cuda.png')
    assert gpu.render_report['gpu_tiles']==0
    assert gpu.render_report['fallback_reason']
    np.testing.assert_array_equal(np.asarray(Image.open(tmp_path/'cpu.png')),np.asarray(Image.open(tmp_path/'cuda.png')))
    np.testing.assert_array_equal(np.asarray(cpu._matrix_raw_sorted),np.asarray(gpu._matrix_raw_sorted))


def test_cuda_quantization_and_gather_on_real_device():
    from tilesig.gpu_raster import CudaRaster, OrderedMatrix, cpu_indices
    try:
        import cupy as cp
        cp.zeros(1);cp.cuda.Stream.null.synchronize()
    except Exception:pytest.skip('actual CUDA device unavailable')
    rng=np.random.default_rng(42)
    a=rng.uniform(-4,4,(41,67)).astype(np.float32)
    a[0,:5]=[np.nan,np.inf,-np.inf,0,-2.5]
    a[1,:]=np.linspace(-2.5,2.5,67,dtype=np.float32)
    view=OrderedMatrix(a,np.arange(40,-1,-1),np.arange(66,-1,-1))
    rr=np.array([40,39,1,1,20,0]);cc=np.array([66,65,64,63,62,0,0,30])
    report={'gpu_tiles':0,'fallback_reason':None}
    session=CudaRaster(report)
    actual=session.indices(view,rr,cc,-2.5,2.5)
    expected=cpu_indices(view[np.ix_(rr,cc)],-2.5,2.5)
    np.testing.assert_array_equal(actual,expected)
    assert report['gpu_tiles']==1 and report['fallback_reason'] is None


def test_real_cuda_matches_every_color_boundary():
    from tilesig.gpu_raster import CudaRaster,cpu_indices
    try:
        import cupy as cp
        cp.zeros(1);cp.cuda.Stream.null.synchronize()
    except Exception:pytest.skip('actual CUDA device unavailable')
    for lo,hi in [(-2.5,2.5),(-.0137,8.917),(-10000,30000),(0,1)]:
        boundaries=np.linspace(lo,hi,255,dtype=np.float32)
        values=np.stack([boundaries,np.nextafter(boundaries,np.float32(-np.inf)),np.nextafter(boundaries,np.float32(np.inf))])
        state={'gpu_tiles':0,'fallback_reason':None}
        actual=CudaRaster(state).indices(values,np.arange(3),np.arange(255),lo,hi)
        np.testing.assert_array_equal(actual,cpu_indices(values,lo,hi))
        assert state['gpu_tiles']==1


@pytest.mark.parametrize('zscore,sparse',[(False,False),(True,False),(True,True)])
def test_real_cuda_native_exports_preserve_pixels_and_raw_values(tmp_path,zscore,sparse):
    try:
        import cupy as cp
        cp.zeros(1);cp.cuda.Stream.null.synchronize()
    except Exception:pytest.skip('actual CUDA device unavailable')
    from tilesig import HeatmapAnnotation,rowAnnotation,colorRamp2
    rng=np.random.default_rng(3);a=rng.normal(size=(31,43)).astype(np.float32);a[0,0]=np.nan
    frame=pd.DataFrame(a,index=[f'g{i}' for i in range(31)],columns=[f'c{i}' for i in range(43)])
    cols=pd.Series(['A','B','C','D']*10+['A','B','C'],index=frame.columns)
    rows=pd.Series(['L0','L1','L2']*10+['L0'],index=frame.index)
    kwargs=dict(row_cluster=False,col_cluster=False,row_split=rows,column_split=cols,z_score=zscore,use_sparse=sparse,width_mm=70,height_mm=50,rasterized=True,
      col=colorRamp2([-2.5,0,2.5],['blue','white','red']),top_annotation=HeatmapAnnotation(df=cols.to_frame('class')),left_annotation=rowAnnotation(df=rows.to_frame('group')))
    before=frame.copy(deep=True)
    cpu=Heatmap(frame,**kwargs);gpu=Heatmap(frame,render_backend='cuda',**kwargs)
    cpu.save(tmp_path/'cpu.png');gpu.save(tmp_path/'gpu.png')
    assert gpu.render_report['gpu_tiles']>0 and gpu.render_report['fallback_reason'] is None
    np.testing.assert_array_equal(np.asarray(Image.open(tmp_path/'cpu.png')),np.asarray(Image.open(tmp_path/'gpu.png')))
    np.testing.assert_array_equal(np.asarray(cpu._matrix_sorted),np.asarray(gpu._matrix_sorted))
    np.testing.assert_array_equal(np.asarray(cpu._matrix_raw_sorted),np.asarray(gpu._matrix_raw_sorted))
    transfer=gpu.render_report['uploaded_bytes']
    gpu.save(tmp_path/'gpu-again.png')
    assert gpu.render_report['uploaded_bytes']==transfer
    gpu.save(tmp_path/'gpu.pdf');gpu.save(tmp_path/'gpu.svg')
    np.testing.assert_array_equal(np.asarray(Image.open(tmp_path/'cpu.png')),np.asarray(Image.open(tmp_path/'gpu-again.png')))
    pd.testing.assert_frame_equal(frame,before)


def test_legacy_cuda_request_reports_cpu_fallback(tmp_path):
    p=Heatmap(np.arange(12).reshape(3,4),render_backend='cuda',style='legacy',z_score=False,row_cluster=False,col_cluster=False)
    p.save(tmp_path/'legacy.svg')
    assert p.render_report['gpu_tiles']==0
    assert 'legacy' in p.render_report['fallback_reason']


def test_cpu_tiled_retains_preparation_gain_without_cuda(tmp_path,monkeypatch):
    from tilesig import gpu_raster
    def forbidden():raise AssertionError('cpu_tiled must not try CUDA')
    monkeypatch.setattr(gpu_raster,'_cupy',forbidden)
    data=np.arange(120,dtype=np.float32).reshape(10,12)
    kw=dict(row_cluster=False,col_cluster=False,z_score=False,width_mm=40,height_mm=30,rasterized=True)
    base=Heatmap(data,**kw);fast=Heatmap(data,render_backend='cpu_tiled',**kw)
    base.save(tmp_path/'base.png');fast.save(tmp_path/'fast.png')
    np.testing.assert_array_equal(np.asarray(Image.open(tmp_path/'base.png')),np.asarray(Image.open(tmp_path/'fast.png')))
    assert fast.render_report['deferred_ordering'] and fast.render_report['gpu_tiles']==0
    assert fast.render_report['cpu_tiles']>0


@pytest.mark.parametrize('backend', ['cpu_tiled', 'cuda'])
@pytest.mark.parametrize('split', [False, True])
def test_opt_in_preparation_keeps_only_raw_and_display_workspaces(backend, split):
    """Unused column transpose must not add a third matrix-sized allocation."""
    import tracemalloc
    data = np.ones((512, 2048), dtype=np.float32, order='F')
    options = {}
    if split:
        options = dict(row_split=pd.Series(np.arange(512) % 4),
                       column_split=pd.Series(np.arange(2048) % 4))
    plot = Heatmap(data, render_backend=backend, use_sparse=False, z_score=False,
                   row_cluster=False, col_cluster=False, vmin=0, vmax=2, **options)
    tracemalloc.start()
    try:
        plot._compute_clustering()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    # Two owned float32 arrays plus O(rows+columns) names/maps and small scratch.
    # Covers real NumPy allocations, not timing or calls to a mocked allocator.
    assert peak < 2.5 * data.nbytes
    np.testing.assert_array_equal(np.asarray(plot._matrix_raw_sorted), 1)
    np.testing.assert_array_equal(np.asarray(plot._matrix_sorted), 1)
    np.testing.assert_array_equal(data, 1)


@pytest.mark.parametrize('storage', ['float32_F', 'float64_C', 'int64_strided'])
@pytest.mark.parametrize('zscore,cluster', [(False, False), (True, True)])
def test_opt_in_preparation_preserves_owned_values_order_and_exports(tmp_path, storage, zscore, cluster):
    """Single-copy conversion must keep raw values independent of clipped data."""
    rng = np.random.default_rng(516)
    if storage == 'int64_strided':
        data = rng.integers(-8, 9, (24, 34), dtype=np.int64)[::2, ::2]
    else:
        data = rng.normal(size=(12, 17)).astype(np.float32 if storage == 'float32_F' else np.float64)
        data[0, :3] = [np.nan, np.inf, -np.inf]
        if storage == 'float32_F':
            data = np.asfortranarray(data)
    before = data.copy()
    kw = dict(z_score=zscore, row_cluster=cluster, col_cluster=cluster,
              row_split=1, col_split=1, use_sparse=False, use_gpu=False,
              vmin=-1, vmax=1, reverse_columns=True, show_rownames=False,
              show_colnames=False, width_mm=45, height_mm=35)
    cpu = Heatmap(data, **kw)
    tiled = Heatmap(data, render_backend='cpu_tiled', **kw)
    cpu.save(tmp_path / 'cpu.png')
    tiled.save(tmp_path / 'tiled.png')
    for name in ['_matrix_sorted', '_matrix_raw_sorted', '_row_order', '_col_order']:
        np.testing.assert_array_equal(np.asarray(getattr(tiled, name)), np.asarray(getattr(cpu, name)))
    assert (tiled.vmin, tiled.vmax) == (cpu.vmin, cpu.vmax)
    np.testing.assert_array_equal(np.asarray(Image.open(tmp_path / 'cpu.png')),
                                  np.asarray(Image.open(tmp_path / 'tiled.png')))
    tiled.save(tmp_path / 'tiled.pdf')
    tiled.save(tmp_path / 'tiled.svg')
    tiled.save(tmp_path / 'again.png')
    np.testing.assert_array_equal(np.asarray(Image.open(tmp_path / 'tiled.png')),
                                  np.asarray(Image.open(tmp_path / 'again.png')))
    np.testing.assert_array_equal(data, before)


def test_opt_in_column_callback_keeps_snapshot_before_row_callback(monkeypatch):
    """A valid row-first executor schedule must keep the old column snapshot."""
    from concurrent.futures import Future

    class RowFirstExecutor:
        def __init__(self, **kwargs):
            pass
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def submit(self, fn):
            future = Future()
            try:
                future.set_result(fn())
            except Exception as exc:
                future.set_exception(exc)
            return future

    # Model the valid parallel schedule where the first task finishes before
    # the second starts. Only scheduling is replaced; callbacks/data are real.
    monkeypatch.setattr('concurrent.futures.ThreadPoolExecutor', RowFirstExecutor)
    data = np.arange(12, dtype=np.float32).reshape(3, 4)
    row_tree = np.array([[0, 1, 1, 2], [2, 3, 2, 3]], dtype=float)
    col_tree = np.array([[0, 1, 1, 2], [2, 3, 1, 2], [4, 5, 2, 4]], dtype=float)
    received = []

    def rows(values):
        values[:] = -1
        return row_tree

    def columns(values):
        received.append(values.copy())
        return col_tree

    for backend in ['cpu', 'cpu_tiled', 'cuda']:
        plot = Heatmap(data, render_backend=backend, cluster_rows=rows,
                       cluster_columns=columns, use_sparse=False, use_gpu=False,
                       z_score=False, vmin=0, vmax=12)
        plot._compute_clustering()
        np.testing.assert_array_equal(received[-1], data.T)


def test_real_cuda_failure_after_first_tile_preserves_export(tmp_path,monkeypatch):
    try:
        import cupy as cp
        cp.zeros(1);cp.cuda.Stream.null.synchronize()
    except Exception:pytest.skip('actual CUDA device unavailable')
    original=cp.asarray;calls=0
    def fail_after_first(*args,**kwargs):
        nonlocal calls
        calls+=1
        if calls==4:raise MemoryError('simulated allocation failure after first tile')
        return original(*args,**kwargs)
    data=pd.DataFrame(np.arange(48,dtype=np.float32).reshape(6,8))
    kw=dict(z_score=False,row_cluster=False,col_cluster=False,row_split=pd.Series([0]*3+[1]*3,index=data.index),width_mm=45,height_mm=35,rasterized=True)
    cpu=Heatmap(data,**kw);cpu.save(tmp_path/'cpu.png')
    monkeypatch.setattr(cp,'asarray',fail_after_first)
    gpu=Heatmap(data,render_backend='cuda',**kw)
    with pytest.warns(RuntimeWarning,match='allocation failure'):
        gpu.save(tmp_path/'gpu.png')
    assert gpu.render_report['gpu_tiles']==1 and gpu.render_report['cpu_tiles']>=1
    np.testing.assert_array_equal(np.asarray(Image.open(tmp_path/'cpu.png')),np.asarray(Image.open(tmp_path/'gpu.png')))

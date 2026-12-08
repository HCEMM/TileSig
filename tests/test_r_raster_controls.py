"""Raster quality and numeric reduction affect embedded content, not source values."""
import base64
import io
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
from PIL import Image
import pytest
import tilesig as ts


def render(values,**kwargs):
    kwargs.setdefault('use_raster', True)
    h=ts.Heatmap(pd.DataFrame(values),z_score=False,row_cluster=False,col_cluster=False,
                 use_gpu=False,dpi=96,width=2,height=2,show_row_names=False,
                 show_column_names=False,show_heatmap_legend=False,**kwargs)
    svg=h._render_svg()[0]
    images=[]
    for node in ET.fromstring(svg).iter():
        if node.tag.endswith('image'):
            payload=node.get('href') or node.get('{http://www.w3.org/1999/xlink}href')
            images.append(np.array(Image.open(io.BytesIO(base64.b64decode(payload.split(',')[1])))))
    return h,images,svg


@pytest.mark.parametrize('shape, expected', [((2000, 20), False), ((2001, 10), False),
                                           ((2001, 11), True), ((11, 2001), True)])
def test_native_auto_raster_threshold(shape, expected):
    h = ts.Heatmap(np.zeros(shape, dtype=np.float32))
    assert h.rasterized is expected


def test_auto_raster_override_and_subsetting():
    values = np.zeros((2001, 11), dtype=np.float32)
    h = ts.Heatmap(values)
    assert h.rasterized is True
    assert h[:20, :].rasterized is False
    assert ts.Heatmap(values, use_raster=False).rasterized is False
    assert ts.Heatmap(values, config=ts.HeatmapConfig(rasterized=False)).rasterized is False
    assert ts.Heatmap([[0.]], rasterized=True).rasterized is True
    assert ts.Heatmap([[0.]], raster_resize_mat=True).rasterized is True


def test_automatic_area_mean_at_exact_cell_threshold_and_explicit_overrides():
    from tilesig.r_raster import resolved_reducer

    values = np.arange(1_000_000, dtype=np.float32).reshape(2500, 400) % 9
    options = dict(z_score=False, row_cluster=False, col_cluster=False, dpi=72, width=2, height=2,
                   show_row_names=False, show_column_names=False, show_heatmap_legend=False)
    automatic = ts.Heatmap(values, **options)
    area = ts.Heatmap(values, raster_resize_mat="area", **options)
    block_mean = ts.Heatmap(values, raster_resize_mat=True, **options)
    centre = ts.Heatmap(values, raster_resize_mat=False, **options)
    assert resolved_reducer(ts.Heatmap(values[:-1], **options)) is False
    assert resolved_reducer(ts.Heatmap(values, use_raster=False, **options)) is False
    automatic_svg = automatic._render_svg()[0]
    assert automatic_svg == area._render_svg()[0]
    assert automatic_svg != block_mean._render_svg()[0]
    assert automatic_svg != centre._render_svg()[0]
    np.testing.assert_array_equal(automatic._matrix_sorted, centre._matrix_sorted)
    assert resolved_reducer(ts.Heatmap(values, mask=np.zeros(values.shape, dtype=bool), **options)) is False


def test_batched_block_mean_matches_reference_with_missing_and_irregular_bins():
    from tilesig.r_raster import reduce_region

    rng = np.random.default_rng(19)
    values = rng.normal(size=(23, 41)).astype(np.float32)
    values[rng.random(values.shape) < .15] = np.nan
    values[3:7, 4:9] = np.nan
    options = dict(workspace_bytes=1024, out_rows=np.arange(2, 5), out_columns=np.arange(2, 6))
    actual = reduce_region(values, 3, 21, 4, 39, 7, 11, True, **options)
    expected = np.empty((3, 4))
    for i, r in enumerate(options['out_rows']):
        for j, c in enumerate(options['out_columns']):
            a, b = np.ceil(np.array([r, r + 1]) * 18 / 7).astype(int) + 3
            x, y = np.ceil(np.array([c, c + 1]) * 35 / 11).astype(int) + 4
            block = values[a:b, x:y]
            observed = block[~np.isnan(block)]
            expected[i, j] = observed.mean(dtype=np.float64) if observed.size else np.nan
    np.testing.assert_array_equal(actual, expected)


def test_raster_quality_changes_payload_resolution_without_canvas_or_data_changes():
    values=np.arange(400.).reshape(20,20)
    a,plain,svg=render(values)
    b,quality,_=render(values,raster_quality=2)
    assert len(plain)==len(quality)==1
    assert quality[0].shape[0]==2*plain[0].shape[0]
    assert quality[0].shape[1]==2*plain[0].shape[1]
    assert a.canvas_width==b.canvas_width and a.canvas_height==b.canvas_height
    np.testing.assert_array_equal(a._matrix_sorted,b._matrix_sorted)
    assert a.vmin==b.vmin and a.vmax==b.vmax


def test_custom_raster_reducer_changes_visible_colors_not_original_matrix():
    values=np.arange(1600.).reshape(40,40)
    calls=[]
    def maximum(block):
        calls.append(block.copy())
        return np.max(block)
    mean,im,_=render(values,raster_resize_mat=True)
    custom,ic,_=render(values,raster_resize_mat=maximum)
    assert calls and max(x.size for x in calls)>1
    assert not np.array_equal(im[0],ic[0])
    np.testing.assert_array_equal(mean._matrix_sorted,custom._matrix_sorted)


def test_reducer_has_disjoint_ceil_bins_nan_mean_and_private_callable_input():
    from tilesig.r_raster import reduce_region
    values=np.array([[1.,np.nan,5.,7.],[3.,9.,11.,13.],[15.,17.,19.,21.]])
    reduced=reduce_region(values,0,3,0,4,2,2,True,workspace_bytes=1024)
    np.testing.assert_allclose(reduced,[[13/3,9.],[16.,20.]])
    def change(block):
        block[:]=-10
        return 2.
    original=values.copy()
    np.testing.assert_array_equal(reduce_region(values,0,3,0,4,2,2,change,workspace_bytes=1024),np.full((2,2),2.))
    np.testing.assert_array_equal(values,original)


def test_raster_controls_validate_type_vector_conflicts_and_work_budget():
    for quality in [0,-1,np.nan,np.inf,True,'2']:
        with pytest.raises((TypeError,ValueError),match='raster_quality'):
            render(np.ones((2,2)),raster_quality=quality)
    with pytest.raises((TypeError,ValueError),match='raster_resize_mat'):
        render(np.ones((2,2)),raster_resize_mat='mean')
    with pytest.raises(ValueError,match='raster'):
        render(np.ones((2,2)),raster_quality=2,use_raster=False)
    with pytest.raises((MemoryError,ValueError),match='raster|budget'):
        render(np.ones((2,2)),raster_quality=10000)
    with pytest.raises(ValueError,match='scalar'):
        render(np.arange(1600.).reshape(40,40),raster_resize_mat=lambda block:block)


def test_numeric_raster_reducer_is_rejected_for_categorical_data():
    with pytest.raises(ValueError,match='categorical'):
        ts.Heatmap([['A','B'],['B','A']],raster_resize_mat=True)


def test_reducer_never_crosses_explicit_slice_boundaries():
    values=np.block([[np.full((20,20),1.),np.full((20,20),10.)],
                     [np.full((20,20),100.),np.full((20,20),1000.)]])
    blocks=[]
    def summarize(block):
        assert len(np.unique(block))==1
        blocks.append(float(block[0,0]))
        return np.mean(block)
    h,images,svg=render(values,raster_resize_mat=summarize,
                        row_split=['A']*20+['B']*20,
                        column_split=['X']*20+['Y']*20)
    assert set(blocks)=={1.,10.,100.,1000.}
    assert len(images)==4


def test_custom_reducer_rejects_oversize_bin_before_calling_or_mutating():
    from tilesig.r_raster import reduce_region
    def forbidden(block):raise AssertionError('oversize callback was called')
    with pytest.raises(MemoryError,match='bin.*budget'):
        reduce_region(np.ones((100,100)),0,100,0,100,1,1,forbidden,workspace_bytes=1024)


def test_area_raster_uses_fractional_overlaps_across_tiles_and_preserves_input():
    from tilesig.r_raster import sampled_tile

    values = np.arange(35, dtype=np.float32).reshape(5, 7)
    h, _, _ = render(values, raster_resize_mat="area", vmin=0, vmax=10)
    bounds = (1, 5, 1, 7)
    display = (3, 4)
    expected = np.empty(display)
    for row, column in np.ndindex(display):
        weights = []
        for pixel, length, count in [(row, 4, 3), (column, 6, 4)]:
            cells = np.arange(length)
            weights.append(np.maximum(
                0, np.minimum(cells + 1, (pixel + 1) * length / count)
                - np.maximum(cells, pixel * length / count)
            ))
        rr, cc = weights
        expected[row, column] = (rr @ values[1:, 1:] @ cc) / (rr.sum() * cc.sum())
    left = sampled_tile(h, bounds, display, 0, 3, 0, 1)
    right = sampled_tile(h, bounds, display, 0, 3, 1, 3)
    np.testing.assert_allclose(np.concatenate([left, right], axis=1), expected, rtol=1e-7)
    np.testing.assert_array_equal(h._matrix_raw_sorted, values)


def test_area_raster_accepts_bounded_source_and_only_shrinks_dense_axis(tmp_path):
    from tilesig.r_raster import sampled_tile

    values = np.arange(30, dtype=np.float32).reshape(6, 5)
    source = ts.as_matrix_source(values, block_bytes=128)
    h = ts.SourceHeatmap(source, raster_resize_mat="area", row_cluster=False,
                         col_cluster=False, z_score=False, vmin=0, vmax=10,
                         width_mm=1, height_mm=2, dpi=96)
    h.save(tmp_path / "area.png")
    bounds, display = (0, 6, 0, 5), (3, 6)
    result = sampled_tile(h, bounds, display, 0, 3, 0, 6)
    expected = ((values[::2] + values[1::2]) / 2)[:, [0, 1, 2, 2, 3, 4]]
    np.testing.assert_allclose(result, expected)
    assert source.max_read_cells <= 4


def test_automatic_area_mean_uses_bounded_source_reads():
    from tilesig.r_raster import sampled_tile

    values = np.broadcast_to(np.arange(400, dtype=np.float32), (2500, 400))
    source = ts.as_matrix_source(values, block_bytes=8192)
    h = ts.SourceHeatmap(source, row_cluster=False, col_cluster=False, z_score=False,
                         vmin=0, vmax=399)
    h._compute_clustering()
    result = sampled_tile(h, (0, 2, 0, 5), (2, 3), 0, 2, 0, 3)
    np.testing.assert_allclose(result, [[0.4, 2., 3.6], [0.4, 2., 3.6]])
    assert source.max_read_cells <= source.max_block_cells

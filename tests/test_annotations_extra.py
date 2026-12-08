"""Behavioral SVG and raster contracts for the extra annotation tracks."""
import io
import re
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from tilesig import annotations_extra as a


RENDERER = SimpleNamespace(_auto_font=lambda _: 10, _auto_annot_height=lambda _: 40,
                           _matrix_sorted=np.array([[1., 2., 3.], [4., 5., 6.], [7., 8., 9.]]))


def rendered(track, direction='up', bounds=((0, 2), (2, 3)), sink=None):
    target = sink or io.StringIO()
    track.draw(target, 80, 80, 20, bounds, 7, direction, RENDERER)
    if sink is None:
        text = target.getvalue()
        assert not re.search(r'="(?:nan|[+-]?inf)"', text, re.I)
        return ET.fromstring('<svg xmlns="http://www.w3.org/2000/svg">' + text + '</svg>')


def elements(root, tag):
    return list(root.iter('{http://www.w3.org/2000/svg}' + tag))


@pytest.mark.parametrize('direction', ['up', 'down', 'left', 'right'])
def test_points_use_real_side_geometry_split_gaps_and_missing_values(direction):
    root = rendered(a.anno_points([0, np.nan, 10], ylim=(0, 10), height=40, extend=0,
                                  radius=2, axis=False), direction)
    circles = elements(root, 'circle')
    assert len(circles) == 2
    along = 'cy' if direction in ('left', 'right') else 'cx'
    assert [float(c.attrib[along]) for c in circles] == [90, 137]
    cross = 'cx' if along == 'cy' else 'cy'
    assert abs(float(circles[1].attrib[cross]) - float(circles[0].attrib[cross])) == 32


def test_lines_do_not_connect_across_splits_or_missing_values():
    root = rendered(a.anno_lines([0, 2, 4], axis=False))
    assert len(elements(root, 'polyline')) == 1
    points = elements(root, 'polyline')[0].attrib['points'].split()
    assert len(points) == 2
    root = rendered(a.anno_lines([0, np.nan, 4], axis=False), bounds=((0, 3),))
    assert not elements(root, 'polyline')


def test_labeled_values_reindex_without_losing_labels():
    track = a.anno_points(pd.Series([10, 0, 5], index=['C', 'A', 'B']), ylim=(0, 10), axis=False, extend=0)
    track.df = track.df.reindex(['A', 'B', 'C'])
    root = rendered(track)
    assert [float(c.attrib['cy']) for c in elements(root, 'circle')] == [76, 60, 44]


@pytest.mark.parametrize('factory', [a.anno_histogram, a.anno_density, a.anno_joyplot])
@pytest.mark.parametrize('direction', ['up', 'down', 'left', 'right'])
def test_distribution_panels_render_finite_empty_and_constant_samples(factory, direction):
    track = factory([[1, 2, 3], [], [2, 2, np.inf, np.nan]], height=40, axis=False)
    root = rendered(track, direction)
    assert elements(root,'rect') or elements(root,'polyline') or elements(root,'polygon')
    assert len(track.df.columns) == 1  # one reserved band, not one per replicate


def test_histogram_bins_share_limits_across_items():
    root = rendered(a.anno_histogram([[0, 0], [10, 10], []], bins=2, axis=False))
    bars = elements(root, 'rect')
    assert len(bars) == 2
    assert float(bars[0].attrib['y']) > float(bars[1].attrib['y'])


def test_text_marks_blocks_and_textboxes_escape_xml_and_unicode():
    for track in [a.anno_text(['ő & <ű>', 'B', 'C']),
                  a.anno_mark([0, 2], ['ő & <ű>', 'end'], n=3),
                  a.anno_block(['a', 'a', 'b'], labels={'a': 'ő & <ű>'}),
                  a.anno_textbox(['ő & <ű>\nsecond', 'B', 'C'])]:
        root = rendered(track)
        assert any('ő & <ű>' in (t.text or '') for t in elements(root, 'text'))
    root = rendered(a.anno_block(['a', 'a', 'a']))
    assert len(elements(root, 'rect')) == 2  # same group never bridges a split gap
    assert len(elements(rendered(a.anno_mark([0, 2], ['A', 'C'], n=3)), 'line')) >= 2


def test_numeric_summary_and_horizon_have_actual_content():
    root = rendered(a.anno_numeric([0, 5, 10], side='right', rg=(0, 10)))
    assert len(elements(root, 'text')) == 3
    assert elements(root, 'rect')
    root = rendered(a.anno_summary(axis=False), bounds=((0, 3),))
    assert len(elements(root, 'rect')) == 3
    root = rendered(a.anno_horizon([[0, 1, -2], [3, 2, 1], []]))
    assert len(elements(root, 'rect')) >= 3


def test_image_embeds_pixels_without_external_references(tmp_path):
    path = tmp_path / 'tile.png'
    Image.new('RGB', (2, 3), 'red').save(path)
    root = rendered(a.anno_image([path, None, Image.new('RGB', (2, 3), 'blue')]))
    imgs = elements(root, 'image')
    assert len(imgs) == 2
    assert all(i.attrib['href'].startswith('data:image/png;base64,') for i in imgs)


def test_empty_and_custom_panel_context_obey_real_bounds():
    assert not list(rendered(a.anno_empty()))
    seen = []
    def panel(ctx):
        seen.append(ctx)
        ctx.rect(fill='#ff0000')
        ctx.text('ő & <ű>')
    root = rendered(a.anno_customize([1, 2, 3], panel_fun=panel))
    assert [c.indices for c in seen] == [(0,), (1,), (2,)]
    assert [c.x for c in seen] == [80, 100, 127]
    assert len(elements(root, 'rect')) == 3


@pytest.mark.parametrize('factory', [a.anno_link, a.anno_zoom])
def test_zoom_links_selected_group_to_callback_panel(factory):
    seen = []
    def panel(ctx):
        seen.append(ctx)
        ctx.rect(fill='#00aa00')
    track = factory({'first': [0, 1], 'last': [2]}, n=3, panel_fun=panel)
    root = rendered(track)
    assert [c.indices for c in seen] == [(0, 1), (2,)]
    assert len(elements(root, 'line')) >= 3
    assert len(elements(root, 'rect')) == 2


def test_unsupported_arguments_and_invalid_inputs_are_explicit():
    with pytest.raises(TypeError, match='gp'):
        a.anno_points([1, 2], gp={'unsupported': 'red'})
    with pytest.raises(ValueError, match='ylim'):
        a.anno_points([1, 2], ylim=(1, 1))
    with pytest.raises(ValueError, match='side'):
        a.anno_text(['A'], side='unknown')
    with pytest.raises(ValueError, match='duplicate'):
        a.anno_text(pd.Series(['A', 'B'], index=['x', 'x']))
    with pytest.raises(ValueError, match='outside'):
        a.anno_mark([4], ['A'], n=3)


@pytest.mark.parametrize('direction', ['up', 'down', 'left', 'right'])
def test_all_extra_families_render_to_native_raster_sink(tmp_path, direction):
    from tilesig.png_renderer import PngComposeSink
    tracks = [a.anno_points([0, 1, 2]), a.anno_lines([0, 1, 2]),
              a.anno_histogram([[0, 1], [1, 2], [2, 3]]),
              a.anno_density([[0, 1], [1, 2], [2, 3]]),
              a.anno_joyplot([[0, 1], [1, 2], [2, 3]]),
              a.anno_text(['ő', 'ű', '&']), a.anno_textbox(['ő\nű', 'B', 'C']), a.anno_block(['A', 'A', 'B']),
              a.anno_numeric([0, 1, 2]), a.anno_mark([1], ['mark'], n=3),
              a.anno_summary(), a.anno_horizon([[0, 1], [1, -2], [2, 3]]),
              a.anno_image([Image.new('RGB', (2, 2), 'red')] * 3),
              a.anno_customize([1, 2, 3], panel_fun=lambda c: c.rect(fill='red')),
              a.anno_zoom({'A': [0, 1, 2]}, n=3, panel_fun=lambda c: c.rect(fill='red'))]
    for i, track in enumerate(tracks):
        sink = PngComposeSink(200, 200)
        rendered(track, direction=direction, sink=sink)
        path = tmp_path / f'{i}.png'
        sink.finalize(str(path), 200, 200)
        pixels = np.asarray(Image.open(path).convert('RGB'))
        assert np.any(pixels < 220), type(track).__name__


def test_numeric_track_keeps_numeric_dtype_for_existing_compression():
    track = a.anno_points([1., 2., 3.])
    assert pd.api.types.is_numeric_dtype(track.df.iloc[:, 0])


def test_horizon_missing_samples_keep_their_original_positions():
    root = rendered(a.anno_horizon([[1., np.nan, -1.], [], []], bands=1))
    bars = elements(root, 'rect')
    assert len(bars) == 2
    assert float(bars[1].attrib['x']) - float(bars[0].attrib['x']) == pytest.approx(40/3)


@pytest.mark.parametrize('side,direction', [('top','up'),('bottom','down'),('left','left'),('right','right')])
def test_labeled_annotations_work_in_actual_heatmap_saves(tmp_path, side, direction):
    from tilesig import ClusterMapPlotter
    matrix = pd.DataFrame(np.arange(9).reshape(3, 3), index=['rA','rB','rC'], columns=['A','B','C'])
    index = matrix.index if side in ('left', 'right') else matrix.columns
    track = a.anno_points(pd.Series([0., 1., 2.], index=index), side=side, height=40)
    plot = ClusterMapPlotter(matrix, annotations=[track], row_cluster=False, col_cluster=False,
                             row_dendro=False, col_dendro=False, z_score=False, output_width=200,
                             show_rownames=False, show_colnames=False, show_legend=False)
    path = tmp_path / f'{side}.svg'
    plot.save(str(path))
    root = ET.parse(path).getroot()
    assert len(elements(root, 'circle')) == 3
    before = track.df.copy(deep=True)
    plot.save(str(tmp_path / f'{side}-again.svg'))
    pd.testing.assert_frame_equal(track.df, before)


def test_annotation_band_label_is_rendered_and_escaped():
    root = rendered(a.anno_points([0, 1, 2], label='ő & <ű>'))
    assert any(t.text == 'ő & <ű>' for t in elements(root, 'text'))


def test_custom_callback_names_and_values_follow_reindexed_identifiers():
    seen = []
    track = a.anno_customize(pd.Series([3, 1, 2], index=['C', 'A', 'B']), panel_fun=seen.append)
    track.df = track.df.reindex(['A', 'B', 'C'])
    rendered(track)
    assert [ctx.names for ctx in seen] == [('A',), ('B',), ('C',)]
    assert [ctx.values for ctx in seen] == [(1,), (2,), (3,)]


def test_empty_bounds_and_all_missing_samples_draw_no_geometry():
    assert not list(rendered(a.anno_points([]), bounds=()))
    assert not list(rendered(a.anno_density([[], [np.nan], [np.inf]],axis=False,border=False)))


def test_missing_text_and_group_records_leave_empty_slots():
    root = rendered(a.anno_text(pd.Series(['A', pd.NA, None])))
    assert len(elements(root, 'text')) == 1
    root = rendered(a.anno_block(pd.Series(['A', pd.NA, 'B'])))
    assert len(elements(root, 'rect')) == 2
    assert [t.text for t in elements(root, 'text')] == ['A', 'B']


@pytest.mark.parametrize('name,values', [('row_anno_points', [1, 2, 3]),
    ('row_anno_histogram', [[1, 2], [], [2, 3]]),
    ('row_anno_density', [[1, 2], [], [2, 3]]), ('row_anno_text', ['A','B','C'])])
def test_r_row_aliases_default_to_left_and_retain_side_override(name, values):
    factory = getattr(a, name)
    assert factory(values).side == 'left'
    assert factory(values, side='right').side == 'right'
    with pytest.raises(ValueError, match='side'):
        factory(values, side='top')


@pytest.mark.parametrize('side', ['top', 'right'])
def test_distribution_items_remain_aligned_after_clustering_and_compression(tmp_path, side):
    from tilesig import ClusterMapPlotter
    matrix = pd.DataFrame([[9,1,5,2], [1,8,2,6], [7,3,9,1], [4,6,3,8]],
                          columns=list('ABCD'), index=list('abcd'))
    index = matrix.index if side == 'right' else matrix.columns
    samples = {name: [i*2, i*2+1] for i, name in enumerate(index)}
    captured = []
    class CaptureHistogram(a.HistogramAnnotation):
        def _render(self, f, values, *args):
            captured.append(list(values))
            return super()._render(f, values, *args)
    track = CaptureHistogram(pd.Series(samples), side=side)
    plot = ClusterMapPlotter(matrix, annotations=[track], row_cluster=True, col_cluster=True,
                            col_compression=2, row_compression=2,
                            row_dendro=False, col_dendro=False, z_score=False,
                            output_width=200, show_legend=False, random_state=7,
                            show_rownames=False, show_colnames=False)
    path = tmp_path / 'compressed.svg'
    plot.save(str(path))
    root = ET.parse(path).getroot()
    assert len(elements(root, 'rect')) >= 4
    names = plot.row_names if side == 'right' else plot.col_names
    assert captured[-1] == [samples[name] for name in names]
    original = track.df.copy(deep=True)
    plot.save(str(tmp_path / 'compressed-again.svg'))
    assert captured[-1] == [samples[name] for name in names]
    pd.testing.assert_frame_equal(track.df, original)


def test_dense_custom_callback_does_not_rescan_the_entire_panel_per_item():
    # Count the scanned lengths of tuple.index operations, avoiding fragile wall
    # clock assertions while detecting an O(n^2) lookup in a per-item callback.
    import sys
    n = 512
    seen = []
    track = a.anno_customize(range(n), panel_fun=lambda ctx: seen.append((ctx.names, ctx.values)))
    work = []
    def profile(frame, event, operation):
        if event == 'c_call' and getattr(operation, '__name__', None) == 'index':
            owner = getattr(operation, '__self__', None)
            if isinstance(owner, tuple):
                work.append(len(owner))
    previous = sys.getprofile()
    try:
        sys.setprofile(profile)
        track.draw(io.StringIO(), 80, 80, .25, ((0, n),), 0, 'up', RENDERER)
    finally:
        sys.setprofile(previous)
    assert len(seen) == n
    assert seen[-1] == ((n-1,), (n-1,))
    assert sum(work) <= 2*n, 'custom callbacks must not rescan every panel index for every item'


@pytest.mark.parametrize('side', ['top', 'right'])
def test_implicit_custom_data_use_finalized_names_with_real_reordered_axes(tmp_path, side):
    from tilesig import ClusterMapPlotter
    matrix = pd.DataFrame([[9,1,5,2], [1,8,2,6], [7,3,9,1], [4,6,3,8]],
                          columns=list('ABCD'), index=list('abcd'))
    seen = []
    track = a.anno_customize(panel_fun=seen.append, side=side)
    plot = ClusterMapPlotter(matrix, annotations=[track], row_cluster=True, col_cluster=True,
                            row_dendro=False, col_dendro=False, z_score=False,
                            output_width=200, random_state=7, reverse_cols=True,
                            show_rownames=False, show_colnames=False)
    plot.save(str(tmp_path / 'implicit.svg'))
    expected_names = plot.row_names if side == 'right' else plot.col_names
    expected_values = plot._matrix_sorted if side == 'right' else plot._matrix_sorted.T
    assert [ctx.names[0] for ctx in seen] == list(expected_names)
    for ctx, row in zip(seen, expected_values):
        np.testing.assert_array_equal(ctx.values[0], row)


@pytest.mark.parametrize('side',['top','bottom','left','right'])
def test_boxplot_factory_distributions_render_on_each_side(tmp_path,side):
    import tilesig as ts
    import xml.etree.ElementTree as ET
    distributions=[[0.,1.,2.,3.,100.],[1.,2.,3.,4.,5.]]
    ann=ts.anno_boxplot(distributions,side=side,box_color='#ff00ff',outlier_radius=2)
    df=pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b'],columns=['x','y'])
    ht=ts.Heatmap(df,annotations=[ann],dpi=96,z_score=False,cluster_rows=False,cluster_columns=False)
    path=tmp_path/f'boxes-{side}.svg';ht.save(path)
    root=ET.parse(path).getroot()
    boxes=[e for e in root.iter() if e.tag.endswith('rect') and e.attrib.get('fill')=='#ff00ff']
    assert len(boxes)==2
    circles=[e for e in root.iter() if e.tag.endswith('circle')]
    assert circles
    l=ht._last_layout
    for box in boxes:
        x,y=float(box.attrib['x']),float(box.attrib['y'])
        if side=='left':assert x<l['heatmap_x']
        if side=='right':assert x>l['heatmap_x']+l['heatmap_w']
        if side=='top':assert y<l['heatmap_y']
        if side=='bottom':assert y>l['heatmap_y']+l['heatmap_h']

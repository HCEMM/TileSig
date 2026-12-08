"""Opt-in slice drawing preserves ordering, values and existing callbacks."""
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def data():
    return pd.DataFrame(np.arange(30.).reshape(5, 6), index=list('abcde'),
                        columns=[f's{i}' for i in range(6)])


def options():
    return dict(z_score=False, row_cluster=False, col_cluster=False,
                use_gpu=False, width=55, height=40, dpi=96)


def test_slice_callback_has_one_context_per_slice_and_no_mutable_display_values():
    seen = []
    source = data()
    def callback(ctx):
        assert isinstance(ctx, ts.HeatmapSliceContext)
        assert ctx.width > 0 and ctx.height > 0
        assert ctx.values.shape == (len(ctx.row_ids), len(ctx.column_ids))
        np.testing.assert_array_equal(ctx.values, source.loc[list(ctx.row_ids), list(ctx.column_ids)])
        with pytest.raises(ValueError):
            ctx.values[0, 0] = -999
        x, y = ctx.cell_center(0, 0)
        assert ctx.x < x < ctx.x + ctx.width
        assert ctx.y < y < ctx.y + ctx.height
        with pytest.raises(IndexError):ctx.cell_center(-1, 0)
        seen.append((ctx.row_slice, ctx.column_slice, ctx.row_ids, ctx.column_ids))
    h = ts.Heatmap(source, row_split=['A']*2+['B']*3,
                   column_split=['X']*4+['Y']*2, slice_fun=callback, **options())
    h._render_svg()
    assert [(i, j) for i, j, _, _ in seen] == [(0, 0), (0, 1), (1, 0), (1, 1)]
    row_groups = [('a', 'b'), ('c', 'd', 'e')]
    column_groups = [('s0', 's1', 's2', 's3'), ('s4', 's5')]
    assert {(rows, columns) for _, _, rows, columns in seen} == {
        (rows, columns) for rows in row_groups for columns in column_groups
    }
    np.testing.assert_array_equal(h._matrix_sorted, source.iloc[ts.row_order(h), ts.column_order(h)])


def test_slice_callback_source_ids_follow_explicit_order_and_object_subset():
    seen = []
    def callback(ctx):
        np.testing.assert_array_equal(ctx.values, data().loc[list(ctx.row_ids),list(ctx.column_ids)])
        seen.append((ctx.row_ids, ctx.column_ids))
    h = ts.Heatmap(data(), row_order=list('edcba'), column_order=[5,4,3,2,1,0],
                   slice_fun=callback, **options())
    h._render_svg()
    assert seen[-1] == (tuple('edcba'), tuple(f's{i}' for i in range(5,-1,-1)))
    subset = ts.subset_heatmap(h, rows=['b','d'], columns=['s1','s4'])
    subset._render_svg()
    assert set(seen[-1][0]) == {'b','d'} and set(seen[-1][1]) == {'s1','s4'}


def test_slice_primitives_survive_all_exports_and_legacy_layer_stays_single_call(tmp_path):
    legacy = []
    def callback(ctx):
        ctx.rect(stroke='purple', line_width=1.5)
        ctx.text('A & B', color='purple', font_size=9)
        ctx.line(0, 0, 1, 1, color='purple')
    h = ts.Heatmap(data(), row_split=['A']*2+['B']*3,
                   slice_fun=callback,
                   layer_fun=lambda j,i,sink,layout: legacy.append(len(i)), **options())
    for ext in ['svg','png','pdf']:
        path = tmp_path / f'slices.{ext}'
        h.save(path)
        assert path.stat().st_size > 100
    assert legacy == [30,30,30]
    svg = (tmp_path/'slices.svg').read_text()
    ET.fromstring(svg)
    assert svg.count('A &amp; B') == 2


@pytest.mark.parametrize('value', [True, 'callback', 3])
def test_slice_callback_validates_constructor_without_silently_accepting_values(value):
    with pytest.raises(TypeError, match='slice_fun.*callable'):
        ts.Heatmap(data(), slice_fun=value, **options())


def test_source_heatmap_does_not_silently_admit_new_unbudgeted_callback():
    with pytest.raises(TypeError, match='slice_fun'):
        ts.SourceHeatmap(ts.as_matrix_source(data()), slice_fun=lambda ctx:None)


@pytest.mark.parametrize('mapping', [
    {1:'blue',2:'orange',3:'green'},
    ts.ColorMapping(colors={1:'blue',2:'orange',3:'green'}),
])
def test_discrete_numeric_colours_do_not_interpolate_between_category_codes(mapping):
    seen=[]
    h=ts.Heatmap(pd.DataFrame([[1.,2.,3.],[3.,2.,1.]]),col=mapping,
        slice_fun=lambda ctx:seen.append(ctx.values.copy()),**options())
    svg=h._render_svg()[0]
    assert len(h._category_labels)==3
    assert h._category_labels=={1:'1',2:'2',3:'3'}
    assert seen[0].tolist()==[['1','2','3'],['3','2','1']]
    assert '<svg' in svg


def test_mixed_object_numeric_label_preserves_preexisting_string_category_key():
    h=ts.Heatmap(pd.DataFrame([[1.,'x']],dtype=object),col={'1.0':'red','x':'blue'},**options())
    h._render_svg()
    assert set(h._category_labels.values())=={'1.0','x'}


@pytest.mark.parametrize('argument', [{'row_compression':2},{'col_compression':2},
                                     {'config':ts.HeatmapConfig(row_compression=2)}])
def test_slice_callback_rejects_aggregate_cells_with_misleading_source_ids(argument):
    with pytest.raises(ValueError,match='slice_fun.*compression'):
        ts.Heatmap(data(),slice_fun=lambda ctx:None,**{**options(),**argument})


def test_categorical_codes_cannot_be_averaged_into_different_categories():
    with pytest.raises(ValueError,match='categorical.*compression'):
        ts.Heatmap([['A','B'],['B','A']],col={'A':'red','B':'blue'},row_compression=2,**options())


def test_slice_callback_checks_resolved_global_legacy_profile():
    before=ts.ht_opt()
    try:
        ts.ht_opt(style='legacy')
        with pytest.raises(ValueError,match='slice_fun.*style'):
            ts.Heatmap(data(),slice_fun=lambda ctx:None,**options())
    finally:
        ts.ht_opt(RESET=True,**before)


def test_numeric_prepared_state_rejects_category_palette_before_silent_recolouring():
    values=np.array([[1.,2.],[2.,1.]])
    mapping=ts.ColorMapping(colors={1:'red',2:'blue'})
    with pytest.raises(ValueError,match='prepared.*categorical'):
        ts.prepare_heatmap(values,col=mapping,**options())
    prepared=ts.prepare_heatmap(values,**options())
    with pytest.raises(ValueError,match='prepared.*categorical'):
        prepared.heatmap(col={1:'red',2:'blue'})
    cache=ts.PreparationCache()
    cache.prepare(values,**options())
    with pytest.raises(ValueError,match='prepared.*categorical'):
        cache.prepare(values,col=mapping,**options())

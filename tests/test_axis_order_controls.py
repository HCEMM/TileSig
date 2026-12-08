"""Public ordering and drawing controls are independent on each axis."""
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def data(rows, cols):
    return np.random.default_rng(48).normal(size=(rows,cols))


@pytest.mark.parametrize('shape,visible',[((99,101),(True,False)),((101,99),(False,True)),
    ((100,100),(True,True)),((101,101),(False,False))])
def test_default_item_limit_is_inclusive_and_axis_local(shape,visible):
    h=ts.Heatmap(data(*shape),z_score=False,use_gpu=False)
    before=(ts.row_order(h).copy(),ts.column_order(h).copy())
    layout=h._compute_layout()
    assert (layout['row_dendro_w']>0,layout['col_dendro_h']>0)==visible
    np.testing.assert_array_equal(ts.row_order(h),before[0])
    np.testing.assert_array_equal(ts.column_order(h),before[1])
    assert ts.row_dend(h) is None and ts.column_dend(h) is None


def test_explicit_visibility_override_above_limit_and_disable_are_independent():
    h=ts.Heatmap(data(101,99),row_dendrogram='items',column_dendrogram='none',z_score=False,use_gpu=False)
    assert h._compute_layout()['row_dendro_w']>0
    assert h._last_layout['col_dendro_h']==0
    off=ts.Heatmap(data(20,30),auto_dendrogram_max_items=0,z_score=False)
    assert off._compute_layout()['row_dendro_w']==off._last_layout['col_dendro_h']==0


def test_limit_counts_cleaned_source_elements_before_compression():
    frame=pd.DataFrame(data(103,4));frame.iloc[:4]=np.nan
    h=ts.Heatmap(frame,ordering=None,z_score=False)
    assert h._compute_layout()['row_dendro_w']>0
    compressed=ts.Heatmap(data(102,4),ordering=None,row_compression=2,z_score=False)
    assert compressed._compute_layout()['row_dendro_w']==0


def test_split_keeps_group_tree_above_limit_with_local_order_switchable():
    groups=np.repeat(['A','B','C'],40)
    h=ts.Heatmap(data(120,8),row_split=groups,within_block_order='input',z_score=False,use_gpu=False)
    h._compute_layout()
    assert h._display_row_linkage.shape==(2,4)
    for start,end in zip([0,*h.row_breaks],[*h.row_breaks,120]):
        assert np.all(np.diff(h._row_order[start:end])>0)


def test_local_svd_and_visibility_do_not_change_each_other():
    opts=dict(row_split=np.repeat(['A','B','C'],10),column_split=np.repeat(['X','Y'],8),
              within_block_order='svd',z_score=False,use_gpu=False,random_state=11)
    a=ts.Heatmap(data(30,16),**opts)
    b=ts.Heatmap(data(30,16),row_dendrogram='none',column_dendrogram='none',**opts)
    c=ts.Heatmap(data(30,16),row_dendrogram='items',column_dendrogram='items',**opts)
    for h in (a,b,c):h._compute_layout()
    for axis in ('row','col'):
        np.testing.assert_array_equal(getattr(a,'_'+axis+'_order'),getattr(b,'_'+axis+'_order'))
        np.testing.assert_array_equal(getattr(a,'_'+axis+'_order'),getattr(c,'_'+axis+'_order'))
    assert c._display_row_linkage.shape==(29,4)


@pytest.mark.parametrize('option,value',[('auto_dendrogram_max_items',True),
    ('auto_dendrogram_max_items',-1),('auto_dendrogram_max_items',3001),
    ('within_block_order','bad'),('row_dendrogram','bad'),('item_dendrogram_order','bad')])
def test_invalid_controls_are_rejected(option,value):
    with pytest.raises((TypeError,ValueError),match=option):
        ts.Heatmap(data(5,5),**{option:value})


def test_one_axis_explicit_tree_does_not_disable_other_axis_svd():
    matrix=data(14,18)
    expected=ts.column_order(ts.Heatmap(matrix,z_score=False,use_gpu=False))
    h=ts.Heatmap(matrix,row_split=1,z_score=False,use_gpu=False)
    np.testing.assert_array_equal(ts.column_order(h),expected)
    assert h.row_linkage is not None


def test_explicit_order_is_hard_and_identity_is_still_explicit():
    matrix=data(12,8)
    h=ts.Heatmap(matrix,row_order=np.arange(12),z_score=False)
    np.testing.assert_array_equal(ts.row_order(h),np.arange(12))
    with pytest.raises(ValueError,match='order'):
        ts.Heatmap(matrix,row_order=np.arange(12),row_within_block_order='svd')

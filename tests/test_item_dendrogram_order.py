"""A full display tree must agree with the selected source identities."""
import io
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
from scipy.cluster.hierarchy import leaves_list
import tilesig as ts
from tilesig.item_display_tree import tree_matches_order,rotated_linkage


TREE=np.array([[0,1,1,2],[2,3,2,2],[4,5,5,4]],float)


def test_fixed_cherries_cannot_follow_interleaved_svd_order():
    assert not tree_matches_order(TREE,list('ABCD'),list('ACBD'))
    assert tree_matches_order(TREE,list('ABCD'),list('BADC'))
    z=rotated_linkage(TREE,list('ABCD'),list('BADC'))
    assert ''.join(np.array(list('ABCD'))[leaves_list(z)])=='BADC'
    np.testing.assert_array_equal(z[:,2:],TREE[:,2:])


def test_explicit_item_override_does_not_reorder_source_or_bindings():
    a=np.random.default_rng(3).normal(size=(101,9))
    h=ts.Heatmap(a,z_score=False,row_dendrogram='none')
    same=ts.Heatmap(a,z_score=False,row_dendrogram='items')
    h._compute_layout();same._compute_layout()
    np.testing.assert_array_equal(h._row_order,same._row_order)
    assert same._display_row_linkage.shape==(100,4)
    assert same.row_linkage is None


def test_explicit_new_tree_respects_3000_limit_before_pairwise_allocation():
    h=ts.Heatmap(np.ones((3001,2)),z_score=False,ordering=None,row_dendrogram='items',
                 show_row_names=False)
    with pytest.raises(ValueError,match='3000'):h._compute_layout()


def test_hierarchical_children_are_preserved_in_full_split_display():
    a=np.random.default_rng(7).normal(size=(12,5))
    groups=np.repeat(list('ABC'),4)
    h=ts.Heatmap(a,row_split=groups,within_block_order='hierarchical',
                row_dendrogram='items',column_dendrogram='none',z_score=False)
    h._compute_layout()
    assert h._within_children['row'] is not None
    # Every source block must remain a complete subtree, not merely contiguous
    # leaves of an unconstrained global display fit.
    z=h._display_row_linkage;n=12
    members=[{i} for i in range(n)]
    for left,right,*_ in z:members.append(members[int(left)]|members[int(right)])
    assert all(set(range(i,i+4)) in members for i in (0,4,8))


def test_categorical_item_distances_do_not_depend_on_arbitrary_codes():
    frame=pd.DataFrame([['a','b'],['a','a'],['b','a'],['b','b']])
    a=ts.Heatmap(frame,col={'a':'blue','b':'orange'})
    b=ts.Heatmap(frame.replace({'a':'x','b':'y'}),col={'x':'blue','y':'orange'})
    a._compute_layout();b._compute_layout()
    np.testing.assert_array_equal(a._display_row_linkage,b._display_row_linkage)

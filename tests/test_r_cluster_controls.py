import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def matrix():return pd.DataFrame([[0.,1.,2.],[1.,0.,2.],[10.,9.,8.],[9.,10.,8.]],index=list('abcd'),columns=list('XYZ'))


def test_km_and_split_are_real_native_groups_without_aggregating_values():
    h=ts.Heatmap(matrix(),row_km=2,row_km_repeats=3,split=['A','A','B','B'],random_state=12,z_score=False,cluster_dendrogram=False)
    h._compute_clustering()
    assert h._matrix_sorted.shape==(4,3)
    assert len(h.row_breaks)==1
    assert len(h._r_km_membership['row'])==4
    np.testing.assert_array_equal(h._matrix_sorted,matrix().to_numpy()[ts.row_order(h)][:,ts.column_order(h)])
    second=ts.Heatmap(matrix(),km=2,random_state=12,z_score=False,cluster_dendrogram=False);second._compute_clustering()
    assert len(second.row_breaks)==1


def test_column_kmeans_keeps_input_and_uses_own_native_partition():
    h=ts.Heatmap(matrix().T,column_km=2,column_km_repeats=2,random_state=5,z_score=False,cluster_dendrogram=False)
    h._compute_clustering();assert len(h.col_breaks)==1
    assert h._matrix_sorted.shape==(3,4)


def test_weighted_dendrogram_rotation_preserves_tree_heights_and_changes_order():
    tree=np.array([[0,1,1,2],[2,3,1,2],[4,5,10,4]],float)
    h=ts.Heatmap(matrix(),cluster_rows=tree,cluster_columns=False,row_dend_reorder=[4,3,2,1],z_score=False)
    np.testing.assert_array_equal(ts.row_order(h),[3,2,1,0])
    np.testing.assert_array_equal(h.row_linkage[:,2],tree[:,2])
    sub=ts.rename_heatmap(h[['a','c','d'],:],rows=['A','C','D'])
    np.testing.assert_array_equal(ts.row_order(sub),[2,1,0])


def test_explicit_slice_clustering_false_preserves_declared_group_sequence():
    h=ts.Heatmap(matrix(),row_split=['B','B','A','A'],cluster_row_slices=False,cluster_rows=False,z_score=False)
    assert list(ts.row_order(h))==[0,1,2,3]
    assert list(h._row_cluster_labels)==['B','B','A','A']
    assert h.row_cluster_order=='dendrogram'


def test_jitter_changes_clustering_distances_only_not_displayed_values():
    common=dict(row_split=1,column_split=1,cluster_method='complete',z_score=False,use_gpu=False)
    plain=ts.Heatmap(matrix(),**common);shift=ts.Heatmap(matrix(),jitter=.5,random_state=4,**common)
    plain._compute_clustering();shift._compute_clustering()
    assert not np.allclose(plain.row_linkage[:,2],shift.row_linkage[:,2])
    np.testing.assert_array_equal(shift._matrix_sorted,matrix().to_numpy()[ts.row_order(shift)][:,ts.column_order(shift)])


@pytest.mark.parametrize('opts',[{'row_km':0},{'row_km_repeats':2},{'row_km':2,'km':2},{'jitter':-1},{'row_dend_reorder':[1,2]},{'cluster_row_slices':'yes'}])
def test_invalid_controls_fail_explicitly(opts):
    with pytest.raises((TypeError,ValueError)):ts.Heatmap(matrix(),**opts)


def test_weighted_reordering_applies_inside_categorical_slices():
    h=ts.Heatmap(matrix(),row_split=['A','A','B','B'],row_dend_reorder=[4,3,2,1],z_score=False,use_gpu=False)
    np.testing.assert_array_equal(ts.row_order(h),[1,0,3,2])


def test_numeric_column_cut_alias_conflicts_with_kmeans():
    with pytest.raises(ValueError,match='numeric|ambiguous'):
        ts.Heatmap(matrix().T,column_km=2,column_split=3)


def test_vote_workspace_is_checked_before_large_allocation():
    h=ts.Heatmap(matrix(),row_km=2,row_km_repeats=2,max_clustering_bytes=1,z_score=False)
    with pytest.raises(ValueError,match='vote.*budget'):
        h._compute_clustering()

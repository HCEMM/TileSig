import numpy as np
import pandas as pd
import tilesig as ts


def test_separate_axis_distance_and_linkage_are_explicit_opt_ins():
    ht=ts.Heatmap(pd.DataFrame([[0.,0.],[1.,1.],[4.,1.]]),clustering_method_rows='complete',clustering_distance_rows='manhattan',row_split=1,cluster_columns=False,z_score=False)
    ht._compute_clustering()
    np.testing.assert_allclose(ht.row_linkage[:,2],[2.,5.])


def test_precomputed_linkage_preserves_requested_tree_order():
    tree=np.array([[0.,2.,.5,2.],[1.,3.,1.,3.]])
    ht=ts.Heatmap(pd.DataFrame([[0.,0.],[1.,1.],[4.,1.]]),cluster_rows=tree,cluster_columns=False,z_score=False)
    np.testing.assert_array_equal(ts.row_order(ht),[1,0,2])
    np.testing.assert_array_equal(ts.row_dend(ht),tree)


def test_single_item_axis_with_requested_clustering_is_valid():
    ht=ts.Heatmap(pd.DataFrame([[1.,2.,3.]]),row_split=1,column_split=1,z_score=False,use_gpu=False)
    ht._compute_clustering()
    assert ht._matrix_sorted.shape==(1,3)
    assert ht.row_linkage is None


def test_explicit_distance_budget_fails_before_pairwise_allocation(monkeypatch):
    import pytest
    from tilesig import clustering
    def forbidden(*args,**kwargs):raise AssertionError('pairwise allocation started')
    monkeypatch.setattr(clustering,'pdist',forbidden)
    ht=ts.Heatmap(pd.DataFrame(np.arange(200).reshape(100,2)),row_split=1,z_score=False,
                  clustering_distance_rows='manhattan',clustering_method_rows='complete',max_clustering_bytes=100)
    with pytest.raises(ValueError,match='pairwise distance.*budget'):ht._compute_clustering()


def test_precomputed_tree_does_not_need_pairwise_budget():
    tree=np.array([[0.,2.,.5,2.],[1.,3.,1.,3.]])
    ht=ts.Heatmap(pd.DataFrame([[0.,0.],[1.,1.],[4.,1.]]),cluster_rows=tree,z_score=False,max_clustering_bytes=1)
    np.testing.assert_array_equal(ts.row_dend(ht),tree)

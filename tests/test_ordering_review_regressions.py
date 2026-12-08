"""Source identities, membership and scientific tree contracts are immutable."""
import numpy as np
import pandas as pd
import pytest
from scipy.cluster.hierarchy import linkage,leaves_list
import tilesig as ts


def frame(n=12,m=7):return pd.DataFrame(np.random.default_rng(2).normal(size=(n,m)))


def test_discontiguous_groups_cannot_override_hard_identity_order():
    h=ts.Heatmap(frame(6),row_order=np.arange(6),row_split=['B','A']*3)
    with pytest.raises(ValueError,match='order|contiguous'):h._compute_clustering()


def test_single_manual_group_uses_unsplit_item_limit():
    h=ts.Heatmap(frame(6),row_split=['A']*6,z_score=False)
    assert h._compute_layout()['row_dendro_w']>0


@pytest.mark.parametrize('split',[None,['A']*4+['B']*4+['C']*4])
def test_explicit_tree_policy_builds_or_retains_children(split):
    h=ts.Heatmap(frame(),row_split=split,row_dendrogram='items',
                row_item_dendrogram_order='tree',within_block_order='hierarchical' if split else None,
                z_score=False,use_gpu=False)
    assert h._compute_layout()['row_dendro_w']>0
    assert h._display_row_linkage.shape==(11,4)


def test_clipping_does_not_change_membership_when_local_order_changes():
    opts=dict(ordering=None,z_score=False,row_split=3,vmin=-.2,vmax=.2,use_gpu=False)
    a=ts.Heatmap(frame(20),within_block_order='input',**opts)
    b=ts.Heatmap(frame(20),within_block_order='svd',**opts)
    a._compute_clustering();b._compute_clustering()
    np.testing.assert_array_equal(a._row_labels_original,b._row_labels_original)


def test_renamed_hierarchical_children_remain_drawable():
    h=ts.Heatmap(frame(),row_split=['A']*4+['B']*4+['C']*4,
                within_block_order='hierarchical',row_dendrogram='items',z_score=False)
    h._compute_layout()
    renamed=ts.rename_heatmap(h,rows={str(i):f'r{i}' for i in range(12)})
    assert renamed._compute_layout()['row_dendro_w']>0


def test_parent_separator_uses_order_compatible_item_tree():
    h=ts.Heatmap(frame(),z_score=False,row_split=3,row_within_block_order='svd',show_parent_dend_line=True)
    h._compute_layout();tree=h._display_row_linkage
    positions=getattr(tree,'_display_leaf_positions',None)
    if positions is not None:
        np.testing.assert_array_equal(positions[leaves_list(tree)],np.arange(12)*10+5)
    else:
        np.testing.assert_array_equal(leaves_list(tree),h._row_order)


def test_workspace_fallback_keeps_grouped_candidate_order():
    h=ts.Heatmap(frame(),row_order=np.arange(12),column_split=['a','b','a','b','a','b','a'],
                column_within_block_order='input',max_clustering_bytes=32,
                row_dendrogram='none',column_dendrogram='none',z_score=False)
    h._compute_clustering()
    assert len(h.col_breaks)==1
    assert sorted(np.diff(np.r_[0,h.col_breaks,7]))==[3,4]


def test_nonhierarchical_explicit_full_tree_is_rejected_even_when_hidden():
    h=ts.Heatmap(frame(),row_split=1,cluster_method='kmeans',show_row_dend=False)
    with pytest.raises(ValueError,match='hierarch'):h._compute_clustering()


@pytest.mark.parametrize('extra',[{'cluster_order':'avg_desc'},{'reverse_columns':True}])
def test_block_order_controls_do_not_drop_public_local_svd_default(extra):
    h=ts.Heatmap(frame(),row_split=['A']*4+['B']*4+['C']*4,z_score=False,**extra)
    h._compute_clustering()
    assert h.render_report['within_block_order']['row']['method']=='svd'


def test_compatible_explicit_permutation_keeps_supplied_scientific_tree():
    x=frame();tree=linkage(x.to_numpy(),method='complete');order=leaves_list(tree)[::-1]
    h=ts.Heatmap(x,row_order=order,cluster_rows=tree,row_item_dendrogram_order='tree',z_score=False)
    h._compute_layout()
    assert h.row_linkage is not None
    assert tuple(h.row_names)==tuple(map(str,order))


def test_explicit_items_rejects_compression_even_after_single_cell_collapse():
    h=ts.Heatmap(frame(6),row_compression=9,row_dendrogram='items')
    with pytest.raises(ValueError,match='uncompressed|compress'):h._compute_layout()

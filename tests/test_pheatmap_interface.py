"""Explicit, limited translation; never a second rendering backend."""
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def test_pheatmap_fixed_gaps_keep_the_unclustered_axes_in_input_order():
    data = np.array([[1., 10, 7, 4], [3, 8, 5, 1], [6, 1, 4, 10], [9, 3, 7, 7]])
    plot = ts.pheatmap(data, scale='none', cluster_rows=False, cluster_cols=False, gaps_row=[2])
    np.testing.assert_array_equal(ts.row_order(plot), [0, 1, 2, 3])
    np.testing.assert_array_equal(ts.column_order(plot), [0, 1, 2, 3])
    assert list(plot.row_breaks) == [2]


@pytest.mark.parametrize('cutree', [None, 2])
def test_pheatmap_explicit_clustering_creates_a_tree_on_the_requested_axis(cutree):
    data = np.array([[1., 10, 7, 4], [3, 8, 5, 1], [6, 1, 4, 10], [9, 3, 7, 7]])
    plot = ts.pheatmap(data, scale='none', cluster_rows=True, cluster_cols=False,
                      cutree_rows=cutree, clustering_method='complete')
    assert ts.row_dend(plot).shape == (3, 4)
    assert ts.column_dend(plot) is None
    np.testing.assert_array_equal(ts.column_order(plot), [0, 1, 2, 3])
    assert len(plot.row_breaks) == (0 if cutree is None else 1)


def frame():return pd.DataFrame(np.arange(1,13,dtype=np.float32).reshape(3,4),index=list('abc'),columns=list('WXYZ'))


def test_pheatmap_keeps_native_defaults_and_returns_native_object():
    p=ts.pheatmap(frame(),row_cluster=False,col_cluster=False,dpi=96)
    assert isinstance(p,ts.Heatmap) and p.z_score is True and p.cluster_method=='auto'
    p._compute_clustering()
    other=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,dpi=96);other._compute_clustering()
    np.testing.assert_array_equal(p._matrix_sorted,other._matrix_sorted)


def test_pheatmap_explicit_raw_scale_names_annotations_and_native_export(tmp_path):
    metadata=pd.DataFrame({'group':['A','A','B','B']},index=list('WXYZ'))
    p=ts.pheatmap(frame(),scale='none',cluster_rows=False,cluster_cols=False,
        color=['white','red'],annotation_col=metadata,annotation_colors={'group':{'A':'blue','B':'red'}},
        legend=False,main='Example',labels_row=['One','Two','Three'],show_rownames=False,
        show_colnames=False,width_mm=60,dpi=96)
    p.save(tmp_path/'compatibility.svg')
    assert not p.z_score and not p.row_cluster and not p.col_cluster
    assert not p._visual_options['show_heatmap_legend']
    assert 'Example' in (tmp_path/'compatibility.svg').read_text()
    assert len(p.all_annotations)==1


def test_pheatmap_column_scaling_is_explicit_and_keeps_input_untouched():
    data=frame();before=data.copy(deep=True)
    p=ts.pheatmap(data,scale='column',cluster_rows=False,cluster_cols=False)
    p._compute_clustering()
    expected=(data-data.mean(axis=0))/data.std(axis=0,ddof=1)
    np.testing.assert_allclose(p._matrix_sorted,expected.to_numpy(),rtol=1e-6)
    assert not p.z_score
    pd.testing.assert_frame_equal(data,before)


@pytest.mark.parametrize('axis',['rows','cols'])
def test_pheatmap_passes_supplied_linkage_to_existing_heatmap_contract(axis):
    from scipy.cluster.hierarchy import linkage,leaves_list
    data=frame();z=linkage(data.to_numpy() if axis=='rows' else data.to_numpy().T,method='complete')
    opts={'cluster_rows':False,'cluster_cols':False};opts['cluster_'+axis]=z
    p=ts.pheatmap(data,scale='none',use_gpu=False,**opts)
    p._compute_clustering()
    np.testing.assert_array_equal(p._row_order if axis=='rows' else p._col_order,leaves_list(z))


@pytest.mark.parametrize('axis',['rows','cols'])
def test_pheatmap_rejects_conflicting_supplied_linkage_inputs(axis):
    from scipy.cluster.hierarchy import linkage
    data=frame().to_numpy();data=data if axis=='rows' else data.T
    first=linkage(data,method='complete');second=linkage(data,method='single')
    native='row_linkage_input' if axis=='rows' else 'col_linkage_input'
    opts={'cluster_rows':False,'cluster_cols':False,'cluster_'+axis:first,native:second}
    with pytest.raises(TypeError,match='cluster_'+axis+'.*'+native):
        ts.pheatmap(frame(),scale='none',**opts)


@pytest.mark.parametrize('kwargs,match',[
    ({'scale':'invalid'},'scale'),
    ({'scale':'none','z_score':True},'scale.*z_score'),
    ({'cluster_cols':False,'col_cluster':True},'cluster_cols.*col_cluster'),
    ({'kmeans_k':-1},'kmeans_k'),
])
def test_pheatmap_rejects_conflicts_and_unimplemented_arguments(kwargs,match):
    with pytest.raises((TypeError,ValueError),match=match):ts.pheatmap(frame(),**kwargs)

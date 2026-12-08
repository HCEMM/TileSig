"""Native renderer can consume explicit algorithm selections or owned results."""
import numpy as np
import pandas as pd
import pytest
from scipy.cluster.hierarchy import linkage
import tilesig as ts


def frame():return pd.DataFrame(np.arange(20).reshape(4,5),index=list('abcd'),columns=list('vwxyz'))


@pytest.mark.parametrize('factory',['Heatmap','DotHeatmap','SourceHeatmap'])
def test_external_result_order_no_refit_and_native_exports(factory,tmp_path,monkeypatch):
    data=frame()
    if factory=='SourceHeatmap':plot=ts.SourceHeatmap(ts.as_matrix_source(data),row_cluster=False,col_cluster=False,z_score=False)
    elif factory=='DotHeatmap':plot=ts.DotHeatmap(data,np.full(data.shape,.5),row_cluster=False,col_cluster=False,z_score=False)
    else:plot=ts.Heatmap(data,z_score=False)
    result=ts.AlgorithmResult.from_order([3,2,1,0],list('dcba'),labels=['A','B','B','A'])
    assert ts.bind_algorithm(plot,'row',result) is plot
    plot._compute_clustering()
    assert list(plot.row_names)==list('abcd')
    assert ts.algorithm_result(plot,'row').ordered_ids==tuple('abcd')
    # Supplied result is reused across exports, without any native fitter call.
    import tilesig.renderer as renderer
    monkeypatch.setattr(renderer,'_fast_linkage',lambda *a,**kw:pytest.fail('refit'))
    for fmt in ('png','pdf','svg'):
        plot.save(tmp_path/f'{factory}.{fmt}')
        assert (tmp_path/f'{factory}.{fmt}').stat().st_size>100


def test_custom_runner_gets_prepared_data_ids_and_exact_order():
    calls=[];reg=ts.AlgorithmRegistry(builtins=False)
    def run(inp,params):
        calls.append((inp.data.copy(),inp.item_ids,params))
        return ts.AlgorithmResult.from_order([3,1,2,0],inp.item_ids,labels=[0,1,0,1],method='custom')
    reg.register('custom',run)
    plot=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,z_score=True,use_sparse=False,z_clip_percentile=0)
    ts.bind_algorithm(plot,'row','custom',registry=reg,parameters={'user':'value'})
    plot._compute_clustering()
    assert list(plot.row_names)==list('dbca') and len(calls)==1
    np.testing.assert_allclose(calls[0][0].mean(1),0,atol=1e-6)
    assert calls[0][1]==tuple('abcd') and calls[0][2]=={'user':'value'}
    result=ts.algorithm_result(plot,'row');assert result.method=='custom'
    np.testing.assert_array_equal(result.labels,[0,1,0,1])
    with pytest.raises(ValueError,match='prepar'):ts.bind_algorithm(plot,'col','ward')


def test_external_tree_alignment_copy_operations_and_missing_ids():
    z=linkage([[0],[10],[1],[11]],method='complete')
    result=ts.AlgorithmResult.from_linkage(z,list('dcba'))
    plot=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,z_score=False)
    ts.bind_algorithm(plot,'row',result)
    subset=ts.subset_heatmap(plot,rows=['a','c','d'])
    subset._compute_clustering()
    assert ts.algorithm_result(subset,'row').ordered_ids==tuple(x for x in result.ordered_ids if x in 'acd')
    renamed=ts.rename_heatmap(plot,rows=['A','B','C','D'])
    renamed._compute_clustering()
    assert ts.algorithm_result(renamed,'row').ordered_ids==tuple(x.upper() for x in result.ordered_ids)
    plot._compute_clustering()
    renamed2=ts.rename_heatmap(plot,rows=['A','B','C','D'])
    assert ts.algorithm_result(renamed2,'row').ordered_ids==tuple(x.upper() for x in result.ordered_ids)
    bad=ts.Heatmap(frame(),row_cluster=False,col_cluster=False)
    ts.bind_algorithm(bad,'row',ts.AlgorithmResult(list('wxyz')))
    with pytest.raises(ValueError,match='ID'):bad._compute_clustering()


def test_binding_conflicts_budget_reduction_and_legacy_readout():
    for kwargs in [{'row_cluster_map':dict(zip('abcd','aabb'))},{'row_order':[3,2,1,0]}, {'row_km':2},{'row_dend_reorder':True}]:
        plot=ts.Heatmap(frame(),col_cluster=False,**kwargs)
        with pytest.raises(ValueError,match='conflict'):ts.bind_algorithm(plot,'row','ward')
    p=ts.Heatmap(frame(),row_cluster=False,col_cluster=False)
    with pytest.raises(ValueError):ts.bind_algorithm(p,'rows','ward')
    with pytest.raises(ValueError,match='clustering'):ts.bind_algorithm(p,'row',ts.AlgorithmResult.from_embedding(np.eye(4),list('abcd')))
    p=ts.Heatmap(frame(),row_split=2,col_split=2,use_gpu=False,z_score=False)
    p._compute_clustering()
    result=ts.algorithm_result(p,'row')
    assert result.item_ids==tuple('abcd') and result.ordered_ids==tuple(p.row_names)
    assert result.report['backend']=='fastcluster'
    p=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,row_compression=2)
    with pytest.raises(ValueError,match='compress'):ts.algorithm_result(p,'row')


def test_bound_native_selection_reverse_order_and_composition(tmp_path):
    data=frame()
    plot=ts.Heatmap(data,row_cluster=False,col_cluster=False,z_score=False,reverse_columns=True)
    ts.bind_algorithm(plot,'col','complete',parameters={'n_clusters':2})
    expected=ts.run_algorithm(pd.DataFrame(data.to_numpy().T,index=data.columns),'complete',parameters={'n_clusters':2})
    result=ts.algorithm_result(plot,'col')
    assert result.ordered_ids==expected.ordered_ids
    assert tuple(plot.col_names)==tuple(reversed(expected.ordered_ids))
    copy=ts.subset_heatmap(plot,columns=['v','x','z'])
    copied=ts.algorithm_result(copy,'col')
    assert set(copied.item_ids)==set('vxz') and copied.method=='complete'
    # Native composition copies and aligns panels; binding remains consumable.
    a=ts.Heatmap(data,row_cluster=False,col_cluster=False,z_score=False)
    b=ts.Heatmap(data,row_cluster=False,col_cluster=False,z_score=False)
    ts.bind_algorithm(a,'row',ts.AlgorithmResult.from_order([2,1,3,0],list('abcd')))
    (a+b).save(tmp_path/'composition.svg')
    assert (tmp_path/'composition.svg').stat().st_size>100


def test_source_binding_budget_blocks_before_materialization():
    source=ts.as_matrix_source(np.eye(40,dtype=np.float32))
    plot=ts.SourceHeatmap(source,row_cluster=False,col_cluster=False,max_clustering_bytes=1000)
    ts.bind_algorithm(plot,'row','ward')
    with pytest.raises(MemoryError,match='max_clustering_bytes'):plot._compute_clustering()
    assert source.read_calls==0


@pytest.mark.parametrize('kwargs',[{'row_cluster_order':'avg'},{'cluster_order':'avg'}, {'cluster_row_slices':True}])
def test_review_binding_rejects_conflicting_post_order_controls(kwargs):
    p=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,**kwargs)
    with pytest.raises(ValueError,match='conflict'):ts.bind_algorithm(p,'row','ward')

"""Identity, ownership and explicit extension contracts (workflow point 4)."""
import numpy as np
import pandas as pd
import pytest
from scipy import sparse
from scipy.cluster.hierarchy import linkage, leaves_list
import tilesig as ts


def test_input_axis_ids_dtype_snapshot_and_dense_budget():
    frame=pd.DataFrame(np.arange(12,dtype=np.float64).reshape(3,4),index=list('abc'),columns=list('wxyz'))
    inp=ts.AlgorithmInput(frame,item_axis=1,random_state=17)
    assert inp.item_ids==tuple('wxyz') and inp.shape==(4,3)
    assert inp.data.dtype==np.float64 and inp.random_state==17
    frame.iloc[:]=0
    assert inp.data.sum()==66
    copy=inp.data;copy.setflags(write=True);copy[:]=0
    assert inp.data.sum()==66
    sp=ts.AlgorithmInput(sparse.eye(1000,format='csr'),max_bytes=400000)
    assert sparse.issparse(sp.data)
    with pytest.raises(MemoryError,match='max_bytes'):sp.dense()


def test_validation_before_source_reads_or_default_id_allocation():
    source=ts.as_matrix_source(np.arange(6).reshape(2,3),row_names=list('ab'),column_names=list('xyz'),block_bytes=64)
    with pytest.raises(MemoryError,match='max_bytes'):ts.AlgorithmInput(source,max_bytes=1)
    assert source.read_calls==0
    inp=ts.AlgorithmInput(source,item_axis=1)
    np.testing.assert_array_equal(inp.data,np.arange(6).reshape(2,3).T)
    assert source.max_read_cells<=2
    for ids in [['a','a'],[1,'1'],[None,'a']]:
        with pytest.raises(ValueError,match='ID'):ts.AlgorithmInput(np.eye(2),item_ids=ids)
    for data in [np.array([[np.nan]]),np.array([[1j]]),np.array([['x']])]:
        with pytest.raises(ValueError):ts.AlgorithmInput(data)
    with pytest.raises(ValueError):ts.AlgorithmInput(np.ones((2,3)),input_kind='graph')
    with pytest.raises(ValueError):ts.AlgorithmInput(np.eye(2),random_state=True)


def test_result_tree_alignment_subset_and_rename():
    ids=tuple('abcd');z=linkage([[0],[1],[10],[11]],method='complete')
    result=ts.AlgorithmResult.from_linkage(z,ids,labels=[0,0,1,1],method='external')
    order_ids=tuple(ids[i] for i in leaves_list(z))
    aligned=result.align(tuple('dcab'))
    assert aligned.ordered_ids==order_ids
    assert ts.Dendrogram(aligned.linkage,aligned.item_ids).leaf_labels==order_ids
    small=aligned.subset(tuple('cda'))
    assert small.ordered_ids==tuple(x for x in order_ids if x in 'cda')
    assert ts.Dendrogram(small.linkage,small.item_ids).leaf_labels==small.ordered_ids
    renamed=small.rename({'a':'geneA'})
    assert 'geneA' in renamed.item_ids
    np.testing.assert_array_equal(renamed.embedding,small.embedding)
    with pytest.raises(ValueError,match='ID'):result.align(tuple('abce'))
    with pytest.raises(ValueError,match='order'):ts.AlgorithmResult(ids,linkage=z,order=[3,2,1,0])
    bad=z.copy();bad[0,3]=9
    with pytest.raises(ValueError):ts.AlgorithmResult.from_linkage(bad,ids)


def test_labels_embedding_and_order_factories_are_defensive():
    labels=pd.Series(['B','A','B'],index=list('abc'))
    result=ts.AlgorithmResult.from_labels(labels,method='known')
    assert result.ordered_ids==tuple('acb') and result.linkage is None
    labels.iloc[0]='mutated'
    assert result.labels.iloc[0]=='B'
    changed=result.labels;changed.iloc[0]='changed'
    assert result.labels.iloc[0]=='B'
    reduction=ts.AlgorithmResult.from_embedding(np.ones((3,2)),list('abc'),method='external')
    assert reduction.kind=='reduction' and reduction.labels is None and reduction.linkage is None
    for order in [[0,0,1],[0,1],[0.,1.5,2.]]:
        with pytest.raises(ValueError):ts.AlgorithmResult(list('abc'),order=order)
    with pytest.raises(ValueError):ts.AlgorithmResult(list('abc'),embedding=np.ones((2,3)))
    with pytest.raises(ValueError):ts.AlgorithmResult.from_labels([None,1],list('ab'))


def test_registry_explicit_names_outputs_and_runner_isolation():
    registry=ts.AlgorithmRegistry(builtins=False)
    calls=[]
    def runner(inp,params):
        calls.append((inp.item_ids,params))
        return ts.AlgorithmResult.from_order([2,1,0],inp.item_ids,method='custom',parameters=params)
    registry.register('reverse',runner,kind='clustering',input_kinds=('matrix',),supports_sparse=False)
    result=ts.run_algorithm(pd.DataFrame(np.eye(3),index=list('abc')),'reverse',registry=registry,parameters={'x':[1]})
    assert result.ordered_ids==tuple('cba') and calls[0][0]==tuple('abc')
    with pytest.raises(ValueError,match='registered'):registry.register('reverse',runner)
    with pytest.raises(ValueError,match='Unknown'):ts.run_algorithm(np.eye(3),'missing',registry=registry)
    with pytest.raises(ValueError,match='sparse'):ts.run_algorithm(sparse.eye(3),'reverse',registry=registry)
    registry.register('bad',lambda inp,p:np.zeros(3))
    with pytest.raises(TypeError,match='AlgorithmResult'):ts.run_algorithm(np.eye(3),'bad',registry=registry)
    registry.register('ids',lambda inp,p:ts.AlgorithmResult(list('xyz')))
    with pytest.raises(ValueError,match='ID'):ts.run_algorithm(np.eye(3),'ids',registry=registry)
    registry.register('kind',lambda inp,p:ts.AlgorithmResult.from_embedding(np.eye(3),inp.item_ids))
    with pytest.raises(ValueError,match='kind'):ts.run_algorithm(np.eye(3),'kind',registry=registry)


def test_contract_rejects_mislabelled_graph_and_defends_nested_metadata():
    graph=pd.DataFrame(np.eye(2),index=list('ab'),columns=list('ab'))
    with pytest.raises(ValueError,match='ID'):
        ts.AlgorithmInput(graph,input_kind='graph',item_ids=list('ba'))
    params={'nested':[1]};report={'backend':{'name':'custom'}}
    result=ts.AlgorithmResult(list('ab'),parameters=params,report=report)
    params['nested'].append(2);report['backend']['name']='changed'
    assert result.parameters=={'nested':[1]} and result.report['backend']['name']=='custom'
    for bad in [True,-1,2**32]:
        with pytest.raises(ValueError,match='random_state'):ts.AlgorithmResult(list('ab'),random_state=bad)


def test_registry_result_names_and_seed_provenance():
    registry=ts.AlgorithmRegistry(builtins=False)
    registry.register('external_order',lambda x,p:ts.AlgorithmResult.from_order([1,0],x.item_ids))
    result=ts.run_algorithm(np.eye(2),'external_order',registry=registry,random_state=8)
    assert result.report['registered_name']=='external_order'
    assert result.report['input_random_state']==8
    assert result.report['backend']=='custom runner (unreported)'


@pytest.mark.parametrize('explicit_ids',[None,list('ba')])
def test_review_source_graph_ids_checked_before_any_read(explicit_ids):
    columns=list('ba') if explicit_ids is None else list('ab')
    source=ts.as_matrix_source(np.eye(2),row_names=list('ab'),column_names=columns,block_bytes=64)
    with pytest.raises(ValueError,match='ID'):
        ts.AlgorithmInput(source,input_kind='graph',item_ids=explicit_ids)
    assert source.read_calls==0

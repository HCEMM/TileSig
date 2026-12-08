"""Explicit pre-preparation algorithm bindings on the retained native renderer."""
from copy import deepcopy
import numpy as np
import pandas as pd
from .algorithm_types import AlgorithmInput, AlgorithmResult
from .algorithms import AlgorithmRegistry, run_algorithm


def _axis(axis):
    if axis not in ('row','col'): raise ValueError("axis must be 'row' or 'col'")
    return axis


def bind_algorithm(plot, axis, algorithm, *, parameters=None, registry=None):
    """Bind a registered clustering method or source-ID-bound external result.

    Mutates and returns an unprepared plot. External results assert identity,
    not equality of data values/transformations: the caller selects their numeric
    representation. This is not the deferred prepared-result/cache feature.
    """
    from .renderer import ClusterMapPlotter
    _axis(axis)
    if not isinstance(plot,ClusterMapPlotter): raise TypeError('plot must be a native heatmap')
    if plot._matrix_sorted is not None: raise ValueError('bind algorithms before plot preparation; construct a new plot')
    diagonal = getattr(plot, 'ordering', None) == 'diagonal'
    if diagonal and not getattr(plot, '_uses_default_ordering', False):
        raise ValueError('diagonal ordering conflicts with an algorithm binding')
    controls=getattr(plot,'_r_controls',{})
    reorder=controls.get(axis+'_reorder',False)
    explicit_order=getattr(plot,'_input_row_order' if axis=='row' else '_input_col_order',None)
    if explicit_order is None and hasattr(plot,'_source_rows'):
        explicit_order=getattr(plot,'_source_rows' if axis=='row' else '_source_columns')
    block_order=getattr(plot,axis+'_cluster_order')
    if block_order is None: block_order=plot.cluster_order
    conflict=(block_order not in (None,'dendrogram') or getattr(plot,axis+'_cluster_map') is not None or
              any(plot._visual_options.get(axis+k) is not None for k in ('_linkage_input','_distance','_cluster_method')) or
              controls.get(axis+'_km') is not None or not isinstance(reorder,(bool,np.bool_)) or bool(reorder) or
              bool(controls.get('jitter',0)) or
              getattr(plot,'_explicit_axis_orders',{}).get(axis,False) or
              axis in getattr(plot, '_source_order_axes', ()) or
              explicit_order is not None and not np.array_equal(explicit_order,np.arange(len(explicit_order))))
    if conflict: raise ValueError('algorithm binding conflicts with an explicit order, map, tree, distance or R clustering control')
    if isinstance(algorithm,AlgorithmResult):
        if algorithm.kind!='clustering': raise ValueError('heatmap binding requires a clustering result')
        if parameters is not None or registry is not None: raise ValueError('external result conflicts with parameters/registry')
        binding=algorithm.align(algorithm.item_ids)
    elif isinstance(algorithm,str):
        selected=AlgorithmRegistry() if registry is None else registry
        if not isinstance(selected,AlgorithmRegistry): raise TypeError('registry must be AlgorithmRegistry')
        entries=[e for e in selected.available(kind='clustering') if e['name']==algorithm]
        if not entries: raise ValueError(f'Unknown clustering algorithm {algorithm!r}')
        if 'matrix' not in entries[0]['input_kinds']: raise ValueError('native binding supplies a prepared matrix; compute graph/embedding results separately and bind the result')
        binding=(algorithm,deepcopy(dict(parameters or {})),deepcopy(selected))
    else: raise TypeError('algorithm must be a registered name or AlgorithmResult')
    bindings=dict(getattr(plot,'_algorithm_bindings',{}));bindings[axis]=binding;plot._algorithm_bindings=bindings
    setattr(plot,axis+'_cluster',True)
    if getattr(plot,axis+'_split') in (None,0): setattr(plot,axis+'_split',1)
    return plot


def dispatch_bound(plot, data, axis, n_clusters):
    """Called only at the common native selector boundary, after transforms."""
    binding=getattr(plot,'_algorithm_bindings',{}).get(axis)
    if binding is None: return False
    ids=getattr(plot,'_dendrogram_source_row_ids' if axis=='row' else '_dendrogram_source_column_ids')
    if isinstance(binding,AlgorithmResult): result=binding.align(ids)
    else:
        name,params,registry=binding
        params=deepcopy(params)
        # Only native adapters have a tree-cut parameter. Custom runners receive
        # exactly their declared parameters, without injected assumptions.
        from .algorithm_adapters import native_cluster
        from functools import partial
        runner=registry._entries['clustering',name][0]
        if isinstance(runner,partial) and runner.func is native_cluster:
            params.setdefault('n_clusters',n_clusters)
        inp=AlgorithmInput(data,item_ids=ids,random_state=plot.random_state,
                           max_bytes=plot._visual_options.get('max_clustering_bytes',256*1024**2))
        result=run_algorithm(inp,name,registry=registry,parameters=params)
    results=dict(getattr(plot,'_algorithm_results',{}));results[axis]=result;plot._algorithm_results=results
    order=result.order
    labels=np.full(len(ids),'',dtype=object) if result.labels is None else result.labels.to_numpy()[order]
    codes=pd.factorize(labels,sort=False)[0]
    setattr(plot,'row_linkage' if axis=='row' else 'col_linkage',result.linkage)
    setattr(plot,'_'+axis+'_order',order)
    setattr(plot,axis+'_breaks',np.flatnonzero(np.diff(codes)!=0)+1)
    setattr(plot,'_'+axis+'_cluster_labels',labels)
    return True


def algorithm_result(plot, axis):
    """Read a defensive source-indexed result; lossy compression is rejected.

    Explicit bindings return their algorithm order before display reversal.
    Unbound plots return the final order over retained source IDs and report
    the applied display-order steps. A linkage is returned only when its leaf
    order agrees with that final order.
    """
    _axis(axis)
    plot._compute_clustering()
    if plot.row_compression!=1 or plot.col_compression!=1:
        raise ValueError('algorithm_result cannot recover full source state after display compression')
    bound=getattr(plot,'_algorithm_results',{}).get(axis)
    if bound is not None: return bound.align(bound.item_ids)
    ids=getattr(plot,'_dendrogram_source_row_ids' if axis=='row' else '_dendrogram_source_column_ids')
    order=np.asarray(getattr(plot,'_'+axis+'_order'),dtype=int)
    if len(order)!=len(ids): raise ValueError('compressed or incomplete source order cannot be returned')
    ordered_labels=getattr(plot,'_'+axis+'_cluster_labels',None)
    labels=None
    if ordered_labels is not None:
        labels=np.empty(len(ids),dtype=object);labels[order]=ordered_labels
    tree=getattr(plot,'row_linkage' if axis=='row' else 'col_linkage')
    report=deepcopy(getattr(plot,'_algorithm_trace',{}).get(
        axis, {'backend': 'identity', 'device': 'cpu', 'resolved_method': 'identity'},
    ))
    steps = deepcopy(getattr(plot, '_display_order_steps', {}).get(axis, []))
    if axis in getattr(plot, '_source_order_axes', ()):
        steps.insert(0, {'method': 'explicit_order', 'backend': 'caller'})
    selection_steps = {'explicit_order', 'svd_angular', 'diagonal', 'input_fallback'}
    selection = next((step for step in reversed(steps) if step['method'] in selection_steps), None)
    if selection is None and steps and report['resolved_method'] == 'identity':
        selection = steps[-1]
    if selection is not None and report['backend'] in ('identity', 'cluster_map'):
        if report['backend'] == 'cluster_map':
            report = {'grouping': report}
        report.update(resolved_method=selection['method'], backend=selection.get('backend', 'native'), device='cpu')
    if tree is not None:
        from .dendrograms import Dendrogram
        if not np.array_equal(Dendrogram(tree,ids).leaf_order,order):
            tree=None;report['tree_omitted']='display order differs from retained tree leaf traversal'
    report.update(representation='native prepared numeric space',order_policy='final full-source display order',
                  z_score=plot.z_score,z_clip_percentile=plot.z_clip_percentile,display_order_steps=steps)
    result = AlgorithmResult(ids,order=order,labels=labels,linkage=tree,
                             method=report['resolved_method'],random_state=plot.random_state,report=report)
    source = getattr(plot, '_input_source', None)
    if source is not None:
        source_ids, positions = ((source.index, plot._source_rows) if axis == 'row'
                                 else (source.columns, plot._source_columns))
        result = result.align(source_ids[np.sort(positions)])
    return result


def transform_bindings(out, *, row_map=None, column_map=None, subset=False):
    bindings=getattr(out,'_algorithm_bindings',None)
    if not bindings:return
    updated={}
    for axis,value in bindings.items():
        if isinstance(value,AlgorithmResult):
            if subset:
                from .object_ops import _clean_axis_ids
                value=value.subset(_clean_axis_ids(out,axis))
            else: value=value.rename((row_map if axis=='row' else column_map) or {})
        updated[axis]=value
    out._algorithm_bindings=updated
    if subset:out.__dict__.pop('_algorithm_results',None)
    elif hasattr(out,'_algorithm_results'):
        out._algorithm_results={axis:r.rename((row_map if axis=='row' else column_map) or {}) for axis,r in out._algorithm_results.items()}

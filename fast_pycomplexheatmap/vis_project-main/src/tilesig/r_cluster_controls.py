"""Opt-in R-named controls on the retained native clustering pipeline.

K-means uses the project's MiniBatchKMeans, repeated partitions use aligned
label voting (not R clue::cl_consensus). No input aggregation or display-value
change. O(n*k) voting storage avoids an n*n consensus matrix.
"""
import numpy as np
import pandas as pd


def extract(kwargs,frame):
    for old,new in [('km','row_km'),('split','row_split')]:
        if old in kwargs:
            if new in kwargs:raise TypeError(f'{old} and {new} both supplied')
            kwargs[new]=kwargs.pop(old)
    result={}
    for axis,rname,ids in [('row','row',frame.index),('col','column',frame.columns)]:
        k=kwargs.pop(rname+'_km',None);repeat=kwargs.pop(rname+'_km_repeats',None)
        if k is not None:
            if not isinstance(k,(int,np.integer)) or isinstance(k,(bool,np.bool_)) or not 1<=k<=len(ids):raise ValueError(rname+'_km must be a positive integer within the axis length')
            split=kwargs.get('column_split',kwargs.get('col_split')) if axis=='col' else kwargs.get('row_split')
            if split is not None and np.isscalar(split):raise ValueError('km with a numeric tree cut is ambiguous; use categorical splits')
            if kwargs.get(axis+'_linkage_input') is not None:raise ValueError('km conflicts with supplied linkage')
            result[axis+'_km']=int(k)
        if repeat is not None and (not isinstance(repeat,(int,np.integer)) or isinstance(repeat,(bool,np.bool_)) or repeat<1 or k is None):raise ValueError('km_repeats requires km and a positive integer repeat count')
        if k is not None:result[axis+'_repeats']=int(repeat or 1)
        reorder=kwargs.pop(rname+'_dend_reorder',None)
        if reorder is not None:
            if isinstance(reorder,(bool,np.bool_)):result[axis+'_reorder']=bool(reorder)
            else:
                weights=np.asarray(reorder,dtype=float)
                if weights.shape!=(len(ids),) or not np.isfinite(weights).all():raise ValueError('dend_reorder weights must be finite and match the input axis')
                result[axis+'_reorder']=pd.Series(weights,index=ids.map(str))
        if reorder is not None and not (isinstance(reorder,(bool,np.bool_)) and not reorder) and k is None:
            enabled=kwargs.get('cluster_rows' if axis=='row' else 'cluster_columns',kwargs.get(axis+'_cluster',True))
            if not isinstance(enabled,(bool,np.bool_)) or enabled:kwargs.setdefault(axis+'_split',1)
        key='cluster_'+rname+'_slices'
        if key in kwargs:
            value=kwargs.pop(key)
            if not isinstance(value,(bool,np.bool_)):raise TypeError(key+' must be boolean')
            native=axis+'_cluster_order'
            if native in kwargs:raise TypeError(key+' and '+native+' both supplied')
            kwargs[native]='cluster_between_groups' if value else 'dendrogram'
            result[axis+'_slice_rule']='native correlation/average group means' if value else 'preserve input slice sequence'
    if 'jitter' in kwargs:
        v=kwargs.pop('jitter')
        if isinstance(v,(bool,np.bool_)):v=1e-10 if v else 0.
        if not np.isscalar(v) or not np.isfinite(v) or v<0:raise ValueError('jitter must be a nonnegative finite magnitude or boolean')
        result['jitter']=float(v)
    return result


def _vote(data,k,repeats,plotter):
    from sklearn.cluster import MiniBatchKMeans
    from scipy.optimize import linear_sum_assignment
    rng=np.random.default_rng(plotter.random_state)
    required=8*(len(data)*k+2*k*k+3*len(data))
    budget=plotter._visual_options.get('max_clustering_bytes')
    if budget is not None and required>budget:raise ValueError(f'km vote workspace estimate {required} bytes exceeds budget {budget}; reduce km or raise max_clustering_bytes explicitly')
    votes=np.zeros((len(data),k),dtype=np.int64)
    first=None
    for run in range(repeats):
        labels=MiniBatchKMeans(n_clusters=k,n_init=plotter.kmeans_n_init,batch_size=plotter.kmeans_batch_size or 4096,random_state=int(rng.integers(0,2**31-1))).fit_predict(data)
        if first is None:first=labels.copy()
        else:
            contingency=np.zeros((k,k),dtype=np.int64);np.add.at(contingency,(first,labels),1)
            a,b=linear_sum_assignment(-contingency);mapping=np.empty(k,int);mapping[b]=a;labels=mapping[labels]
        votes[np.arange(len(data)),labels]+=1
    return votes.argmax(axis=1)


def prepare(plotter,data,row_ids,col_ids):
    controls=getattr(plotter,'_r_controls',{})
    plotter._r_km_provenance = {}
    if not controls:return data
    weights={};members={}
    if not hasattr(plotter,'_r_original_cluster_maps'):
        import copy
        plotter._r_original_cluster_maps={axis:copy.deepcopy(getattr(plotter,axis+'_cluster_map')) for axis in ['row','col']}
    for axis,ids,block in [('row',row_ids,data),('col',col_ids,data.T)]:
        choice=controls.get(axis+'_reorder')
        if isinstance(choice,pd.Series):weights[axis]=choice.reindex(pd.Index(ids).map(str))
        elif choice is True:weights[axis]=pd.Series(np.asarray(block.mean(axis=1)).ravel(),index=pd.Index(ids).map(str))
        if axis+'_km' not in controls:continue
        k=controls[axis+'_km']
        if k>len(ids):raise ValueError('km exceeds cleaned axis length')
        if plotter._visual_options.get(axis+'_linkage_input') is not None:raise ValueError('km conflicts with supplied linkage')
        labels=_vote(block,k,controls[axis+'_repeats'],plotter)
        series=pd.Series((labels+1).astype(str),index=pd.Index(ids).map(str))
        members[axis]=series.copy()
        previous=plotter._r_original_cluster_maps[axis]
        if previous is not None:
            from .object_ops import _cluster_groups
            groups=_cluster_groups(previous).reindex(series.index)
            if groups.isna().any():raise ValueError('km split identifiers must cover the cleaned axis')
            series=series+' / '+groups.astype(str)
        plotter._r_km_provenance[axis] = {
            'backend': 'sklearn.MiniBatchKMeans', 'device': 'cpu',
            'resolved_method': 'kmeans', 'n_clusters': int(k),
            'repeats': int(controls[axis+'_repeats']),
            'consensus': 'aligned_label_vote',
            'n_init': plotter.kmeans_n_init,
            'batch_size': plotter.kmeans_batch_size or 4096,
            'combined_with_external_labels': previous is not None,
        }
        setattr(plotter,axis+'_cluster_map',series)
        setattr(plotter,axis+'_split',series.nunique())
        plotter._explicit_splits=set(getattr(plotter,'_explicit_splits',()))|{axis}
    plotter._r_weights=weights;plotter._r_km_membership=members
    magnitude=controls.get('jitter',0.)
    if magnitude:
        values=data.toarray() if hasattr(data,'toarray') else np.asarray(data)
        return values.astype(float)+np.random.default_rng(plotter.random_state).uniform(0,magnitude,size=values.shape)
    return data


def reorder_tree(plotter,z,axis,ids):
    weights=getattr(plotter,'_r_weights',{}).get(axis)
    if weights is None:return z
    weights=weights.reindex(pd.Index(ids).map(str)).to_numpy(dtype=float)
    if len(weights)!=len(z)+1 or not np.isfinite(weights).all():raise ValueError('dendrogram weights no longer match source IDs')
    z=np.asarray(z,dtype=float).copy();n=len(weights);values=np.r_[weights,np.zeros(n-1)]
    for i,row in enumerate(z):
        a,b=map(int,row[:2])
        if values[a]>values[b]:z[i,:2]=[b,a]
        values[n+i]=(values[a]+values[b])/2
    return z


def transform_ids(plotter,row_map=None,column_map=None):
    controls=getattr(plotter,'_r_controls',{})
    for axis,mapping in [('row',row_map),('col',column_map)]:
        key=axis+'_reorder'
        if isinstance(controls.get(key),pd.Series):controls[key]=controls[key].rename(index=mapping or {})
        original=getattr(plotter,'_r_original_cluster_maps',{}).get(axis)
        if original is not None:
            from .object_ops import _cluster_groups
            plotter._r_original_cluster_maps[axis]=_cluster_groups(original).rename(index=mapping or {})

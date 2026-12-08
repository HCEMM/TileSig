import numpy as np
import pandas as pd
import pytest
from PIL import Image
import tilesig as ts


def data():return pd.DataFrame(np.random.default_rng(17).normal(size=(10,8)).astype('float32'),index=[f'g{i}' for i in range(10)],columns=[f'c{i}' for i in range(8)])
def opts():return dict(row_split=2,col_split=2,random_state=17,use_gpu=False,width_mm=40,dpi=80)


def test_prepared_matches_native_and_views_share_numeric_storage(tmp_path):
    frame=data();baseline=ts.Heatmap(frame,**opts());baseline.save(tmp_path/'baseline.png')
    prepared=ts.prepare_heatmap(frame,**opts());view=prepared.heatmap();view.save(tmp_path/'prepared.png')
    np.testing.assert_array_equal(baseline._matrix_sorted,view._matrix_sorted)
    np.testing.assert_array_equal(baseline._row_order,view._row_order)
    np.testing.assert_array_equal(np.asarray(Image.open(tmp_path/'baseline.png')),np.asarray(Image.open(tmp_path/'prepared.png')))
    other=prepared.heatmap(cmap='viridis',width_mm=50)
    assert np.shares_memory(view._matrix_sorted,other._matrix_sorted)
    frame.iloc[:]=999
    assert not np.any(view._matrix_sorted==999)
    with pytest.raises(ValueError):view._matrix_sorted[0,0]=999
    with pytest.raises((TypeError,AttributeError)):view.df.iloc[0,0]=999
    assert prepared.retained_bytes>0


def test_visual_views_no_refit_guard_scientific_changes_and_export(tmp_path,monkeypatch):
    prepared=ts.prepare_heatmap(data(),**opts())
    import tilesig.renderer as renderer
    monkeypatch.setattr(renderer,'_fast_linkage',lambda *a,**k:pytest.fail('refit'))
    p=prepared.heatmap(cmap='viridis',show_rownames=False)
    for fmt in ('png','pdf','svg'):p.save(tmp_path/f'view.{fmt}')
    for kw in [{'z_score':False},{'random_state':8},{'vmin':0},{'row_split':3},{'row_compression':2}]:
        with pytest.raises(ValueError):prepared.heatmap(**kw)
    with pytest.raises(ValueError):p.z_score=False
    if p.cfg is not None:
        p.cfg.z_score=False
        with pytest.raises(ValueError):p.save(tmp_path/'invalid.svg')
    ts.export_bundle(p,tmp_path/'view.zip',formats=('svg',),include_data=True)
    assert ts.verify_bundle(tmp_path/'view.zip')['integrity_verified']


def test_explicit_cache_hits_data_settings_invalidation_lifetime():
    frame=data();cache=ts.PreparationCache(max_bytes=10**8,max_entries=2)
    a=cache.prepare(frame,**opts())
    b=cache.prepare(frame,**opts(),cmap='viridis')
    assert a._prototype is b._prototype and cache.stats()['hits']==1
    assert b.heatmap().cmap=='viridis'
    changed=frame.copy();changed.iloc[0,0]+=1
    c=cache.prepare(changed,**opts());assert c is not a
    d=cache.prepare(frame,**(opts()|{'z_score':False}));assert d is not a
    assert cache.stats()['entries']==2 and cache.stats()['evictions']==1
    view=a.heatmap();cache.clear()
    assert cache.stats()['entries']==0
    assert view._matrix_sorted.shape==frame.shape


def test_cache_axes_budget_and_mutable_parameter_identity():
    frame=data();cache=ts.PreparationCache(max_bytes=1,max_entries=2)
    a=cache.prepare(frame,**opts());assert cache.stats()['entries']==0 and cache.stats()['oversize']==1
    cache=ts.PreparationCache(max_bytes=10**8,max_entries=3)
    a=cache.prepare(frame,**opts())
    b=cache.prepare(frame.rename(index={'g0':'other'}),**opts());assert a is not b
    cfg=ts.HeatmapConfig(row_split=2,col_split=2,use_gpu=False,random_state=17)
    a=cache.prepare(frame,config=cfg)
    cfg.z_score=False
    b=cache.prepare(frame,config=cfg);assert a is not b


@pytest.mark.parametrize('backend',['cpu','cpu_tiled'])
@pytest.mark.parametrize('method',['ward','kmeans','pca_kmeans'])
def test_native_methods_and_composition_match_without_refitting(backend,method,tmp_path):
    kw=opts()|{'render_backend':backend,'cluster_method':method,'cluster_dendrogram':False}
    a=ts.Heatmap(data(),**kw);a._compute_clustering()
    prepared=ts.prepare_heatmap(data(),**kw);b=prepared.heatmap()
    np.testing.assert_array_equal(np.asarray(a._matrix_sorted),np.asarray(b._matrix_sorted))
    np.testing.assert_array_equal(a._row_order,b._row_order)
    (b+prepared.heatmap(cmap='viridis')).save(tmp_path/'composed.svg')


def test_global_style_and_explicit_data_mutation_never_hit_old_result():
    cache=ts.PreparationCache(max_bytes=10**8)
    a=cache.prepare(data(),**opts())
    matrix=data();matrix.iloc[0,0]+=5
    b=cache.prepare(matrix,**opts());assert b._prototype is not a._prototype
    saved=ts.ht_opt()
    try:
        ts.ht_opt(cmap='viridis')
        c=cache.prepare(data(),**opts());assert c._prototype is a._prototype
        assert c.heatmap().cmap=='viridis'
        ts.ht_opt(style='legacy')
        d=cache.prepare(data(),**opts());assert d._prototype is not a._prototype
    finally:
        ts.ht_opt(RESET=True,**saved)


def test_metadata_mutation_guard_cfg_no_source_alias_and_clear_live_view(tmp_path):
    cfg=ts.HeatmapConfig(row_split=2,col_split=2,use_gpu=False,random_state=17,dpi=80,width_mm=40)
    frame=data();prepared=ts.prepare_heatmap(frame,config=cfg)
    cfg.z_score=False
    p=prepared.heatmap();assert p.z_score is True
    p.cfg.z_score=False
    with pytest.raises(ValueError):p.save(tmp_path/'changed.svg')
    p=prepared.heatmap();p._visual_options['row_split']=3
    with pytest.raises(ValueError):p.save(tmp_path/'changed2.svg')
    with pytest.raises(TypeError):ts.prepare_heatmap(ts.as_matrix_source(frame))
    with pytest.raises(ValueError):ts.prepare_heatmap(pd.DataFrame([['A','B']]))
    with pytest.raises(TypeError):ts.prepare_heatmap(frame,clustering_distance_rows=lambda a,b:0)


def test_lru_retention_budget_counts_shared_roots_once():
    cache=ts.PreparationCache(max_bytes=10**8,max_entries=2)
    a=cache.prepare(data(),**opts());b=cache.prepare(data()+1,**opts())
    assert cache.stats()['retained_bytes']==a.retained_bytes+b.retained_bytes
    hit=cache.prepare(data(),**opts());assert cache.stats()['hits']==1
    c=cache.prepare(data()+2,**opts());assert cache.stats()['evictions']==1
    assert cache.prepare(data(),**opts())._prototype is a._prototype
    view=hit.heatmap();cache.clear()
    assert view._matrix_sorted.shape==(10,8)

@pytest.mark.parametrize('extra,attribute,expected',[
    ({'width':45},'_appearance',45),({'show_row_dend':False},'row_dendro',False),
    ({'use_raster':False},'rasterized',False)])
def test_native_visual_alias_resolution(extra,attribute,expected):
    kw=opts();kw.pop('width_mm');kw.update(extra)
    view=ts.prepare_heatmap(data(),**kw).heatmap()
    value=getattr(view,attribute)
    assert (value.body_width_mm if attribute=='_appearance' else value)==expected


def test_explicit_none_preserves_global_precedence():
    saved=ts.ht_opt()
    try:
        ts.ht_opt(cmap='viridis')
        view=ts.prepare_heatmap(data(),**opts(),cmap=None).heatmap()
        assert view.cmap=='viridis'
    finally:ts.ht_opt(RESET=True,**saved)


@pytest.mark.parametrize('backend',['cpu','cpu_tiled'])
def test_shared_sparse_components_are_readonly(backend):
    prepared=ts.prepare_heatmap(data(),**opts(),use_sparse=True,render_backend=backend)
    a,b=prepared.heatmap(),prepared.heatmap()
    assert a._raw_numeric is b._raw_numeric
    for array in (a._raw_numeric.data,a._raw_numeric.indices,a._raw_numeric.indptr):
        with pytest.raises(ValueError):array[0]=7


@pytest.mark.parametrize('axis',['row','col'])
def test_inplace_public_cluster_map_change_is_detected(axis,tmp_path):
    frame=data();ids=frame.index if axis=='row' else frame.columns
    view=ts.prepare_heatmap(frame,**opts(),**{axis+'_cluster_map':pd.Series(np.arange(len(ids))%2,index=ids)}).heatmap()
    getattr(view,axis+'_cluster_map').iloc[:]=4
    with pytest.raises(ValueError):view.save(tmp_path/'invalid.svg')


def test_supplied_tree_config_included_in_numeric_budget():
    from scipy.cluster.hierarchy import linkage
    frame=pd.DataFrame(np.random.default_rng(1).normal(size=(64,2)).astype('float32'));z=linkage(frame)
    cfg=ts.HeatmapConfig(row_linkage_input=z,row_split=1,col_cluster=False,use_gpu=False)
    result=ts.prepare_heatmap(frame,config=cfg)
    # Independently enumerate known live arrays, including the distinct config copy.
    p=result._prototype;roots={}
    for array in (p._matrix_sorted,p._matrix_raw_sorted,p._raw_numeric,p.row_linkage,
                  p.cfg.row_linkage_input,p._visual_options['row_linkage_input']):
        array=np.asarray(array)
        while isinstance(array.base,np.ndarray):array=array.base
        roots[id(array)]=array
    assert result.retained_bytes>=sum(a.nbytes for a in roots.values())
    cache=ts.PreparationCache(max_bytes=sum(a.nbytes for a in roots.values())-1)
    cache.prepare(frame,config=cfg)
    assert cache.stats()['entries']==0


def test_annotation_template_snapshot_hit_invalidation_and_native_parity(tmp_path):
    frame=data();ann=ts.HeatmapAnnotation(df=pd.DataFrame({'group':['a','b']*4,'score':np.arange(8)},index=frame.columns))
    kw=opts()|{'top_annotation':ann}
    baseline=ts.Heatmap(frame,**kw);baseline.save(tmp_path/'native.png')
    cache=ts.PreparationCache(max_bytes=10**8)
    prepared=cache.prepare(frame,**kw);view=prepared.heatmap();view.save(tmp_path/'prepared.png')
    np.testing.assert_array_equal(np.asarray(Image.open(tmp_path/'native.png')),np.asarray(Image.open(tmp_path/'prepared.png')))
    assert cache.prepare(frame,**kw)._prototype is prepared._prototype
    ann[0].df.iloc[0,0]='changed'
    assert cache.prepare(frame,**kw)._prototype is not prepared._prototype
    assert prepared.heatmap().all_annotations[0].df.iloc[0,0]=='a'


def test_explicit_none_config_is_accepted():
    assert ts.PreparationCache().prepare(data(),config=None,**opts()).heatmap()._matrix_sorted is not None

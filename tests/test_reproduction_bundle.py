"""Reproduction metadata and native artifacts, preserving existing semantics."""
from pathlib import Path
from dataclasses import fields
import io,json,zipfile
import numpy as np
import pandas as pd
import pytest
from PIL import Image
import tilesig as ts


def frame():return pd.DataFrame([[0.,2,4],[2,4,6],[10,8,0]],index=list('abc'),columns=list('xyz'))


def files(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def read(payload,name):return json.loads(payload[name])


def test_native_bundle_metadata_defaults_palette_and_no_implicit_data(tmp_path):
    plot=ts.Heatmap(frame(),row_split=2,col_split=2,use_gpu=False,random_state=17,
                    width_mm=40,height_mm=30,dpi=80)
    path=ts.export_bundle(plot,tmp_path/'result.zip')
    assert path==tmp_path/'result.zip'
    payload=files(path);manifest=read(payload,'manifest.json')
    assert manifest['schema_version']==1 and manifest['data_included'] is False
    assert all(f'images/heatmap.{fmt}' in payload for fmt in ('png','pdf','svg'))
    assert not any(n.endswith('.npy') for n in payload)
    config=read(payload,'panels/0000/config.json')
    assert set(config['factory_defaults'])=={field.name for field in fields(ts.HeatmapConfig)}
    assert config['factory_defaults']['row_dend_node_gp'] is None
    assert config['factory_defaults']['column_dend_node_gp'] is None
    assert config['resolved']['random_state']==17
    assert config['resolved']['kmeans_n_init']==1
    order=read(payload,'panels/0000/order.json')
    assert order['row']['display_ids']==list(plot.row_names)
    assert order['row']['source_ids']==list('abc')
    palette=read(payload,'panels/0000/palette.json')
    np.testing.assert_array_equal(palette['lut_rgb'],plot._generate_lut().reshape(-1,3)[:,::-1])
    transforms=read(payload,'panels/0000/transforms.json')
    assert transforms['z_score']['ddof']==1 and transforms['z_score']['enabled'] is True
    assert read(payload,'versions.json')['packages']['numpy']==np.__version__
    resources=read(payload,'resources.json')
    assert set(resources['formats'])=={'png','pdf','svg'}
    assert resources['wall_seconds']>=0 and resources['cpu_seconds']>=0
    assert 'process lifetime' in resources['rss_scope']
    assert manifest['reproduction']['automatic_reconstruction'] is False
    assert ts.verify_bundle(path)['integrity_verified'] is True


def test_repeat_exports_do_not_refit_and_match_existing_save(tmp_path,monkeypatch):
    plot=ts.Heatmap(frame(),row_split=1,col_split=1,use_gpu=False,width_mm=40,dpi=80)
    plot.save(tmp_path/'original.png')
    import tilesig.renderer as renderer
    monkeypatch.setattr(renderer,'_fast_linkage',lambda *a,**k:pytest.fail('refit'))
    path=ts.export_bundle(plot,tmp_path/'result.zip',formats=('png','svg'))
    payload=files(path)
    np.testing.assert_array_equal(np.asarray(Image.open(tmp_path/'original.png')),np.asarray(Image.open(io.BytesIO(payload['images/heatmap.png']))))


def test_composed_actual_shared_order_and_compression_truth(tmp_path):
    a=ts.Heatmap(frame(),row_order=['c','a','b'],row_cluster=False,col_cluster=False,z_score=False,width_mm=40,dpi=80)
    b=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,z_score=False,width_mm=40,dpi=80)
    payload=files(ts.export_bundle(a+b,tmp_path/'combined.zip',formats=('svg',)))
    assert read(payload,'panels/0001/order.json')['row']['display_ids']==list('cab')
    assert read(payload,'panels/0001/order.json')['row']['display_source_positions']==[2,0,1]
    p=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,row_compression=2,width_mm=40,dpi=80)
    payload=files(ts.export_bundle(p,tmp_path/'compressed.zip',formats=('svg',)))
    row=read(payload,'panels/0000/order.json')['row']
    assert row['lossy'] is True and row['display_source_positions'] is None
    assert read(payload,'panels/0000/algorithms.json')['row']['available'] is False


def test_callbacks_and_annotations_are_explicitly_nonportable(tmp_path):
    def post(plot,sink,layout):pass
    a=ts.HeatmapAnnotation(known=pd.Series(list('ABC'),index=list('xyz')))
    p=ts.Heatmap(frame(),top_annotation=a,post_fun=post,row_cluster=False,col_cluster=False,width_mm=40,dpi=80)
    payload=files(ts.export_bundle(p,tmp_path/'callback.zip',formats=('svg',)))
    manifest=read(payload,'manifest.json')
    assert any('post_fun' in x for x in manifest['reproduction']['requirements'])
    assert any('annotation' in x for x in manifest['reproduction']['requirements'])
    assert 'pickle' not in payload
    config=read(payload,'panels/0000/config.json')
    assert config['runtime']['post_fun']['portable'] is False


def test_arguments_and_existing_destination_checked_before_preparation(tmp_path,monkeypatch):
    p=ts.Heatmap(frame())
    monkeypatch.setattr(p,'_compute_clustering',lambda:pytest.fail('preparation'))
    old=tmp_path/'old.zip';old.write_bytes(b'original')
    with pytest.raises(FileExistsError):ts.export_bundle(p,old)
    assert old.read_bytes()==b'original'
    for args in [{'formats':('jpg',)},{'formats':()},{'formats':('png','png')},{'include_data':'yes'}, {'max_metadata_bytes':0},{'source_metadata':{'bad':object()}}]:
        with pytest.raises((ValueError,TypeError)):ts.export_bundle(p,tmp_path/'bad.zip',**args)


def test_sparse_statistics_categorical_palette_and_bound_result(tmp_path):
    p=ts.Heatmap(pd.DataFrame(np.eye(5),index=list('abcde')),use_sparse=True,row_cluster=False,col_cluster=False,width_mm=30,dpi=60)
    result=ts.AlgorithmResult.from_order([4,3,2,1,0],list('abcde'),labels=[1,1,0,0,0],method='external partition')
    ts.bind_algorithm(p,'row',result)
    payload=files(ts.export_bundle(p,tmp_path/'sparse.zip',formats=('svg',)))
    assert read(payload,'panels/0000/transforms.json')['z_score']['ddof']==0
    alg=read(payload,'panels/0000/algorithms.json')['row']
    assert alg['ordered_ids']==list('edcba') and alg['method']=='external partition'
    p=ts.Heatmap(pd.DataFrame([['A','B'],['B','A']]),col={'A':'red','B':'blue'},width_mm=30,dpi=60)
    payload=files(ts.export_bundle(p,tmp_path/'categories.zip',formats=('svg',)))
    pal=read(payload,'panels/0000/palette.json')
    assert pal['categorical_labels'] is not None and pal['categorical_colors'] is not None


def test_complete_large_tree_metadata_not_silently_replaced_by_descriptor(tmp_path):
    from scipy.cluster.hierarchy import linkage
    n=1030;data=pd.DataFrame(np.arange(n,dtype=np.float32)[:,None],index=[str(i) for i in range(n)])
    z=linkage(data.to_numpy(),method='single')
    p=ts.Heatmap(data,row_cluster=False,col_cluster=False,row_dendro=False,z_score=False,width_mm=30,dpi=60)
    ts.bind_algorithm(p,'row',ts.AlgorithmResult.from_linkage(z,list(data.index)))
    payload=files(ts.export_bundle(p,tmp_path/'tree.zip',formats=('svg',)))
    saved=read(payload,'panels/0000/algorithms.json')['row']['linkage']
    assert isinstance(saved,list)
    np.testing.assert_array_equal(saved,z)


def test_fresh_bound_runner_runs_once_for_all_formats(tmp_path):
    calls=[];registry=ts.AlgorithmRegistry(builtins=False)
    def runner(inp,params):
        calls.append(inp.item_ids)
        return ts.AlgorithmResult.from_order([2,0,1],inp.item_ids,method='once')
    registry.register('once',runner)
    p=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,width_mm=30,dpi=60)
    ts.bind_algorithm(p,'row','once',registry=registry)
    payload=files(ts.export_bundle(p,tmp_path/'once.zip'))
    assert calls==[tuple('abc')]
    assert read(payload,'resources.json')['prepared_before_export'] is False


def test_legacy_actual_color_range_and_explicit_color_space(tmp_path):
    p=ts.ClusterMapPlotter(df=frame(),style='legacy',row_cluster=False,col_cluster=False,
                           symmetric=False,z_score=True,output_width=250)
    payload=files(ts.export_bundle(p,tmp_path/'legacy.zip',formats=('svg',)))
    assert read(payload,'panels/0000/palette.json')['display_range']==[-p._limit,p._limit]
    p=ts.Heatmap(frame(),color_space='RGB',row_cluster=False,col_cluster=False,width_mm=30,dpi=60)
    payload=files(ts.export_bundle(p,tmp_path/'rgb.zip',formats=('svg',)))
    assert read(payload,'panels/0000/config.json')['runtime']['color_space']=='RGB'


@pytest.mark.parametrize('axis',['row','col'])
def test_review_composition_display_labels_match_reference_not_component(axis,tmp_path):
    a=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,width_mm=30,dpi=60)
    b=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,width_mm=30,dpi=60)
    ids=list('abc') if axis=='row' else list('xyz')
    ts.bind_algorithm(a,axis,ts.AlgorithmResult.from_order([2,0,1],ids,labels=['A','A','B']))
    ts.bind_algorithm(b,axis,ts.AlgorithmResult.from_order([0,1,2],ids,labels=['X','Y','Y']))
    group=ts.HeatmapList(a,b,direction='horizontal' if axis=='row' else 'vertical')
    payload=files(ts.export_bundle(group,tmp_path/f'{axis}.zip',formats=('svg',)))
    saved=read(payload,'panels/0001/order.json')[axis]
    actual=getattr(group._composed_views[1],'_'+axis+'_cluster_labels').tolist()
    assert saved['labels']==actual==['B','A','A']
    assert read(payload,'panels/0001/algorithms.json')[axis]['labels']==['X','Y','Y']


def test_review_custom_binding_keeps_actual_inputs_and_callable_requirement(tmp_path):
    registry=ts.AlgorithmRegistry(builtins=False)
    def runner(inp,params):return ts.AlgorithmResult.from_order([2,0,1],inp.item_ids,method='custom')
    registry.register('registered_custom',runner)
    p=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,width_mm=30,dpi=60)
    ts.bind_algorithm(p,'row','registered_custom',registry=registry,parameters={'scientific_threshold':.123})
    payload=files(ts.export_bundle(p,tmp_path/'runner.zip',formats=('svg',)))
    algorithm=read(payload,'panels/0000/algorithms.json')['row']
    assert algorithm['parameters']=={}
    binding=algorithm['binding']
    assert binding['registered_name']=='registered_custom'
    assert binding['input_parameters']=={'scientific_threshold':.123}
    assert binding['runner']['portable'] is False
    assert any('runner' in r and 'callable' in r for r in read(payload,'manifest.json')['reproduction']['requirements'])

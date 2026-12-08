"""Explicit retained data, bounded IO, atomic publication and hostile archives."""
import io,json,zipfile
import numpy as np
import pandas as pd
import pytest
from scipy import sparse
import tilesig as ts
from test_reproduction_bundle import frame,files,read


@pytest.mark.parametrize('kind',['dense','sparse','source','deferred','dot'])
def test_optin_retained_payloads_ids_dtype_and_bounded_reads(kind,tmp_path,monkeypatch):
    data=frame();kwargs=dict(row_cluster=False,col_cluster=False,z_score=False,width_mm=40,dpi=80)
    if kind=='source':
        source=ts.as_matrix_source(data,block_bytes=64)
        p=ts.SourceHeatmap(source,**kwargs)
        from tilesig.source_render import _SourceArray
        monkeypatch.setattr(_SourceArray,'__array__',lambda *a,**k:pytest.fail('whole source conversion'))
    elif kind=='dot':p=ts.DotHeatmap(data,np.full(data.shape,.5),**kwargs)
    else:p=ts.Heatmap(data,use_sparse=kind=='sparse',render_backend='cpu_tiled' if kind=='deferred' else 'cpu',**kwargs)
    payload=files(ts.export_bundle(p,tmp_path/f'{kind}.zip',include_data=True,formats=('svg',)))
    raw=np.load(io.BytesIO(payload['panels/0000/data/retained_numeric.npy']),allow_pickle=False)
    display=np.load(io.BytesIO(payload['panels/0000/data/display_values.npy']),allow_pickle=False)
    np.testing.assert_array_equal(raw,data.to_numpy(dtype=np.float32))
    np.testing.assert_array_equal(display,np.clip(data.to_numpy(dtype=np.float32),p.vmin,p.vmax))
    assert display.dtype==np.float32
    if kind=='dot':
        sizes=np.load(io.BytesIO(payload['panels/0000/data/dot_sizes.npy']),allow_pickle=False)
        np.testing.assert_array_equal(sizes,.5)
    if kind=='source':assert source.max_read_cells<=2
    assert ts.verify_bundle(tmp_path/f'{kind}.zip')['data_included'] is True


def test_data_budget_before_reads_and_atomic_errors_keep_existing_archive(tmp_path,monkeypatch):
    source=ts.as_matrix_source(np.eye(6),block_bytes=64)
    p=ts.SourceHeatmap(source,row_cluster=False,col_cluster=False,z_score=False,width_mm=40,dpi=80)
    p._compute_clustering();source.read_calls=0
    with pytest.raises(MemoryError,match='max_data_bytes'):
        ts.export_bundle(p,tmp_path/'small.zip',include_data=True,max_data_bytes=1,formats=('svg',))
    assert source.read_calls==0 and not (tmp_path/'small.zip').exists()
    old=tmp_path/'old.zip';old.write_bytes(b'original')
    monkeypatch.setattr(p,'save',lambda *a,**k:(_ for _ in ()).throw(RuntimeError('render failed')))
    with pytest.raises(RuntimeError,match='render failed'):ts.export_bundle(p,old,overwrite=True,formats=('svg',))
    assert old.read_bytes()==b'original'
    assert not list(tmp_path.glob('.heatmap-bundle-*'))


def test_metadata_budget_and_no_data_keeps_source_passive(tmp_path,monkeypatch):
    p=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,width_mm=40,dpi=80)
    p._compute_clustering()
    with pytest.raises(MemoryError,match='max_metadata_bytes'):ts.export_bundle(p,tmp_path/'small.zip',max_metadata_bytes=10,formats=('svg',))
    assert not (tmp_path/'small.zip').exists()
    target=tmp_path/'valid.zip';ts.export_bundle(p,target,formats=('svg',))
    assert ts.verify_bundle(target)['integrity_verified']
    with pytest.raises(MemoryError,match='max_bytes'):ts.verify_bundle(target,max_bytes=1)
    with pytest.raises(MemoryError,match='max_members'):ts.verify_bundle(target,max_members=1)


@pytest.mark.parametrize('damage',['checksum','extra','missing','traversal','duplicate','schema','nan','symlink'])
def test_verifier_rejects_corrupt_or_unsafe_members(damage,tmp_path):
    p=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,width_mm=30,dpi=60)
    content=files(ts.export_bundle(p,tmp_path/'valid.zip',formats=('svg',)))
    if damage=='checksum':content['README.md']+=b'changed'
    if damage=='extra':content['extra.txt']=b'extra'
    if damage=='missing':del content['README.md']
    if damage=='traversal':content['../outside']=b'unsafe'
    if damage=='schema':
        m=read(content,'manifest.json');m['schema_version']=999;content['manifest.json']=json.dumps(m).encode()
    if damage=='nan':content['manifest.json']=b'{"schema_version":NaN}'
    bad=tmp_path/'bad.zip'
    with zipfile.ZipFile(bad,'w') as z:
        for name,value in content.items():z.writestr(name,value)
        if damage=='duplicate':z.writestr('README.md',b'duplicate')
        if damage=='symlink':
            info=zipfile.ZipInfo('link');info.create_system=3;info.external_attr=(0o120777<<16);z.writestr(info,b'/tmp/outside')
    with pytest.raises(ValueError):ts.verify_bundle(bad)


def test_unprepared_source_data_budget_precedes_any_read(tmp_path):
    source=ts.as_matrix_source(np.eye(8),block_bytes=64)
    p=ts.SourceHeatmap(source,row_cluster=False,col_cluster=False,z_score=False,width_mm=30,dpi=60)
    with pytest.raises(MemoryError,match='max_data_bytes'):ts.export_bundle(p,tmp_path/'no.zip',include_data=True,max_data_bytes=1)
    assert source.read_calls==0


def test_backed_h5ad_source_provenance_and_composed_data_ids(tmp_path):
    from test_single_cell_inputs import fixture_adata
    a,x,_=fixture_adata('csr');a.write_h5ad(tmp_path/'source.h5ad')
    with ts.H5Data(tmp_path/'source.h5ad',backed='r') as ds:
        source=ds.matrix_source(matrix='layer',layer='counts',block_bytes=128)
        p=ts.SourceHeatmap(source,row_cluster=False,col_cluster=False,z_score=False,width_mm=30,dpi=60)
        payload=files(ts.export_bundle(p,tmp_path/'backed.zip',include_data=True,formats=('svg',)))
        info=read(payload,'panels/0000/source.json')
        assert info['provenance']['matrix']=='layer' and info['provenance']['layer']=='counts'
        assert source.max_read_cells<=4
    a=ts.Heatmap(frame(),row_order=list('cab'),row_cluster=False,col_cluster=False,z_score=False,width_mm=30,dpi=60)
    b=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,z_score=False,width_mm=30,dpi=60)
    payload=files(ts.export_bundle(a+b,tmp_path/'composed.zip',include_data=True,formats=('svg',)))
    values=np.load(io.BytesIO(payload['panels/0001/data/display_values.npy']),allow_pickle=False)
    np.testing.assert_array_equal(values,frame().loc[list('cab')])


@pytest.mark.parametrize('damage',['boolean_schema','duplicate_json_keys','empty_path_segment'])
def test_verifier_strict_manifest_and_canonical_paths(damage,tmp_path):
    p=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,width_mm=30,dpi=60)
    content=files(ts.export_bundle(p,tmp_path/'valid.zip',formats=('svg',)))
    if damage=='boolean_schema':
        m=read(content,'manifest.json');m['schema_version']=True;content['manifest.json']=json.dumps(m).encode()
    if damage=='duplicate_json_keys':
        content['manifest.json']=content['manifest.json'].replace(b'"schema_version": 1',b'"schema_version": 1, "schema_version": 1')
    if damage=='empty_path_segment':
        value=content.pop('README.md');content['docs//README.md']=value
        m=read(content,'manifest.json');m['files']['docs//README.md']=m['files'].pop('README.md');content['manifest.json']=json.dumps(m).encode()
    path=tmp_path/'bad.zip'
    with zipfile.ZipFile(path,'w') as z:
        for name,value in content.items():z.writestr(name,value)
    with pytest.raises(ValueError):ts.verify_bundle(path)


@pytest.mark.parametrize('mixed',[False,True])
def test_review_composition_budget_rejected_before_prepared_source_gathers(tmp_path,mixed):
    sources=[ts.as_matrix_source(np.eye(3),block_bytes=64) for _ in range(2)]
    plots=[ts.SourceHeatmap(s,row_cluster=False,col_cluster=False,z_score=False,width_mm=30,dpi=60) for s in sources]
    plots[0]._compute_clustering()
    if not mixed:plots[1]._compute_clustering()
    for s in sources:s.read_calls=0
    limit=10000 if mixed else 1
    with pytest.raises(MemoryError,match='max_data_bytes'):
        ts.export_bundle(ts.HeatmapList(*plots),tmp_path/'budget.zip',include_data=True,max_data_bytes=limit,formats=('svg',))
    assert [s.read_calls for s in sources]==[0,0]


@pytest.mark.parametrize('manifest',[{'schema_version':1,'files':{}},'overflow'])
def test_review_verifier_requires_bundle_schema_and_finite_overflow(manifest,tmp_path):
    target=tmp_path/'bad.zip'
    if manifest=='overflow':
        content=files(ts.export_bundle(ts.Heatmap(frame(),row_cluster=False,col_cluster=False,width_mm=30,dpi=60),tmp_path/'valid.zip',formats=('svg',)))
        content['manifest.json']=content['manifest.json'].replace(b'"schema_version": 1',b'"extra": 1e999, "schema_version": 1')
    else:content={'manifest.json':json.dumps(manifest).encode()}
    with zipfile.ZipFile(target,'w') as z:
        for name,value in content.items():z.writestr(name,value)
    with pytest.raises(ValueError):ts.verify_bundle(target)

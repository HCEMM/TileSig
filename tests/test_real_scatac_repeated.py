"""Accuracy/safety gates for the standalone repeated real-data harness."""
import importlib.util,sys
from pathlib import Path
import numpy as np
import h5py
import pytest
ROOT=Path(__file__).resolve().parents[1]


def adapter():
    spec=importlib.util.spec_from_file_location('real_repeat_adapter',ROOT/'validation/real_scatac_repeated/adapter.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod


def test_streaming_means_include_zeros_duplicates_and_unequal_partitions(tmp_path):
    # Duplicate col1entries must add; implicit zeros count in denominators.
    path=tmp_path/'tiny.h5mu'
    with h5py.File(path,'w') as f:
        x=f.create_group('mod/atac_cbb/X');x.attrs['shape']=[3,7];x.attrs['encoding-type']='csr_matrix'
        x['indptr']=[0,3,4,5];x['indices']=[0,1,1,6,3];x['data']=np.array([1,2,3,7,4],np.float32)
    actual,stats=adapter().stream(path,rows=2,columns=3,chunk_rows=1)
    dense=np.array([[1,5,0,0,0,0,0],[0,0,0,0,0,0,7],[0,0,0,4,0,0,0]],np.float32)
    ce=np.arange(4)*7//3;re=np.arange(3)*3//2
    full=np.stack([dense[:,a:b].mean(axis=1) for a,b in zip(ce[:-1],ce[1:])],axis=1)
    expected=np.stack([full[a:b].mean(axis=0) for a,b in zip(re[:-1],re[1:])])
    np.testing.assert_allclose(actual,expected)
    assert stats['stored_sum']==17 and stats['source_shape']==[3,7]
    assert stats['read_seconds']>=0 and stats['aggregate_seconds']>=0


def test_adapter_rejects_expansion_or_invalid_sparse_columns(tmp_path):
    path=tmp_path/'bad.h5mu'
    with h5py.File(path,'w') as f:
        x=f.create_group('mod/atac_cbb/X');x.attrs['shape']=[2,3];x.attrs['encoding-type']='csr_matrix'
        x['indptr']=[0,1,1];x['indices']=[3];x['data']=[1.]
    with pytest.raises(ValueError,match='partition|expand|shape'):adapter().stream(path,rows=3,columns=3)
    with pytest.raises(ValueError,match='column|indices'):adapter().stream(path,rows=2,columns=3)


def test_peak_rss_does_not_include_sample_after_export_marker(tmp_path):
    spec=importlib.util.spec_from_file_location('real_repeat_sampling',ROOT/'validation/real_scatac_repeated/sampling.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    marker=tmp_path/'export.ready'
    ready,peak=mod.pre_export_peak(marker,None,0,64)
    assert ready is None and peak==64
    marker.write_text('{"unix_seconds": 123}')
    ready,peak=mod.pre_export_peak(marker,ready,peak,4096)
    assert ready['unix_seconds']==123 and peak==64

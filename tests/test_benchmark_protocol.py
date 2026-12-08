"""Benchmark reducers preserve full input values, including implicit zeros."""
import importlib.util
from pathlib import Path
import numpy as np
import pytest
from scipy import sparse

PATH=Path(__file__).resolve().parents[1]/'validation/benchmark_suite/protocol.py'
def module():
    s=importlib.util.spec_from_file_location('benchmark_protocol',PATH);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m


@pytest.mark.parametrize('profile',['raw','zscore','lognorm','lognorm_zscore'])
@pytest.mark.parametrize('storage',['dense','csr','csc'])
def test_aggregate_matches_independent_full_dense_transform(profile,storage):
    data=np.array([[0,1,0,3,0,2,0],[0,0,0,0,0,0,0],[1,2,3,4,5,6,7],[2,2,2,2,2,2,2]],dtype=np.float32)
    raw=data if storage=='dense' else getattr(sparse,storage+'_matrix')(data)
    x=data.astype(np.float64)
    if profile.startswith('lognorm'):
        sums=x.sum(axis=0);x=np.log1p(x*np.divide(10000.,sums,out=np.zeros_like(sums),where=sums!=0))
    if 'zscore' in profile:
        mu=x.mean(axis=1);sd=x.std(axis=1,ddof=1);sd[sd==0]=1;x=(x-mu[:,None])/sd[:,None]
    re=np.array([0,2,4]);ce=np.array([0,2,4,7])
    expected=np.array([[x[a:b,c:d].mean() for c,d in zip(ce[:-1],ce[1:])] for a,b in zip(re[:-1],re[1:])])
    result=module().aggregate(raw,profile,(2,3))
    np.testing.assert_allclose(result,expected,rtol=2e-5,atol=2e-6)


def test_source_aggregation_does_not_densify_sparse_input(monkeypatch):
    x=sparse.csr_matrix(([1.,3.],([0,9],[0,99999])),shape=(10,100000))
    monkeypatch.setattr(type(x),'toarray',lambda *a,**k:(_ for _ in ()).throw(AssertionError('full densification')))
    out=module().aggregate(x,'raw',(5,100))
    assert out.shape==(5,100)
    assert out.sum()*2000==pytest.approx(4.)


def test_zero_library_and_constant_row_are_defined():
    out=module().aggregate(sparse.csr_matrix((3,8)), 'lognorm_zscore',(3,8))
    np.testing.assert_array_equal(out,np.zeros((3,8)))

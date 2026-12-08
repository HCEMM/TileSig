"""P07: normalization queries measure retained source identities, not old counts."""
import numpy as np
import pandas as pd
import pytest
import tilesig as ts

@pytest.mark.parametrize('mode',['distinct','intersect','union'])
@pytest.mark.parametrize('transpose',[False,True])
def test_missing_sets_normalization_matches_extraction(mode,transpose):
    a=ts.make_comb_mat({'B':['b','c'],'A':['a','b']},mode=mode,set_on_rows=not transpose)
    b=ts.make_comb_mat({'C':['z'],'A':['z']},mode=mode,set_on_rows=not transpose)
    aa,bb=ts.normalize_comb_mat(a,b,full_comb_sets=True,complement_set=True)
    assert aa.set_names==bb.set_names==['A','B','C']
    for m in (aa,bb):
        for code,size in ts.comb_size(m).items():assert size==len(ts.extract_comb(m,code))
        assert ts.set_size(m).to_dict()=={name:int(m.membership[name].sum()) for name in m.set_names}
    assert aa.set_on_rows is (not transpose)

@pytest.mark.parametrize('mode',['distinct','intersect','union'])
def test_nonadditive_and_structural_zeros(mode):
    value=lambda ids: len(ids)**2+.25 if ids else 17.
    a=ts.make_comb_mat({'A':['x','y']},mode=mode,value_fun=value)
    b=ts.make_comb_mat({'B':['z']},mode=mode,value_fun=value)
    aa,bb=ts.normalize_comb_mat(a,b,full_comb_sets=True)
    for m in (aa,bb):
        for code,size in m.counts.items():
            ids=ts.extract_comb(m,code)
            assert size==(value(ids) if ids else 0)
    assert aa.counts['11']==(4.25 if mode=='union' else 0)


def test_normalizing_a_combination_subset_reintroduces_requested_source_queries():
    m=ts.make_comb_mat({'A':['a'],'B':['b']})[['10']]
    normalized=ts.normalize_comb_mat(m,full_comb_sets=True)
    assert normalized.counts['01']==1
    assert ts.extract_comb(normalized,'01')==['b']

@pytest.mark.parametrize('mode',['distinct','intersect','union'])
def test_unknown_complement_survives_alignment_and_copy(mode):
    a=ts.make_comb_mat({'A':['x']},mode=mode,complement_size=9)
    b=ts.make_comb_mat({'B':['y']},mode=mode)
    aa,_=ts.normalize_comb_mat(a,b,full_comb_sets=True,complement_set=True)
    assert ts.complement_size(aa.T)==9
    with pytest.raises(ValueError,match='unknown'):ts.extract_comb(aa,'00')
    with pytest.raises(ValueError,match='unknown'):aa.subset_sets(['A'])


def test_summary_equivalents_are_independent_and_include_unknown_identity():
    m=ts.make_comb_mat({'A':['a']},complement_size=3)
    info=ts.comb_summary(m)
    assert info['mode']=='distinct' and info['set_on_rows']
    assert info['complement_identities']=='unknown'
    info['set_names'].append('fake')
    assert m.set_names==['A']
    text=ts.format_comb_mat(m,max_combinations=1)
    assert 'unknown' in text and 'distinct' in text and '1 sets' in text
    assert str(m)==ts.format_comb_mat(m)

@pytest.mark.parametrize('weighted',[False,True])
@pytest.mark.parametrize('transpose',[False,True])
def test_omitted_unknown_complement_measure_can_be_restored(weighted,transpose):
    opts={'value_fun':lambda ids:len(ids)/2,'complement_size':9.25} if weighted else {'complement_size':9}
    m=ts.make_comb_mat({'A':['x']},set_on_rows=not transpose,**opts)
    subset=m[['1']]
    restored=ts.normalize_comb_mat(subset,complement_set=True)
    assert ts.complement_size(restored)==opts['complement_size']
    again=ts.normalize_comb_mat(restored,full_comb_sets=True)
    restored=ts.normalize_comb_mat(again,complement_set=True)
    assert ts.complement_size(restored)==opts['complement_size']
    with pytest.raises(ValueError,match='unknown'):ts.extract_comb(restored,'0')

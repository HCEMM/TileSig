import numpy as np
import pandas as pd
import pytest
from tilesig import make_comb_mat,comb_size,set_size,extract_comb,normalize_comb_mat,complement_size,UpSet

WEIGHTS={'a':.5,'b':1.25,'c':2.5,'d':4.75,'outside':3.5}
def total(items):return sum(WEIGHTS[item] for item in items)


@pytest.mark.parametrize('mode,expected',[
 ('distinct',{'11':1.25,'10':.5,'01':2.5}),
 ('intersect',{'11':1.25,'10':1.75,'01':3.75}),
 ('union',{'11':4.25,'10':1.75,'01':3.75})])
def test_custom_combination_value_fun_preserves_fractional_measure(mode,expected):
    m=make_comb_mat({'A':['a','b','b'],'B':['b','c']},mode=mode,value_fun=total)
    assert comb_size(m).to_dict()==expected
    assert set_size(m).to_dict()=={'A':1.75,'B':3.75}
    assert comb_size(m.T[['11']]).to_dict()=={'11':expected['11']}
    assert set_size(m.subset_sets(['A'])).to_dict()=={'A':1.75}
    assert comb_size(m.subset_sets(['A'])).to_dict()=={'1':1.75,'0':2.5}


def test_weighted_complement_normalization_filtering_and_upset(tmp_path):
    m=make_comb_mat({'A':['a','b'],'B':['b','c']},universal_set=['a','b','c','outside'],value_fun=total)
    assert complement_size(m)==3.5 and extract_comb(m,'00')==['outside']
    normalized=normalize_comb_mat(m,full_comb_sets=True,complement_set=True)
    pd.testing.assert_series_equal(set_size(normalized),set_size(m))
    assert complement_size(normalized)==3.5
    filtered=make_comb_mat({'A':['a','b'],'B':['b','c']},value_fun=total,min_set_size=2)
    assert list(set_size(filtered).index)==['B']
    h=UpSet(m,dpi=96);h.save(tmp_path/'weighted.pdf')
    assert 1.25 in h.combination_sizes and 3.5 in h.combination_sizes


@pytest.mark.parametrize('callback',[lambda x:float('nan'),lambda x:-1,lambda x:[1,2]])
def test_invalid_weight_functions_fail_clearly(callback):
    with pytest.raises(ValueError,match='value_fun'):make_comb_mat({'A':['a']},value_fun=callback)

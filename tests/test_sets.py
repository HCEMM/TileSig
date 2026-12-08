"""Hand-calculated finite-set examples; no reference implementation in expectations."""
import numpy as np
import pandas as pd
import pytest
from tilesig import sets as s

SETS = {'A': ['a','b','c','d'], 'B': ['b','c','e'], 'C': ['c','f'], 'Empty': []}

@pytest.mark.parametrize('mode,expected', [
    ('distinct', {'1110':['c'], '1100':['b'], '1000':['a','d'], '0100':['e'], '0010':['f']}),
    ('intersect', {'1110':['c'], '1100':['b','c'], '1010':['c'], '0110':['c'], '1000':['a','b','c','d'], '0100':['b','c','e'], '0010':['c','f']}),
])
def test_hand_calculated_membership(mode, expected):
    m = s.make_comb_mat(SETS, mode=mode)
    assert isinstance(m, s.CombinationMatrix)
    assert s.set_name(m) == list(SETS)
    assert s.set_size(m).to_dict() == {'A':4,'B':3,'C':2,'Empty':0}
    assert s.comb_size(m).to_dict() == {k:len(v) for k,v in expected.items()}
    for code, members in expected.items():
        assert s.extract_comb(m, code) == members
    assert s.comb_degree(m).to_dict() == {k:k.count('1') for k in expected}

def test_union_and_complement_and_absent_queries():
    m = s.make_comb_mat({'A':['a','b'], 'B':['b','c']}, mode='union', universal_set=['a','b','c','z'])
    assert s.comb_size(m).to_dict() == {'11':3,'10':2,'01':2,'00':1}
    assert s.extract_comb(m,'11') == ['a','b','c']
    assert s.extract_comb(m,'00') == ['z']
    assert s.comb_name(m, readable=True)[:3] == ['A|B','A','B']
    distinct = s.make_comb_mat({'A':[1], 'B':[]})
    assert s.extract_comb(distinct, '11') == []
    with pytest.raises(ValueError): s.extract_comb(distinct, 'xyz')

def test_subset_transpose_and_set_recompute():
    m = s.make_comb_mat(SETS)
    sub = m[['1100','1000']]
    assert s.comb_name(sub) == ['1100','1000']
    assert s.comb_size(sub).tolist() == [1,2]
    assert np.array_equal(m.T.matrix, m.matrix.T)
    assert s.comb_size(m.T).equals(s.comb_size(m))
    assert s.comb_name(m.T[['1000']]) == ['1000']
    collapsed = m.subset_sets(['A','B'])
    assert s.comb_size(collapsed).to_dict() == {'11':2,'10':2,'01':1,'00':1}
    assert s.extract_comb(collapsed,'11') == ['b','c']
    assert np.array_equal(s.order_comb_mat(m), np.arange(5))
    assert s.order_comb_mat(m, on='set').tolist() == [0,1,2,3]

def test_matrix_list_conversion_filters_and_validation():
    frame = s.list_to_matrix({'Z':['b','a','a'], 'X':['b']}, universal_set=['b','a','c'])
    assert frame.index.tolist() == ['a','b','c']
    assert frame.values.tolist() == [[1,0],[1,1],[0,0]]
    assert s.matrix_to_list(frame) == {'Z':['a','b'], 'X':['b']}
    frame['description'] = ['x','y','z']
    m = s.make_comb_mat(frame, top_n_sets=1)
    assert s.set_name(m) == ['Z']
    assert s.comb_size(m).to_dict() == {'1':2,'0':1}
    with pytest.raises(ValueError): s.make_comb_mat({'A':[1]}, mode='bogus')
    with pytest.raises(ValueError): s.make_comb_mat(np.array([[2,3]]))
    empty = s.make_comb_mat({'A':[], 'B':[]})
    assert empty.shape == (2,0)
    assert s.full_comb_code(2, complement=True) == ['11','10','01','00']

def test_normalize_aligns_new_sets_and_fills_zero_combinations():
    a = s.make_comb_mat({'B':['b'], 'A':['a','b']})
    b = s.make_comb_mat({'C':['c'], 'A':['a']})
    aa, bb = s.normalize_comb_mat(a,b,full_comb_sets=True,complement_set=True)
    assert s.set_name(aa) == s.set_name(bb) == ['A','B','C']
    assert s.comb_name(aa) == s.full_comb_code(3, complement=True)
    assert s.comb_size(aa)['110'] == 1
    assert s.comb_size(bb)['001'] == 1
    assert s.comb_size(aa)['111'] == 0
    with pytest.raises(ValueError): s.normalize_comb_mat(a,b.T)

def test_union_includes_nonempty_unions_with_empty_selected_sets():
    m = s.make_comb_mat(SETS,mode='union')
    assert s.comb_size(m).to_dict() == {'1111':6,'1110':6,'1101':5,'1011':5,'0111':4,'1100':5,'1010':5,'1001':4,'0110':4,'0101':3,'0011':2,'1000':4,'0100':3,'0010':2}
    assert s.extract_comb(m,'1001') == ['a','b','c','d']


def test_complement_count_without_identities_does_not_invent_members():
    m = s.make_comb_mat({'A':['a']},complement_size=4)
    assert s.complement_size(m) == 4
    with pytest.raises(ValueError,match='identities'): s.extract_comb(m,'0')
    assert s.comb_size(m,degree=[0]).to_dict() == {'0':4}
    assert s.comb_name(s.make_comb_mat(np.array([[1],[0]])),readable=True) == ['0','(!0)']

def test_unknown_complement_survives_selection_but_cannot_be_recomputed():
    m = s.make_comb_mat({'A':['a'],'B':[]},complement_size=4)
    assert s.complement_size(m[['00']].T) == 4
    with pytest.raises(ValueError,match='unknown'): m.subset_sets(['A'])
    with pytest.raises(ValueError,match='unique'):
        s.make_comb_mat(pd.DataFrame([[1,0]],columns=['A','A']))
    with pytest.raises(ValueError,match='two-dimensional'):
        s.make_comb_mat([1,0,1])
def test_distinct_many_codes_does_not_reconvert_full_matrix_per_code(monkeypatch):
    """Count real DataFrame conversions: accidental full rescans are quadratic."""
    import pandas as pd
    import numpy as np
    from tilesig.sets import make_comb_mat
    n=1024
    data=pd.DataFrame(((np.arange(1,n+1)[:,None] >> np.arange(11)) & 1).astype(np.int8))
    calls=[]
    original=pd.DataFrame.to_numpy
    def measured(self,*args,**kwargs):
        calls.append(self.shape)
        return original(self,*args,**kwargs)
    monkeypatch.setattr(pd.DataFrame,'to_numpy',measured)
    m=make_comb_mat(data,mode='distinct')
    assert len(m.counts)==n
    assert m.counts.sum()==n
    assert len(calls)<=5, 'distinct counting must group once, not convert the full source for every code'

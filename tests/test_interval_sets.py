import numpy as np
import pandas as pd
import pytest
from tilesig import make_comb_mat,comb_size,set_size,extract_comb,complement_size,normalize_comb_mat,UpSet


def ranges(rows):return pd.DataFrame(rows,columns=['chrom','start','end'])
A=ranges([('chr1',0,10),('chr1',5,15),('chr2',0,5)])
B=ranges([('chr1',8,20),('chr2',3,8)])
UNIVERSE=ranges([('chr1',0,25),('chr2',0,10)])


@pytest.mark.parametrize('mode,expected',[
 ('distinct',{'11':9,'10':11,'01':8}),
 ('intersect',{'11':9,'10':20,'01':17}),
 ('union',{'11':28,'10':20,'01':17})])
def test_interval_combinations_measure_covered_bases_without_double_counting(mode,expected):
    m=make_comb_mat({'A':A,'B':B},intervals=True,mode=mode)
    assert comb_size(m).to_dict()==expected
    assert set_size(m).to_dict()=={'A':20,'B':17}
    expected_rows=[('chr1',8,15),('chr2',3,5)] if mode!='union' else [('chr1',0,20),('chr2',0,8)]
    pd.testing.assert_frame_equal(extract_comb(m,'11'),ranges(expected_rows))
    assert list(extract_comb(m.T[['11']],'11').columns)==['chrom','start','end']


def test_interval_universe_complement_subsets_and_normalization():
    m=make_comb_mat({'A':A,'B':B},intervals=True,universal_set=UNIVERSE)
    assert complement_size(m)==7
    pd.testing.assert_frame_equal(extract_comb(m,'00'),ranges([('chr1',20,25),('chr2',8,10)]))
    sub=m.subset_sets(['A'])
    assert comb_size(sub).to_dict()=={'1':20,'0':15}
    pd.testing.assert_frame_equal(extract_comb(sub,'1'),ranges([('chr1',0,15),('chr2',0,5)]))
    normalized=normalize_comb_mat(m,full_comb_sets=True,complement_set=True)
    pd.testing.assert_frame_equal(extract_comb(normalized,'11'),extract_comb(m,'11'))
    clipped=make_comb_mat({'A':A,'B':B},intervals=True,universal_set=ranges([('chr1',5,18)]))
    assert comb_size(clipped).to_dict()=={'11':7,'10':3,'01':3,'00':0}


def test_interval_custom_measure_and_upset_exports(tmp_path):
    m=make_comb_mat({'A':A,'B':B},intervals=True,value_fun=lambda frame:sum(frame.end-frame.start)/2)
    assert comb_size(m)['11']==4.5 and set_size(m)['A']==10
    h=UpSet(m,dpi=96);h.save(tmp_path/'interval-upset.pdf');h.save(tmp_path/'interval-upset.png')
    assert 4.5 in h.combination_sizes
    pd.testing.assert_frame_equal(A,ranges([('chr1',0,10),('chr1',5,15),('chr2',0,5)]))


def test_interval_scaling_uses_endpoints_not_base_positions():
    m=make_comb_mat({'A':ranges([('chr1',0,1_000_000_000)]),'B':ranges([('chr1',500_000_000,2_000_000_000)])},intervals=True)
    assert len(m.membership)==3
    assert comb_size(m).to_dict()=={'11':500_000_000,'10':500_000_000,'01':1_000_000_000}


@pytest.mark.parametrize('rows',[[('chr1',-1,5)],[('chr1',8,2)],[('chr1',.5,2)],[('chr1',0,np.nan)]])
def test_invalid_interval_coordinates_fail_clearly(rows):
    with pytest.raises(ValueError,match='coordinate'):make_comb_mat({'A':ranges(rows)},intervals=True)


def test_empty_intervals_and_touching_endpoints_do_not_overlap():
    m=make_comb_mat({'A':ranges([('chr1',0,5),('chr1',3,3)]),'B':ranges([('chr1',5,10)])},intervals=True)
    assert comb_size(m).to_dict()=={'10':5,'01':5}
    pd.testing.assert_frame_equal(extract_comb(m,'11'),ranges([]).astype({'chrom':str,'start':'int64','end':'int64'}))


def test_interval_measures_match_local_r_reduced_range_fixtures():
    from pathlib import Path
    fixtures=pd.read_csv(Path(__file__).resolve().parents[1]/'validation/r-set-measures.tsv',sep='\t',dtype={'code':str})
    for mode in ('distinct','intersect','union'):
        for case,fun in [('interval_reduced',None),('interval_half_width',lambda f:sum(f.end-f.start)/2)]:
            reference=fixtures[(fixtures['case']==case)&(fixtures['mode']==mode)]
            expected=dict(zip(reference.code,reference.value))
            actual=make_comb_mat({'A':A,'B':B},intervals=True,mode=mode,value_fun=fun)
            assert comb_size(actual).to_dict()==expected


def test_interval_segmentation_has_explicit_allocation_budgets():
    from tilesig import make_interval_comb_mat
    with pytest.raises(ValueError,match='budget'):make_interval_comb_mat({'A':A,'B':B},max_segments=1)
    with pytest.raises(ValueError,match='budget'):make_interval_comb_mat({'A':A,'B':B},max_membership_bytes=1)


def test_empty_interval_sets_and_int64_overflow_are_explicit():
    m=make_comb_mat({'A':ranges([]),'B':ranges([])},intervals=True)
    assert m.shape==(2,0) and set_size(m).to_dict()=={'A':0,'B':0}
    universe=make_comb_mat({'A':ranges([])},intervals=True,universal_set=ranges([('chr1',0,10)]))
    assert comb_size(universe).to_dict()=={'0':10}
    for value in [float(2**63),2**63]:
        with pytest.raises(ValueError,match='coordinate'):
            make_comb_mat({'A':ranges([('chr1',0,value)])},intervals=True)


def test_nullable_integer_interval_columns_preserve_exact_coordinates():
    frame=pd.DataFrame({'chrom':['chr1'],'start':pd.Series([2**53+1],dtype='Int64'),
                        'end':pd.Series([2**53+4],dtype='Int64')})
    m=make_comb_mat({'A':frame},intervals=True)
    assert comb_size(m).to_dict()=={'1':3}
    assert int(extract_comb(m,'1').iloc[0]['start'])==2**53+1

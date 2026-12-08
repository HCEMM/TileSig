import numpy as np
import pandas as pd
import pytest
from tilesig import helpers as h

def test_pairwise_indexing_uses_zero_based_pairs_and_broadcasting():
    a = np.arange(12).reshape(3,4)
    assert h.pindex(a,[0,2],[3,1]).tolist() == [3,9]
    assert h.pindex(a,1,[0,2]).tolist() == [4,6]
    b = np.stack([a,a+100],axis=2)
    assert h.pindex(b,[0,2],[3,1]).tolist() == [[3,103],[9,109]]
    with pytest.raises(ValueError): h.pindex(a,[0,1],[1,2,3])
    with pytest.raises(IndexError): h.pindex(a,[-1],[0])

def test_distances_matrix_and_custom_variable_length_sets():
    expected = [[0,5,4],[5,0,3],[4,3,0]]
    assert np.allclose(h.dist2([[0,0],[3,4],[0,4]]),expected)
    assert np.allclose(h.dist2([[0,0],[3,4],[0,4]],condensed=True),[5,4,3])
    assert h.dist2([{1,2},{2,3,4}],lambda a,b:len(a^b))[0,1] == 3
    with pytest.raises(ValueError): h.dist2([[1,2]])

def test_subsets_and_restore_cartesian_matrix():
    a = np.arange(9).reshape(3,3)
    assert h.subset_matrix_by_row(a,1).shape == (1,3)
    assert h.subset_vector([1,2,3],[2,0]).tolist() == [3,1]
    # Input cells: bottom right, top left, top right, bottom left.
    assert h.restore_matrix([1,0,1,0],[1,0,0,1],[.8,.2,.8,.2],[.2,.8,.8,.2]).tolist() == [[1,2],[3,0]]
    with pytest.raises(ValueError): h.restore_matrix([0,0],[0,0],[.2,.2],[.8,.8])

def test_explicit_zero_based_half_open_bins_and_overlap_aggregation():
    windows = h.bin_genome({'chr1':10,'chr2':3},bin_size=4)
    assert windows.values.tolist() == [['chr1',0,4],['chr1',4,8],['chr1',8,10],['chr2',0,3]]
    signals = pd.DataFrame([['chr1',0,2],['chr1',1,4],['chr1',4,5]],columns=['chrom','start','end'])
    weighted = h.normalize_genomic_signals_to_bins(signals,[2,4,8],window=windows)
    assert np.allclose(weighted.iloc[:2,0],[3.2,8])
    assert np.isnan(weighted.iloc[2,0])
    absolute = h.normalize_genomic_signals_to_bins(signals,[2,4,8],window=windows,method='absolute')
    assert absolute.iloc[:2,0].tolist() == [3,8]
    zero = h.normalize_genomic_signals_to_bins(signals,[2,4,8],window=windows,method='w0',empty_value=0)
    assert zero.iloc[:2,0].tolist() == [3.2,2]
    assert h.normalize_genomic_signals_to_bins(signals,window=windows).iloc[:,0].tolist() == [True,True,False,False]
    assert h.normalize_genomic_signals_to_bins(signals,['gain','loss','gain'],window=windows).iloc[:2,0].tolist() == ['loss','gain']
    # Interval touching the bin's right edge is excluded; 1-based closed is opt-in.
    single = pd.DataFrame([['chr1',4,4]],columns=['chrom','start','end'])
    with pytest.raises(ValueError): h.normalize_genomic_signals_to_bins(single,window=windows)
    one = pd.DataFrame([['chr1',4,4]],columns=['chrom','start','end'])
    assert h.normalize_genomic_signals_to_bins(one,window=windows,coordinates='one_based_closed').iloc[:,0].tolist() == [True,False,False,False]
    with pytest.raises(ValueError): h.bin_genome('hg19',bin_size=100)

def test_dataframe_distances_and_multicolumn_interval_values():
    assert np.allclose(h.dist2(pd.DataFrame([[0,0],[3,4]])),[[0,5],[5,0]])
    windows = h.bin_genome({'chr1':8},bin_size=4)
    source = pd.DataFrame({'chrom':['chr1','chr1'],'start':[0,2],'end':[2,4], 'v':[2.,6.],'w':[10.,20.]})
    out = h.normalize_genomic_signals_to_bins(source,value_column=['v','w'],window=windows)
    assert out.columns.tolist() == ['v','w']
    assert out.iloc[0].tolist() == [4,15]
    assert out.iloc[1].isna().all()
    custom = h.normalize_genomic_signals_to_bins(source,[2,6],window=windows,method=lambda values,widths,total:values.max(axis=0))
    assert custom.iloc[0,0] == 6


def test_invalid_distance_and_interval_shapes_are_reported():
    with pytest.raises(ValueError): h.dist2([[0],[1]],lambda a,b:float('nan'))
    with pytest.raises(ValueError): h.normalize_genomic_signals_to_bins([['chr1',0,1]],[1,2],window=h.bin_genome({'chr1':4},bin_size=4))
    with pytest.raises(ValueError): h.normalize_genomic_signals_to_bins([['chr1',0,1]],['x'],method='bogus',window=h.bin_genome({'chr1':4},bin_size=4))

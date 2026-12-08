import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def ranges(chrom,starts,ends,strands=None):
    d=pd.DataFrame({'chrom':chrom,'start':starts,'end':ends})
    if strands is not None:d['strand']=strands
    return d


def test_closed_single_base_and_touching_endpoints():
    a=ranges(['chr1'],[1],[1]);b=ranges(['chr1'],[2],[3])
    m=ts.make_interval_comb_mat({'A':a,'B':b},coordinates='one_based_closed')
    assert m.counts.to_dict()=={'10':1,'01':2}
    assert ts.extract_comb(m,'10').to_dict('records')==[{'chrom':'chr1','start':0,'end':1}]


def test_conversion_round_trip_precision_and_metadata():
    n=2**53+3
    a=ranges(['chr2','chr1'],pd.Series([n,1],dtype='Int64'),pd.Series([n+1,2],dtype='Int64'))
    out=ts.convert_intervals(a,coordinates='one_based_closed',assembly='test',chrom_order=['chr2','chr1'])
    assert out.start.tolist()==[n-1,0] and out.attrs['assembly']=='test'
    back=ts.convert_intervals(out,output_coordinates='one_based_closed')
    assert back.start.tolist()==[n,1]
    assert a.start.tolist()==[n,1]

@pytest.mark.parametrize('bad',[np.nan,np.inf,-1,1.5,2**63])
def test_helper_coordinate_validation_prevents_overflow(bad):
    source=ranges(['chr1'],[bad],[bad])
    with pytest.raises(ValueError):ts.normalize_genomic_signals_to_bins(source,window=ranges(['chr1'],[0],[2]))


def test_strand_lanes_extract_subset_normalize_and_upset():
    a=ranges(['chr1','chr1'],[0,0],[5,5],['+','-'])
    b=ranges(['chr1'],[0],[5],['+'])
    m=ts.make_interval_comb_mat({'A':a,'B':b},strand_policy='separate',assembly='toy')
    assert m.counts.to_dict()=={'11':5,'10':5}
    assert ts.extract_comb(m,'10').strand.tolist()==['-']
    reduced=m.subset_sets(['A']);assert reduced.counts['1']==10
    norm=ts.normalize_comb_mat(m.T,full_comb_sets=True)
    assert ts.extract_comb(norm,'11').attrs['assembly']=='toy'
    assert ts.extract_comb(norm,'11').strand.tolist()==['+']
    plot=ts.UpSet(norm,z_score=None,row_cluster=False,col_cluster=False)
    assert sorted(plot.combination_sizes)==[0,5,5]
    ignored=ts.make_interval_comb_mat({'A':a,'B':b})
    assert ignored.counts.to_dict()=={'11':5}


def test_wildcard_is_literal_in_separate_policy():
    a=ranges(['chr1'],[0],[2],['*']);b=ranges(['chr1'],[0],[2],['+'])
    assert ts.make_interval_comb_mat({'A':a,'B':b},strand_policy='separate').counts.to_dict()=={'10':2,'01':2}


def test_no_chromosome_ranges_and_nonadditive_interval_callbacks():
    a=pd.DataFrame({'start':[1,5],'end':[3,6]})
    m=ts.make_interval_comb_mat({'A':a},coordinates='one_based_closed',value_fun=lambda x:len(x)**2/2)
    assert ts.extract_comb(m,'1').chrom.tolist()==['__ranges__','__ranges__']
    assert m.counts['1']==2
    b=ts.make_interval_comb_mat({'B':a},coordinates='one_based_closed',value_fun=lambda x:len(x)**2/2,mode='union')
    aa,bb=ts.normalize_comb_mat(ts.make_interval_comb_mat({'A':a},coordinates='one_based_closed',value_fun=lambda x:len(x)**2/2,mode='union'),b,full_comb_sets=True)
    assert aa.counts['11']==bb.counts['11']==2


def test_chromosome_order_and_assembly_are_preserved_not_guessed():
    a=ranges(['chr1','chr2'],[0,0],[4,4])
    a.attrs['assembly']='toy'
    m=ts.make_interval_comb_mat({'A':a},chrom_order=['chr2','chr1'],assembly='toy')
    for obj in (m,m.T,m.subset_sets(['A']),ts.normalize_comb_mat(m,full_comb_sets=True)):
        out=ts.extract_comb(obj,'1');assert out.chrom.tolist()==['chr2','chr1']
        assert out.attrs['assembly']=='toy'
    with pytest.raises(ValueError,match='assembly'):ts.make_interval_comb_mat({'A':a},assembly='other')
    with pytest.raises(ValueError,match='chrom_order'):ts.make_interval_comb_mat({'A':a},chrom_order=['chr1'])


def test_signal_windows_coordinates_strand_and_assembly():
    a=ranges(['chr1','chr1'],[1,1],[2,2],['+','-']);a['v']=[2.,10.]
    win=ranges(['chr1','chr1'],[1,1],[2,2],['+','-'])
    out=ts.normalize_genomic_signals_to_bins(a,value_column='v',window=win,coordinates='one_based_closed',window_coordinates='one_based_closed',strand_policy='separate',assembly='toy')
    assert out.iloc[:,0].tolist()==[2.,10.]
    assert out.index.tolist()==['chr1:0-2:+','chr1:0-2:-']
    assert out.attrs['assembly']=='toy'
    win.attrs['assembly']='wrong'
    with pytest.raises(ValueError,match='assembly'):ts.normalize_genomic_signals_to_bins(a,window=win,assembly='toy')


def test_explicit_genome_bins_closed_output_and_order():
    out=ts.bin_genome({'chr1':3,'chr2':2},bin_size=2,chrom_order=['chr2','chr1'],assembly='toy',coordinates='one_based_closed')
    assert out.to_dict('records')==[{'chrom':'chr2','start':1,'end':2},{'chrom':'chr1','start':1,'end':2},{'chrom':'chr1','start':3,'end':3}]
    assert out.attrs['coordinates']=='one_based_closed'
    with pytest.raises(ValueError,match='assembly'):ts.convert_intervals(out,coordinates='one_based_closed',assembly='other')


def test_genomic_coverage_counts_union_bases_and_clipped_terminal_bins():
    windows = ts.bin_genome({'chrR': 12, 'chrS': 3}, bin_size=5, assembly='toy')
    source = ranges(['chrR'] * 4, [0, 2, 6, 11], [4, 7, 8, 12])
    coverage = ts.normalize_genomic_signals_to_bins(source, window=windows, method='coverage')
    assert coverage.index.tolist() == ['chrR:0-5', 'chrR:5-10', 'chrR:10-12', 'chrS:0-3']
    np.testing.assert_allclose(coverage['coverage'], [1, .6, .5, 0])
    assert coverage.attrs['assembly'] == 'toy'
    assert ts.normalize_genomic_signals_to_bins(source, window=windows)[0].tolist() == [True, True, True, False]
    with pytest.raises(ValueError, match='coverage'):
        ts.normalize_genomic_signals_to_bins(source, [1, 2, 3, 4], window=windows, method='coverage')


def test_genomic_coverage_respects_closed_endpoints_and_strand_lanes():
    source = ranges(['chrR'] * 2, [1, 2], [1, 4], ['+', '-'])
    windows = ranges(['chrR'] * 3, [1] * 3, [4] * 3, ['-', '+', '*'])
    result = ts.normalize_genomic_signals_to_bins(
        source, window=windows, method='coverage', strand_policy='separate',
        coordinates='one_based_closed', window_coordinates='one_based_closed',
    )
    np.testing.assert_allclose(result['coverage'], [.75, .25, 0])
    assert result.index.tolist() == ['chrR:0-4:-', 'chrR:0-4:+', 'chrR:0-4:*']


@pytest.mark.parametrize('policy',['bad',None])
def test_invalid_strand_policy_fails(policy):
    with pytest.raises(ValueError,match='strand_policy'):ts.make_interval_comb_mat({'A':ranges(['chr1'],[0],[1])},strand_policy=policy)


def test_interval_wrapper_accepts_explicit_policies_and_metadata_summary_is_independent():
    a=ranges(['chr1'],[1],[1],['+'])
    m=ts.make_comb_mat({'A':a},intervals=True,coordinates='one_based_closed',strand_policy='separate',chrom_order=['chr1'],assembly='toy')
    assert ts.extract_comb(m,'1').end.tolist()==[1]
    info=ts.comb_summary(m);info['interval_policy']['chrom_order'].append('fake')
    assert ts.extract_comb(m,'1').attrs['chrom_order']==['chr1']
    with pytest.raises(ValueError,match='intervals'):ts.make_comb_mat({'A':['a']},coordinates='one_based_closed')

@pytest.mark.parametrize('function',['sets','signals'])
def test_no_implicit_mixing_of_named_and_unnamed_ranges(function):
    a=pd.DataFrame({'start':[0],'end':[2]});b=ranges(['chr1'],[0],[2])
    with pytest.raises(ValueError,match='mix'):
        if function=='sets':ts.make_interval_comb_mat({'A':a,'B':b})
        else:ts.normalize_genomic_signals_to_bins(a,window=b)


def test_interval_summary_nested_policy_is_independent():
    m=ts.make_interval_comb_mat({'A':ranges(['chr1'],[0],[2])},chrom_order=['chr1'])
    ts.comb_summary(m)['interval_policy']['chrom_order'].append('fake')
    assert ts.extract_comb(m,'1').attrs['chrom_order']==['chr1']

@pytest.mark.parametrize('mode',['distinct','intersect','union'])
def test_stranded_universe_and_normalization_match_independent_base_sets(mode):
    # A deliberately tiny per-base oracle verifies the endpoint-sweep algebra.
    a=ranges(['chr2','chr1','chr1'],[0,0,3],[4,4,6],['+','-','-'])
    b=ranges(['chr1','chr2'],[2,2],[5,5],['-','+'])
    universe=ranges(['chr1','chr2'],[1,1],[7,6],['-','+'])
    def bases(frame):
        return {(r.chrom,r.strand,p) for r in frame.itertuples() for p in range(r.start,r.end)}
    u=bases(universe);sets=[bases(a)&u,bases(b)&u]
    m=ts.make_interval_comb_mat({'A':a,'B':b},mode=mode,universal_set=universe,strand_policy='separate',chrom_order=['chr2','chr1'])
    m=ts.normalize_comb_mat(m.T,full_comb_sets=True,complement_set=True)
    for code,count in m.counts.items():
        if code=='00':expected=u-set.union(*sets)
        elif mode=='distinct':expected={x for x in u if ''.join(str(int(x in s)) for s in sets)==code}
        else:
            selected=[s for s,bit in zip(sets,code) if bit=='1']
            expected=set.intersection(*selected) if mode=='intersect' else set.union(*selected)
        assert bases(ts.extract_comb(m,code))==expected
        assert count==len(expected)
    assert ts.set_size(m).tolist()==[len(s) for s in sets]
    sub=m.subset_sets(['A']);assert sub.counts['1']==len(sets[0])
    assert sub.counts['0']==len(u-sets[0])


def test_mixed_numeric_strings_preserve_exact_large_coordinates():
    frame=pd.DataFrame({'start':['9007199254740995','0.0'],'end':['9007199254740996','1.0']})
    out=ts.convert_intervals(frame)
    assert out.start.tolist()==[9007199254740995,0]
    assert (out.end-out.start).tolist()==[1,1]
    m=ts.make_interval_comb_mat({'A':frame})
    assert m.counts['1']==2


def test_categorical_overlap_totals_do_not_wrap_int64():
    end=2**63-1
    source=ranges(['chr1']*3,[0,0,0],[end,end,1])
    out=ts.normalize_genomic_signals_to_bins(source,['A','A','B'],window=ranges(['chr1'],[0],[end]))
    assert out.iloc[0,0]=='A'

@pytest.mark.parametrize('offset',[4,2**64])
def test_integral_coverage_counts_remain_exact_beyond_signed_int64(offset):
    end=2**63-1
    # Multiple valid chromosomes may have aggregate coverage larger than int64/uint64.
    repeats=1 if offset==4 else 4
    a=ranges([f'c{i}' for i in range(repeats)]+['last'],[0]*(repeats+1),[end]*repeats+[4])
    b=ranges(['other'],[0],[1])
    m=ts.make_interval_comb_mat({'A':a,'B':b})
    expected=end*repeats+4
    assert m.counts['10']==expected and isinstance(m.counts['10'],(int,np.integer))
    assert ts.set_size(m)['A']==expected
    assert ts.normalize_comb_mat(m,full_comb_sets=True).counts['10']==expected


def test_genome_width_uses_exact_sum_of_numpy_lengths(monkeypatch):
    from tilesig import helpers
    import builtins
    length=2**62
    def bounded_range(start,stop,step):
        assert step==length, 'default width overflowed before allocating bins'
        return builtins.range(start,stop,step)
    monkeypatch.setattr(helpers,'range',bounded_range,raising=False)
    out=ts.bin_genome({'a':np.int64(length),'b':np.int64(length)},bins=2)
    assert out.end.tolist()==[length,length]


def test_upset_metadata_retains_large_exact_integral_counts_after_visual_subset():
    from tilesig import upset_source_matrix
    end=2**63-1
    m=ts.make_interval_comb_mat({'A':ranges(['c1','c2'],[0,0],[end,4]),'B':ranges(['c3'],[0],[1])})
    plot=ts.UpSet(m)
    expected=end+4
    assert plot.combination_sizes[0]==expected
    assert isinstance(plot.combination_sizes[0],(int,np.integer))
    sub=plot[:,[0]]
    assert sub.combination_sizes.tolist()==[expected]
    assert upset_source_matrix(sub).counts['10']==expected

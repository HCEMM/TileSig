"""Stored independent R fixtures and native physical output contracts."""
import json,re
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
from PIL import Image
import pytest
import tilesig as ts

BASE=Path(__file__).resolve().parents[1]/'validation/p07'

@pytest.mark.parametrize('mode',['distinct','intersect','union'])
def test_r_normalization_same_names_matches(mode):
    source=ts.make_comb_mat({'B':['b','c'],'A':['a','b']},mode=mode)
    other=ts.make_comb_mat({'A':['b','d'],'B':['d']},mode=mode)
    m,_=ts.normalize_comb_mat(source,other,full_comb_sets=True,complement_set=True)
    ref=pd.read_csv(BASE/'r-counts.tsv',sep='\t',dtype={'code':str})
    rows=ref[(ref['case']=='same_names')&(ref['mode']==mode)]
    assert m.counts.to_dict()==dict(zip(rows.code,rows['size']))


def test_r_missing_union_error_is_documented_but_python_queries_are_consistent():
    ref=pd.read_csv(BASE/'r-counts.tsv',sep='\t',dtype={'code':str})
    assert ref[(ref['case']=='missing_names_R_structural_zeros')&(ref['mode']=='union')&(ref.code=='11')]['size'].item()==0
    m,_=ts.normalize_comb_mat(ts.make_comb_mat({'A':['a','b']},mode='union'),ts.make_comb_mat({'B':['c']},mode='union'),full_comb_sets=True)
    assert m.counts['11']==len(ts.extract_comb(m,'11'))==2
    assert 'transposed_normalize error:' in (BASE/'r-contracts.txt').read_text()


def test_r_strand_and_iranges_measures_agree():
    rows=pd.read_csv(BASE/'r-counts.tsv',sep='\t',dtype={'code':str})
    a=pd.DataFrame({'chrom':['chr1','chr1'],'start':[0,0],'end':[5,5],'strand':['+','-']})
    for case,m in [('strand_lanes',ts.make_interval_comb_mat({'A':a,'B':a.iloc[:1]},strand_policy='separate')),
                   ('unnamed_ranges',ts.make_interval_comb_mat({'A':pd.DataFrame({'start':[1,5],'end':[3,6]})},coordinates='one_based_closed'))]:
        ref=rows[rows['case']==case]
        assert m.counts.to_dict()==dict(zip(ref.code,ref['size']))


def test_p07_saved_native_exports_share_body_and_page_geometry():
    cases=json.loads((BASE/'cases.json').read_text());assert len(cases)==9
    for case in cases:
        stem=BASE/f"python-{case['case']}-{case['dpi']}"
        assert case['set_on_rows'] is (case['case']!='ranges')
        w,h=case['size']['width_mm'],case['size']['height_mm'];dpi=case['dpi']
        assert case['body_width_mm']==pytest.approx(70) and case['body_height_mm']==pytest.approx(48)
        svg=ET.parse(str(stem)+'.svg').getroot()
        assert float(svg.attrib['width'][:-2])==pytest.approx(w)
        assert float(svg.attrib['height'][:-2])==pytest.approx(h)
        assert Image.open(str(stem)+'.png').size==tuple(round(v/25.4*dpi) for v in (w,h))
        box=re.search(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]',Path(str(stem)+'.pdf').read_bytes())
        assert box and float(box[1])==pytest.approx(w/25.4*72,abs=.02) and float(box[2])==pytest.approx(h/25.4*72,abs=.02)
        assert (BASE/f"r-{case['case']}-{dpi}.png").is_file() and (BASE/f"r-{case['case']}-{dpi}.pdf").is_file()


def test_all_p07_dispatches_and_formals_remain_audited_partial():
    audit=json.loads((BASE/'dispatch-audit.json').read_text())
    assert len(audit)==17
    assert {'format_comb_mat','comb_summary'}<={a['python_candidate'] for a in audit}
    for entry in audit:
        assert entry['status']=='tested_python_contract_full_R_semantics_partial'
    args=json.loads((BASE/'argument-audit.json').read_text())
    assert len(args)==len(pd.read_csv(BASE/'r-arguments.tsv',sep='\t'))
    assert any(a['status']=='remaining_R_semantics' for a in args)


@pytest.mark.parametrize('method',['weighted','absolute','w0'])
def test_r_explicit_signal_windows_agree(method):
    ref=pd.read_csv(BASE/'r-signals.tsv',sep='\t');rows=ref[ref.method==method]
    source=pd.DataFrame({'chrom':['chr1']*3,'start':[0,1,4],'end':[2,4,5]})
    windows=ts.bin_genome({'chr1':8},bin_size=4)
    actual=ts.normalize_genomic_signals_to_bins(source,[2,4,8],window=windows,method=method,empty_value=0)
    np.testing.assert_allclose(actual.iloc[:,0],rows.value)

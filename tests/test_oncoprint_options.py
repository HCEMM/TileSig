import numpy as np
import pandas as pd
import pytest
import xml.etree.ElementTree as ET
import tilesig as ts


def test_oncoprint_default_percentages_use_affected_samples_and_follow_order(tmp_path):
    data=pd.DataFrame([['M;A','M','',''],['A','','','']],index=['g1','g2'])
    ht=ts.oncoPrint(data,row_order=[1,0],dpi=96)
    path=tmp_path/'pct.svg';ht.save(path)
    text=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')]
    assert {'25%','50%'}<={e.text for e in text}
    percentages=ht.alteration_percentages
    assert percentages.to_dict()=={'g1':50.,'g2':25.}
    labels={e.text:e for e in text}
    assert float(labels['25%'].attrib['y'])<float(labels['50%'].attrib['y'])
    assert not ht.show_colnames


def test_oncoprint_percent_options_and_single_callback(tmp_path):
    calls=[]
    def draw(f,x,y,w,h,active):
        calls.append(dict(active))
        if active['M']:f.write(f'<circle cx="{x}" cy="{y}" r="{min(w,h)/4}" fill="#123456"/>')
    data=pd.DataFrame([['M;A','A','']],index=['gene'])
    ht=ts.oncoPrint(data,alter_fun=draw,show_pct=True,pct_include=['M'],pct_digits=1,pct_side='right',row_names_side='left',dpi=96)
    path=tmp_path/'single.svg';ht.save(path)
    labels={e.text for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')}
    assert '33.3%' in labels
    assert calls==[{'M':True,'A':True},{'M':False,'A':True},{'M':False,'A':False}]
    hidden=ts.oncoPrint(data,show_pct=False,dpi=96)
    hidden.save(tmp_path/'hidden.svg')
    assert not any(e.text and e.text.endswith('%') for e in ET.parse(tmp_path/'hidden.svg').getroot().iter() if e.tag.endswith('text'))


def test_removing_empty_columns_does_not_change_percent_denominator():
    ht=ts.oncoPrint(pd.DataFrame([['M','','','']],index=['gene']),remove_empty_columns=True,dpi=96)
    assert ht.df.shape==(1,1)
    assert ht.alteration_percentages['gene']==25.


def test_long_events_keep_distinct_types_and_literal_names():
    table = pd.DataFrame([
        ('S2', 'G2', 'Gain: focal'), ('S2', 'G2', 'Mutation'),
        ('S2', 'G2', 'Mutation'), ('S1', 'G1', 'Deletion'),
    ], columns=['case', 'target', 'event_type'])
    original = table.copy(deep=True)
    plot = ts.oncoPrint(table, sample='case', gene='target', event='event_type', dpi=96)
    assert list(plot.alterations.index) == ['G2', 'G1']
    assert list(plot.alterations.columns) == ['S2', 'S1']
    assert plot.alterations.loc['G2', 'S2'] == ('Gain: focal', 'Mutation')
    assert plot.alterations.loc['G2', 'S1'] == ()
    assert plot.alteration_counts == {'Gain: focal': 1, 'Mutation': 1, 'Deletion': 1}
    assert plot.alteration_percentages.to_dict() == {'G2': 50., 'G1': 50.}
    assert 'Gain: focal' in set(ET.fromstring(ts.draw(plot)).itertext())
    pd.testing.assert_frame_equal(table, original)


def test_long_events_include_empty_samples_in_the_original_denominator():
    table = pd.DataFrame([('s1', 'g1', 'M'), ('s1', 'g1', 'D')],
                         columns=['sample', 'gene', 'event'])
    options = dict(sample='sample', gene='gene', event='event',
                   sample_ids=['s0', 's1', 's2', 's3'], gene_ids=['g0', 'g1'])
    complete = ts.oncoPrint(table, **options)
    assert list(complete.alterations.columns) == ['s0', 's1', 's2', 's3']
    assert complete.alteration_percentages.to_dict() == {'g0': 0., 'g1': 25.}
    filtered = ts.oncoPrint(table, remove_empty_rows=True, remove_empty_columns=True, **options)
    assert filtered.alterations.shape == (1, 1)
    assert filtered.alteration_percentages.to_dict() == {'g1': 25.}
    empty = ts.oncoPrint(table.iloc[:0], **options)
    assert empty.alterations.shape == (2, 4) and not empty.alteration_counts


def test_long_events_report_an_incomplete_schema_or_unknown_cohort_id():
    table = pd.DataFrame([('s1', 'g1', 'M')], columns=['sample', 'gene', 'event'])
    with pytest.raises(ValueError, match='sample, gene and event'):
        ts.oncoPrint(table, sample='sample')
    with pytest.raises(ValueError, match='sample_ids'):
        ts.oncoPrint(table, sample='sample', gene='gene', event='event', sample_ids=['s0'])

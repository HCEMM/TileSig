import numpy as np
import pandas as pd
import pytest
import xml.etree.ElementTree as ET
import tilesig as ts


def test_slice_categorical_summary_uses_exact_group_proportions(tmp_path):
    ann=ts.anno_summary(mode='slice',axis=False,which='column')
    ht=ts.Heatmap(pd.DataFrame({'Type':['A','A','B','B','B','A']},index=list('abcdef')),
                  col={'A':'#123456','B':'#654321'},row_split=['g1']*3+['g2']*3,top_annotation=ann,dpi=96)
    ht.save(tmp_path/'summary.svg')
    summary=ht.top_annotations[0].summary_data(ht)
    assert summary.shape==(2,2)
    np.testing.assert_allclose(summary.to_numpy(),[[2/3,1/3],[1/3,2/3]])
    root=ET.parse(tmp_path/'summary.svg').getroot()
    assert any(e.tag.endswith('image') for e in root.iter())


def test_numeric_slice_summary_draws_one_box_per_group_without_changing_item_summary(tmp_path):
    ann=ts.anno_summary(mode='slice',axis=False,box_color='#123456')
    df=pd.DataFrame({'Value':[0.,1.,2.,5.,6.,7.]},index=list('abcdef'))
    ht=ts.Heatmap(df,row_split=['g1']*3+['g2']*3,top_annotation=ann,z_score=False,dpi=96)
    ht.save(tmp_path/'boxes.svg')
    root=ET.parse(tmp_path/'boxes.svg').getroot()
    boxes=[e for e in root.iter() if e.tag.endswith('rect') and e.attrib.get('fill')=='#123456']
    assert len(boxes)==2
    assert type(ts.anno_summary()).__name__=='SummaryAnnotation'
    ht.save(tmp_path/'boxes.pdf');ht.save(tmp_path/'boxes.png')


def test_row_slice_summary_and_input_shape_validation(tmp_path):
    ann=ts.anno_summary(mode='slice',which='row',axis=False)
    ht=ts.Heatmap(pd.DataFrame([[0.,1.,2.,5.,6.,7.]],columns=list('abcdef')),
                  column_split=['g1']*3+['g2']*3,left_annotation=ann,z_score=False,dpi=96)
    ht.save(tmp_path/'row.svg')
    with pytest.raises(ValueError,match='single'):
        ts.Heatmap(pd.DataFrame([[0.,1.],[2.,3.]]),top_annotation=ts.anno_summary(mode='slice'),dpi=96)._compute_layout()

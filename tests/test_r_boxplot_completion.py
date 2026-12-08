import io
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
import tilesig as ts
from tilesig.annotations_extra import DistributionBoxplotAnnotation,_boxplot_statistics
from tilesig.pdf_renderer import PdfSink
from tilesig.style import Appearance


def scene(ann,direction='down',dpi=96):
    sink=PdfSink(300,300);sink.plotter=SimpleNamespace(_appearance=Appearance(dpi))
    values=list(ann.df.iloc[:,0]);positions={i:50+i*70 for i in range(len(values))}
    ann._render(sink,values,[],positions,20,150,70,direction,10)
    return sink


def test_outline_and_box_width_are_real_controls_with_conflict_checks():
    data=[[0,0,0,1,1,1,20]]
    original=DistributionBoxplotAnnotation(data)
    narrow=DistributionBoxplotAnnotation(data,outline=False,box_width=.3)
    assert len([o for o in scene(original)._ops if o[0]=='circle'])==1
    assert not [o for o in scene(narrow)._ops if o[0]=='circle']
    original_box=next(o for o in scene(original)._ops if o[0]=='rect')
    narrow_box=next(o for o in scene(narrow)._ops if o[0]=='rect')
    assert narrow_box[3]==pytest.approx(original_box[3]/2)
    assert narrow._data_limits(data)[1]<original._data_limits(data)[1]
    for kwargs in ({'outline':False,'show_outliers':True},{'box_width':.4,'width_frac':.5}):
        with pytest.raises(TypeError,match='both|conflict'):DistributionBoxplotAnnotation(data,**kwargs)


@pytest.mark.parametrize('direction',['up','down','left','right'])
def test_add_points_draws_all_finite_samples_with_deterministic_jitter(direction):
    data=[[0.,1.,2.,np.nan,3.,20.]]
    ann=DistributionBoxplotAnnotation(data,add_points=True,pch=16,size=2,pt_gp={'col':'red'})
    before=np.random.get_state();one=scene(ann,direction);two=scene(ann,direction);after=np.random.get_state()
    points=[o for o in one._ops if o[0]=='circle']
    assert len(points)==5
    # Native circles now store (kind, x, y, radius, fill, stroke, width).
    assert all(o[4]==(1.,0.,0.) and o[5] is None and o[6]==0 for o in points)
    assert all(o[3]==pytest.approx(2*96/25.4/2) for o in points)
    along=[o[2] if direction in ('left','right') else o[1] for o in points]
    assert len(set(along))>1 and max(along)-min(along)<=70*.6*.5
    assert one._ops==two._ops
    assert before[0]==after[0] and np.array_equal(before[1],after[1]) and before[2:]==after[2:]
    np.testing.assert_array_equal(_boxplot_statistics(data[0])[0],[0,1,2,3,3])


def test_point_styles_follow_original_distribution_ids_and_physical_dpi(tmp_path):
    import xml.etree.ElementTree as ET
    data=pd.Series([[0.,1.,20.],[2.,3.,30.]],index=['a','b'])
    ann=DistributionBoxplotAnnotation(data,add_points=True,pch=[15,16],size=[2,3],pt_gp={'col':['red','blue']},axis=False,border=False)
    h=ts.Heatmap(pd.DataFrame([[1.,2.]],columns=['a','b']),column_order=[1,0],top_annotation=ann,z_score=False,dpi=96,show_heatmap_legend=False)
    for fmt in ('svg','png','pdf'):h.save(tmp_path/('box.'+fmt))
    root=ET.parse(tmp_path/'box.svg').getroot()
    assert len([e for e in root.iter() if e.tag.endswith('circle') and e.attrib.get('fill')=='#0000ff'])==3
    assert len([e for e in root.iter() if e.tag.endswith('rect') and e.attrib.get('fill')=='#ff0000'
                and float(e.attrib['y']) < h._last_layout['heatmap_y']])==3
    ann.df=ann.df.iloc[::-1].copy()
    circles=[o for o in scene(ann,dpi=192)._ops if o[0]=='circle']
    assert all(o[3]==pytest.approx(3*192/25.4/2) for o in circles)


def test_styled_outliers_without_added_points_and_outline_false_suppression():
    data=[[0,0,0,1,1,1,20]]
    ann=DistributionBoxplotAnnotation(data,pch=15,size=2,pt_gp={'col':'red'})
    assert len([o for o in scene(ann)._ops if o[0]=='rect' and o[5]==(1.,0.,0.)])==1
    hidden=DistributionBoxplotAnnotation(data,outline=False,add_points=True,pch=16)
    assert not [o for o in scene(hidden)._ops if o[0]=='circle']


@pytest.mark.parametrize('kwargs',[{'box_width':0},{'outline':'no'},{'add_points':'yes'},{'pch':999},{'size':0},{'size':[]},{'pt_gp':{'imaginary':1}}])
def test_invalid_box_controls_reject(kwargs):
    with pytest.raises((ValueError,TypeError)):DistributionBoxplotAnnotation([[0.,1.]],**kwargs)

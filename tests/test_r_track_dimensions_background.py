"""Physical row widths and genuine point/line background grids."""
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
import tilesig as ts
from tilesig.pdf_renderer import PdfSink
from tilesig.style import Appearance

@pytest.mark.parametrize('factory',[ts.anno_points,ts.anno_lines,ts.anno_text,ts.anno_image,ts.anno_block,ts.anno_numeric,ts.anno_horizon,ts.anno_boxplot,ts.anno_density])
def test_row_width_alias_is_physical_and_conflicts_are_precise(factory):
    x=['a','b'] if factory in (ts.anno_text,ts.anno_block) else [None,None] if factory is ts.anno_image else [1,2]
    track=factory(x,which='row',width=12)
    assert track._fixed_height_mm==12
    for dpi in [96,192]:
        h=ts.Heatmap(pd.DataFrame([[1,2],[3,4]]),z_score=False,dpi=dpi,left_annotation=track)
        h._compute_layout()
        own=h.left_annotations[0]
        assert h._auto_annot_height(own)==pytest.approx(Appearance(dpi).mm(12))
    with pytest.raises(ValueError,match='width|height'):factory(x,which='row',width=12,height=20)
    with pytest.raises(ValueError,match='row|width'):factory(x,which='column',width=12)

@pytest.mark.parametrize('factory',[ts.anno_points,ts.anno_lines])
@pytest.mark.parametrize('direction',['down','up','left','right'])
@pytest.mark.parametrize('reverse',[False,True])
def test_background_grid_is_drawn_before_marks_even_without_axis(factory,direction,reverse):
    side={'down':'bottom','up':'top','left':'left','right':'right'}[direction]
    ann=factory([1.,2.,3.],side=side,background=True,axis=False,border=False,height=40,ylim=(0,4),axis_param={'direction':'reverse' if reverse else 'normal'})
    sink=PdfSink(300,300)
    renderer=SimpleNamespace(style='legacy',_appearance=Appearance(96),row_names=['a','b','c'],col_names=['a','b','c'])
    ann.draw(sink,100,100,20,[(0,1),(1,3)],5,direction,renderer)
    ops=sink._ops
    assert ops[0][0]=='rect' and ops[0][5]==pytest.approx((221/255,)*3)
    lines=[o for o in ops if o[0]=='line' and o[-2]==(1.,1.,1.)]
    assert len(lines)>=7
    # No white background spans across the 5px split gap.
    rects=[o for o in ops if o[0]=='rect' and o[5]==(221/255,)*3]
    assert len(rects)==2
    coord=2 if direction in ('left','right') else 1
    size=4 if direction in ('left','right') else 3
    assert rects[1][coord]-(rects[0][coord]+rects[0][size])==5

@pytest.mark.parametrize('value',[1,'yes',None])
def test_background_requires_explicit_boolean(value):
    with pytest.raises(TypeError,match='background'):ts.anno_points([1],background=value)

def test_physical_width_cannot_be_silently_ignored_by_legacy_renderer(tmp_path):
    h=ts.Heatmap([[1.,2.],[3.,4.]],left_annotation=ts.anno_points([1,2],which='row',width=12),style='legacy',z_score=False)
    with pytest.raises(ValueError,match='width|native'):h.save(tmp_path/'legacy.svg')

def test_numeric_transformed_background_cannot_use_stale_point_scale():
    with pytest.raises(ValueError,match='axis|background|scale'):
        ts.anno_numeric([1,2],x_convert=lambda v:v*2,background=True)

def test_collection_resize_uses_same_physical_width_for_layout_and_drawing():
    import xml.etree.ElementTree as ET
    collection=ts.HeatmapAnnotation(Track=ts.anno_points([1,2],which='row',width=12,background=True,axis=False),which='row',annotation_width=6)
    for current,expected in [(collection,6),(ts.resize_annotation(collection,size=8),8)]:
        h=ts.Heatmap([[1.,2.],[3.,4.]],left_annotation=current,z_score=False,dpi=96)
        svg=h._render_svg()[0]
        backgrounds=[e for e in ET.fromstring(svg).iter() if e.tag.endswith('rect') and e.get('fill')=='#dddddd']
        assert backgrounds and all(float(e.get('width'))==pytest.approx(Appearance(96).mm(expected)) for e in backgrounds)
    assert collection[0]._fixed_height_mm==6

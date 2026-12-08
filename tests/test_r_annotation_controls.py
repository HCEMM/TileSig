"""Explicit text/block positioning and physical image margins on native tracks."""
import io
import copy
import xml.etree.ElementTree as ET
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
from PIL import Image
import tilesig as ts
from tilesig.annotations_extra import AnnotationPanel
from tilesig.style import Appearance, text_width


class Sink(io.StringIO):
    def __init__(self,dpi=96):
        super().__init__();self.plotter=SimpleNamespace(_appearance=Appearance(dpi))


def draw(track,*,direction='down',dpi=96):
    sink=Sink(dpi);vertical=direction in ('left','right')
    near=60 if direction in ('up','left') else 100
    panel=AnnotationPanel(sink,near if vertical else 10,10 if vertical else near,
                          40 if vertical else 20,20 if vertical else 40,
                          (0,),('item',),('label',),direction,12)
    values=list(track.df.iloc[:,0])
    track._render(sink,values,[panel],{0:20},100,40,20,direction,12)
    return list(ET.fromstring('<svg>'+sink.getvalue()+'</svg>'))


@pytest.mark.parametrize('direction',['down','up','left','right'])
def test_text_location_uses_full_band_and_grid_cross_axis_direction(direction):
    ann=ts.anno_text(['label'],location=.25)
    text=draw(ann,direction=direction)[0]
    if direction in ('left','right'):
        assert float(text.get('x'))==pytest.approx((60 if direction=='left' else 100)+10)
        assert float(text.get('y'))==20
    else:
        assert float(text.get('y'))==pytest.approx((60 if direction=='up' else 100)+30)
        assert float(text.get('x'))==20


@pytest.mark.parametrize('just,fraction',[('left',0),('center',.5),('right',1)])
def test_text_justification_changes_glyph_position(just,fraction):
    text=draw(ts.anno_text(['label'],just=just,location=.5))[0]
    width=text_width('label',12,family='DejaVu Sans')
    assert float(text.get('x'))==pytest.approx(20+(.5-fraction)*width)


def test_text_offset_alias_and_explicit_location_precedence():
    assert ET.tostring(draw(ts.anno_text(['label'],offset=.2))[0])==ET.tostring(draw(ts.anno_text(['label'],location=.2))[0])
    assert ET.tostring(draw(ts.anno_text(['label'],offset=.2,location=.8))[0])==ET.tostring(draw(ts.anno_text(['label'],location=.8))[0])


def test_column_named_justification_uses_grid_font_height_correction():
    right=draw(ts.anno_text(['label'],just='right',location=1))[0]
    left=draw(ts.anno_text(['label'],just='left',location=0))[0]
    assert float(right.get('y'))==pytest.approx(100+6)
    assert float(left.get('y'))==pytest.approx(140-6)


def test_rotated_numeric_justification_shifts_in_text_local_coordinates():
    text=draw(ts.anno_text(['label'],rot=90,just=(0,1)))[0]
    assert float(text.get('x'))==pytest.approx(20-6)
    assert float(text.get('y'))==pytest.approx(120+text_width('label',12,family='DejaVu Sans')/2)
    assert text.get('transform').startswith('rotate(90.0')


@pytest.mark.parametrize('direction',['down','up','left','right'])
@pytest.mark.parametrize('dpi',[96,192])
def test_image_space_is_physical_each_edge_and_preserves_aspect(direction,dpi):
    image=Image.new('RGB',(20,10),'red')
    plain=draw(ts.anno_image([image]),direction=direction,dpi=dpi)[0]
    spaced=draw(ts.anno_image([image],space=1),direction=direction,dpi=dpi)[0]
    margin=Appearance(dpi).mm(1)
    expected=min((40-2*margin)/20,(20-2*margin)/10) if direction in ('left','right') else min((20-2*margin)/20,(40-2*margin)/10)
    assert float(spaced.get('width'))==pytest.approx(20*expected)
    assert float(spaced.get('height'))==pytest.approx(10*expected)
    assert float(spaced.get('width'))/float(spaced.get('height'))==pytest.approx(2)
    for size,coord in [('width','x'),('height','y')]:
        assert float(plain.get(coord))+float(plain.get(size))/2==pytest.approx(float(spaced.get(coord))+float(spaced.get(size))/2)


def test_image_space_rejects_impossible_slot():
    with pytest.raises(ValueError,match='space'):
        draw(ts.anno_image([Image.new('RGB',(10,10))],space=4))


@pytest.mark.parametrize('direction',['down','up','left','right'])
def test_block_label_offset_and_justification_are_real_geometry(direction):
    text=next(e for e in draw(ts.anno_block(['G'],labels=['label'],labels_offset=.25,labels_just='left',labels_rot=0),direction=direction) if e.tag=='text')
    near=60 if direction in ('up','left') else 100
    width=text_width('label',12,family='DejaVu Sans')
    if direction in ('left','right'):
        assert float(text.get('x'))==pytest.approx(near+10+width/2)
        assert float(text.get('y'))==20
    else:
        assert float(text.get('x'))==pytest.approx(20+width/2)
        assert float(text.get('y'))==pytest.approx(near+30)


@pytest.mark.parametrize('options',[{'just':'bad'},{'just':(0,1,2)},{'location':np.nan},{'offset':True},{'location':'3mm'}])
def test_text_options_fail_explicitly(options):
    with pytest.raises((TypeError,ValueError)):
        ts.anno_text(['label'],**options)


@pytest.mark.parametrize('space',[-1,np.nan,np.inf,True,'1mm'])
def test_image_space_validates_physical_mm(space):
    with pytest.raises((TypeError,ValueError)):
        ts.anno_image([None],space=space)


@pytest.mark.parametrize('options',[{'labels_offset':np.nan},{'labels_offset':True},{'labels_just':'bad'}])
def test_block_position_controls_validate(options):
    with pytest.raises((TypeError,ValueError)):
        ts.anno_block(['G'],**options)


def test_specialized_text_renderers_do_not_silently_accept_text_positions():
    with pytest.raises(TypeError,match='positioning'):
        ts.anno_textbox(['label'],location=.2)
    with pytest.raises(TypeError,match='positioning'):
        ts.anno_mark([0],['label'],n=1,location=.2)


def test_default_text_image_block_geometry_and_native_exports(tmp_path):
    assert ET.tostring(draw(ts.anno_text(['label']))[0])==ET.tostring(draw(ts.anno_text(['label'],just='center',location=.5))[0])
    assert ET.tostring(draw(ts.anno_image([Image.new('RGB',(20,10))]))[0])==ET.tostring(draw(ts.anno_image([Image.new('RGB',(20,10))],space=0))[0])
    ann=ts.HeatmapAnnotation(Text=ts.anno_text(pd.Series(['alpha','beta'],index=['b','a']),just='left',location=.25),
                              Block=ts.anno_block(['G','G'],labels=['group'],labels_offset=.2,labels_just='left'),
                              Image=ts.anno_image([Image.new('RGB',(20,10),'red')]*2,space=.2),annotation_height=8,show_legend=False)
    original=copy.deepcopy(ann)
    h=ts.Heatmap(pd.DataFrame([[1.,2.]],columns=['a','b']),top_annotation=ann,row_cluster=False,col_cluster=False,z_score=False,dpi=96)
    for ext in ('svg','png','pdf'):
        path=tmp_path/f'controls.{ext}';(h|h).save(path)
        assert path.stat().st_size>100
    texts={e.text:e for e in ET.fromstring(h._render_svg()[0]).iter() if e.tag.endswith('text')}
    assert float(texts['beta'].get('x'))<float(texts['alpha'].get('x'))
    assert list(ann[0].df.iloc[:,0])==list(original[0].df.iloc[:,0])
    assert list(ann[0].df.index)==['b','a']

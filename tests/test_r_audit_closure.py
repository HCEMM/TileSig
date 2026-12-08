"""Behavior gates for the final native R-control completion batch."""
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
from PIL import Image
import tilesig as ts
from tilesig.style import Appearance, resolved_font_family


def plot(ann):
    return ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]],index=['r1','r2'],columns=['c1','c2']),
        left_annotation=ann,row_cluster=False,col_cluster=False,z_score=False,dpi=96,
        show_heatmap_legend=False)


def test_annotation_family_changes_actual_glyphs_and_measured_width(tmp_path):
    results=[]
    for family in ['DejaVu Sans','DejaVu Serif']:
        ann=ts.anno_text(pd.Series(['WWiiii','WWiiii'],index=['r1','r2']),which='row',gp={'fontfamily':family})
        h=plot(ann);svg=h._render_svg()[0]
        texts=[e for e in ET.fromstring(svg).iter() if e.tag.endswith('text') and e.text=='WWiiii']
        assert texts and all(e.get('font-family')==resolved_font_family(family) for e in texts)
        h.save(tmp_path/(family+'.png'));h.save(tmp_path/(family+'.pdf'))
        results.append((ann._preferred_thickness(h),np.asarray(Image.open(tmp_path/(family+'.png')))))
    assert results[0][0]!=results[1][0]
    assert results[0][1].shape!=results[1][1].shape or not np.array_equal(results[0][1],results[1][1])


@pytest.mark.parametrize('family',[[],['DejaVu Sans','DejaVu Serif'],None,12,''])
def test_annotation_family_rejects_non_scalar_or_empty_names(family):
    with pytest.raises((TypeError,ValueError),match='fontfamily'):
        ts.anno_text(['x'],gp={'fontfamily':family})


@pytest.mark.parametrize('which,sizekey',[('row','width'),('row','simple_anno_size'),('column','simple_anno_size')])
def test_simple_direct_size_reserves_real_physical_band(which,sizekey):
    ann=ts.anno_simple(pd.Series(['A','B'],index=['r1','r2'] if which=='row' else ['c1','c2']),
                       which=which,**{sizekey:9})
    h=plot(ann) if which=='row' else ts.Heatmap([[1.,2.],[3.,4.]],top_annotation=ann,z_score=False,dpi=96)
    h._compute_layout()
    assert h._annot_height(ann)==pytest.approx(Appearance(96).mm(9))
    assert ann._fixed_height_mm==9


@pytest.mark.parametrize('options',[{'width':8,'simple_anno_size':9},{'simple_anno_size':0},
    {'simple_anno_size':True},{'simple_anno_size':float('nan')},{'simple_anno_size':8,'height':20}])
def test_simple_size_invalid_or_conflicting_controls_reject(options):
    with pytest.raises((TypeError,ValueError),match='size|width|height'):
        ts.anno_simple(['A','B'],which='row',**options)


def test_custom_callback_text_inherits_explicit_family_and_final_ids(tmp_path):
    seen=[]
    def callback(ctx):
        seen.append((ctx.names,ctx.values));ctx.text('callback')
    ann=ts.anno_customize(pd.Series([1,2],index=['r1','r2']),which='row',
        gp={'fontfamily':'DejaVu Serif'},panel_fun=callback)
    h=plot(ann);svg=h._render_svg()[0]
    nodes=[e for e in ET.fromstring(svg).iter() if e.tag.endswith('text') and e.text=='callback']
    assert len(nodes)==2 and all(e.get('font-family')=='DejaVu Serif' for e in nodes)
    assert seen==[(('r1',),(1,)),(('r2',),(2,))]


@pytest.mark.parametrize('options',[{'subset_rule':{}},{'data_scale':(0,1)},{'n':2}])
def test_r_viewport_and_captured_environment_controls_reject(options):
    factory=ts.anno_empty if 'zoom' in options else ts.anno_customize
    kwargs={} if factory is ts.anno_empty else {'panel_fun':lambda ctx:None}
    with pytest.raises(TypeError):factory(**kwargs,**options)


def test_slice_summary_dispatch_is_explicit_and_forwarded_controls_are_validated():
    assert type(ts.anno_summary()).__name__=='SummaryAnnotation'
    assert type(ts.anno_summary(mode='slice')).__name__=='SliceSummaryAnnotation'
    with pytest.raises(TypeError):ts.anno_summary(mode='slice',imaginary=True)
    with pytest.raises(ValueError,match='omit x'):ts.anno_summary([1,2],mode='slice')


def test_empty_zoom_equalizes_split_panels_and_draws_correspondence_without_mutation():
    import io
    from types import SimpleNamespace
    from tilesig.style import Appearance
    class Sink(io.StringIO):
        def __init__(self):super().__init__();self.plotter=SimpleNamespace(_appearance=Appearance(96))
    renderer=SimpleNamespace(style='complexheatmap',_appearance=Appearance(96))
    ann=ts.anno_empty(zoom=True,border=True,height=40)
    f=Sink();ann.draw(f,10,100,10,[(0,1),(1,4)],4,'down',renderer)
    nodes=list(ET.fromstring('<svg>'+f.getvalue()+'</svg>'))
    boxes=[e for e in nodes if e.tag.endswith('rect')]
    links=[e for e in nodes if e.tag.endswith('line')]
    assert len(boxes)==2 and [float(e.get('width')) for e in boxes]==[20,20]
    assert len(links)==4
    assert [float(e.get('x1')) for e in links]==[10,20,24,54]
    assert [float(e.get('x2')) for e in links]==[10,30,34,54]
    assert ann.height==40
    f=Sink();ann.draw(f,10,100,10,[(0,1),(1,4)],4,'right',renderer)
    boxes=[e for e in ET.fromstring('<svg>'+f.getvalue()+'</svg>') if e.tag.endswith('rect')]
    assert [float(e.get('height')) for e in boxes]==[20,20]


@pytest.mark.parametrize('kind',['block','numeric'])
def test_explicit_family_is_used_for_noncenter_label_anchor(kind):
    import io
    from types import SimpleNamespace
    from tilesig.annotations_extra import AnnotationPanel
    from tilesig.style import text_width
    class Sink(io.StringIO):
        def __init__(self):super().__init__();self.plotter=SimpleNamespace(_appearance=Appearance(96))
    family='DejaVu Sans Mono';f=Sink()
    if kind=='block':
        ann=ts.anno_block(['A'],labels=['WWiiii'],labels_just='left',gp={'fontfamily':family})
        base=20
    else:
        ann=ts.anno_numeric([1],which='row',align_to='left',labels_offset=0,
            labels_format=lambda x:['WWiiii'],gp={'fontfamily':family})
        base=100
    values=list(ann.df.iloc[:,0]);direction='down' if kind=='block' else 'right'
    panel=AnnotationPanel(f,10,100,20,40,(0,),('item',),tuple(values),direction,12)
    ann._render(f,values,[panel],{0:20},100,40,20,direction,12)
    node=next(e for e in ET.fromstring('<svg>'+f.getvalue()+'</svg>') if e.tag.endswith('text'))
    assert float(node.get('x'))==pytest.approx(base+text_width('WWiiii',12,family=family)/2)


@pytest.mark.parametrize('dpi',[96,192])
@pytest.mark.parametrize('direction',['up','down','left','right'])
def test_zoom_preserves_fractional_physical_thickness_and_small_boxes(dpi,direction):
    import io
    from types import SimpleNamespace
    class Sink(io.StringIO):
        def __init__(self):super().__init__();self.plotter=SimpleNamespace(_appearance=Appearance(dpi))
    f=Sink();renderer=SimpleNamespace(style='complexheatmap',_appearance=Appearance(dpi),
        _auto_annot_height=lambda h:Appearance(dpi).mm(h._fixed_height_mm))
    row=direction in ('left','right')
    ann=ts.anno_empty(zoom=True,border=True,which='row' if row else 'column',**({'width':1} if row else {'height':1}))
    ann.draw(f,100,100,10,[(0,1),(1,3)],4,direction,renderer)
    nodes=list(ET.fromstring('<svg>'+f.getvalue()+'</svg>'))
    boxes=[e for e in nodes if e.tag.endswith('rect')]
    height=Appearance(dpi).mm(1) if row else 1
    assert len(boxes)==2
    for box in boxes:
        assert float(box.get('width' if row else 'height'))==pytest.approx(.65*height)


@pytest.mark.parametrize('options',[{'extend':.1},{'pch':16},{'size':1},{'width':8}])
def test_slice_summary_unimplemented_forwarded_controls_fail_explicitly(options):
    with pytest.raises(TypeError):ts.anno_summary(mode='slice',**options)


@pytest.mark.parametrize('value',[1,'yes',None])
def test_empty_zoom_rejects_nonboolean(value):
    with pytest.raises(TypeError,match='zoom'):ts.anno_empty(zoom=value)


def test_new_simple_physical_sizes_cannot_be_ignored_by_legacy_style(tmp_path):
    ann=ts.anno_simple(['A','B'],which='row',width=8)
    h=ts.Heatmap([[1.,2.],[3.,4.]],left_annotation=ann,style='legacy',z_score=False)
    with pytest.raises(ValueError,match='physical|complexheatmap'):
        h.save(tmp_path/'legacy.svg')

"""Display-only native numeric transformations and real R-style bar controls."""
import io
import copy
import xml.etree.ElementTree as ET
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
import tilesig as ts
from tilesig.annotations_extra import AnnotationPanel
from tilesig.style import Appearance, text_width


class Sink(io.StringIO):
    def __init__(self,dpi):
        super().__init__();self.plotter=SimpleNamespace(_appearance=Appearance(dpi))


def draw(track,values=None,*,direction='right',dpi=96):
    f=Sink(dpi);values=list(track.df.iloc[:,0]) if values is None else values
    panels=[AnnotationPanel(f,100,10,40,20*len(values),tuple(range(len(values))),tuple(map(str,range(len(values)))),tuple(values),direction,12)]
    track._render(f,values,panels,{i:20+20*i for i in range(len(values))},100,40,20,direction,12)
    return list(ET.fromstring('<svg>'+f.getvalue()+'</svg>'))


def rect(nodes):return next(e for e in nodes if e.tag=='rect')
def text(nodes):return next(e for e in nodes if e.tag=='text')


def test_x_convert_transforms_endpoint_scale_but_original_labels_and_data_stay():
    source=pd.Series([2.,4.],index=['a','b'])
    calls=[]
    def logarithm(values):
        calls.append(values.copy());result=np.log2(values);values[:]=999;return result
    ann=ts.anno_numeric(source,rg=[1,16],which='row',x_convert=logarithm,align_to='left')
    nodes=draw(ann)
    assert float(rect(nodes).get('width'))==pytest.approx(10)
    assert [e.text for e in nodes if e.tag=='text']==['2','4']
    assert len(calls)==2
    np.testing.assert_array_equal(source,[2.,4.]);np.testing.assert_array_equal(ann.df.iloc[:,0],[2.,4.])


@pytest.mark.parametrize('alignment,expected_x',[('left',100),('right',120),(0,120)])
def test_alignment_changes_actual_anchor_and_endpoints(alignment,expected_x):
    ann=ts.anno_numeric([2.],which='row',rg=[-2,2],align_to=alignment,labels_offset=1)
    node=rect(draw(ann))
    expected_width=40 if alignment in ('left','right') else 20
    if alignment=='right':expected_x=100
    assert float(node.get('x'))==pytest.approx(expected_x)
    assert float(node.get('width'))==pytest.approx(expected_width)


@pytest.mark.parametrize('direction',['left','right'])
def test_left_right_are_physical_alignment_on_either_row_side(direction):
    ann=ts.anno_numeric([2.],which='row',rg=[0,4],align_to='left')
    node=rect(draw(ann,direction=direction))
    assert float(node.get('x'))==pytest.approx(60 if direction=='left' else 100)
    assert float(node.get('width'))==pytest.approx(20)


def test_labels_styles_vector_format_and_physical_offset():
    original=np.array([2.,4.])
    def fmt(values):
        out=[f'raw={v:.1f}' for v in values];values[:]=-999;return out
    ann=ts.anno_numeric(original,which='row',rg=[0,4],align_to='left',labels_offset=2,
                        labels_format=fmt,labels_gp={'col':['red','blue'],'fontsize':[9,12],'fontface':['bold','italic']},
                        bg_gp={'fill':['green','orange'],'col':'black','lwd':2},bar_width=.5)
    nodes=draw(ann);bars=[e for e in nodes if e.tag=='rect'];labels=[e for e in nodes if e.tag=='text']
    assert bars[0].get('fill')=='#008000' and bars[1].get('fill')=='#ffa500'
    assert float(bars[0].get('height'))==10
    assert bars[0].get('stroke')=='#000000' and float(bars[0].get('stroke-width'))==2
    assert labels[0].text=='raw=2.0' and labels[1].text=='raw=4.0'
    assert labels[0].get('fill')=='#ff0000' and labels[1].get('fill')=='#0000ff'
    assert labels[0].get('font-weight')=='bold' and labels[1].get('font-style')=='italic'
    size=Appearance(96).pt(9)
    assert float(labels[0].get('x'))==pytest.approx(100+Appearance(96).mm(2)+text_width(labels[0].text,size,True,family='DejaVu Sans')/2)
    np.testing.assert_array_equal(original,[2.,4.])


@pytest.mark.parametrize('dpi',[96,192])
def test_radius_generates_real_portable_rounded_geometry(dpi):
    ann=ts.anno_numeric([2.],which='row',rg=[0,4],align_to='left',round_corners=True,r=1)
    poly=next(e for e in draw(ann,dpi=dpi) if e.tag=='polygon')
    points=np.array([list(map(float,s.split(','))) for s in poly.get('points').split()])
    assert len(points)>12
    radius=min(Appearance(dpi).mm(1),20/2,14/2)
    assert points[0,0]==pytest.approx(100+radius)
    assert points[:,0].min()==pytest.approx(100) and points[:,0].max()==pytest.approx(120)
    square=rect(draw(ts.anno_numeric([2.],which='row',rg=[0,4],align_to='left',round_corners=False)))
    assert float(square.get('width'))==20


@pytest.mark.parametrize('options',[
 {'x_convert':3},{'labels_format':3},{'labels_offset':-1},{'bar_width':0},{'bar_width':1.1},
 {'round_corners':'yes'},{'r':-1},{'r':1,'round_corners':False},{'align_to':'middle'},
 {'align_to':True},{'formatter':str,'labels_format':lambda x:x}])
def test_numeric_options_validate(options):
    with pytest.raises((TypeError,ValueError)):
        ts.anno_numeric([1.,2.],**options)


@pytest.mark.parametrize('options',[
 {'x_convert':lambda x:np.array([1.])},
 {'x_convert':lambda x:np.full(len(x),np.inf)},
 {'labels_format':lambda x:['only-one']},
 {'align_to':0,'rg':[1,4]},
])
def test_invalid_transformed_or_formatted_outputs_fail(options):
    with pytest.raises((TypeError,ValueError)):
        draw(ts.anno_numeric([1.,2.],**options))


def test_default_native_geometry_and_formatter_unchanged():
    plain=draw(ts.anno_numeric([2.],rg=[0,4]))
    explicit=draw(ts.anno_numeric([2.],rg=[0,4],bar_width=.7,round_corners=False))
    assert float(rect(plain).get('x'))==pytest.approx(104)
    assert float(rect(plain).get('width'))==pytest.approx(16)
    assert float(rect(explicit).get('x'))==pytest.approx(104)
    assert float(rect(explicit).get('width'))==pytest.approx(16)
    assert text(plain).text=='2' and float(text(plain).get('x'))==120
    assert text(draw(ts.anno_numeric([2.],formatter=lambda v:f'v={v}'))).text=='v=2.0'


def test_missing_items_skip_scalar_formatter_and_positional_series_labels_work():
    def formatter(v):
        assert np.isfinite(v)
        return f'v={v}'
    nodes=draw(ts.anno_numeric([np.nan,2.],formatter=formatter,labels_offset=0))
    assert len([e for e in nodes if e.tag=='text'])==1
    ann=ts.anno_numeric([1.,2.],labels_format=lambda x:pd.Series(['one','two'],index=[10,20]))
    assert [e.text for e in draw(ann) if e.tag=='text']==['one','two']


def test_specialized_summary_and_inherited_incompatible_axes_reject_controls():
    with pytest.raises(TypeError,match='summary'):
        ts.anno_summary([1.,2.],x_convert=np.log2)
    for controls in ({'x_convert':np.log2},{'align_to':'left'}):
        with pytest.raises(ValueError,match='axis'):
            ts.anno_numeric([1.,2.],axis=True,**controls)


def test_rounded_polygons_are_real_native_pdf_operations():
    from tilesig.pdf_renderer import PdfSink
    sink=PdfSink();sink.plotter=SimpleNamespace(_appearance=Appearance(96))
    ann=ts.anno_numeric([2.],which='row',rg=[0,4],align_to='left',round_corners=True,r=1)
    ann._render(sink,[2.],[],{0:20},100,40,20,'right',12)
    polygons=[op for op in sink._ops if op[0]=='polygon']
    assert len(polygons)==1 and len(polygons[0][1])>12
    xs,ys=zip(*polygons[0][1])
    assert min(xs)==pytest.approx(100) and max(xs)==pytest.approx(120)
    assert min(ys)==pytest.approx(13) and max(ys)==pytest.approx(27)


def test_numeric_styles_and_copy_subset_follow_ids_and_all_native_exports(tmp_path):
    ann=ts.rowAnnotation(Numeric=ts.anno_numeric(pd.Series([1.,3.],index=['b','a']),rg=[0,4],align_to='left',
              bg_gp={'fill':['red','blue']},labels_gp={'col':['green','orange']},round_corners=True,r=.5),annotation_width=12)
    selected=ts.subset_annotation(copy.deepcopy(ann),items=['a','b'])
    h=ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b']),right_annotation=selected,z_score=False,
                 row_cluster=False,col_cluster=False,dpi=96)
    svg=h._render_svg()[0];root=ET.fromstring(svg)
    bars=[e for e in root.iter() if e.tag.endswith('polygon') and e.get('fill') in ('#ff0000','#0000ff')]
    assert [e.get('fill') for e in bars]==['#0000ff','#ff0000']
    for ext in ('png','svg','pdf'):
        path=tmp_path/f'numeric.{ext}';(h+h).save(path);assert path.stat().st_size>100
    assert list(ann[0].df.index)==['b','a']
    np.testing.assert_array_equal(ann[0].df.iloc[:,0],[1.,3.])


def test_explicit_numeric_label_controls_reserve_auto_band_width():
    label='Long formatted numeric label'
    ann=ts.rowAnnotation(Count=ts.anno_numeric([1.,2.],align_to='left',labels_format=lambda x:[label]*len(x),
                                            labels_offset=2,labels_gp={'fontsize':16}))
    h=ts.Heatmap(pd.DataFrame([[1.],[2.]]),right_annotation=ann,z_score=False,row_cluster=False,col_cluster=False,dpi=96)
    h._compute_layout();track=h.right_annotations[0]
    expected=text_width(label,Appearance(96).pt(16),family=h._appearance.font_family)+Appearance(96).mm(4)
    assert h._annot_height(track)>=expected


@pytest.mark.parametrize('direction',['left','right','up','down'])
@pytest.mark.parametrize('value',[-1.,1.])
@pytest.mark.parametrize('reverse',[False,True])
def test_native_offset_follows_actual_bar_direction_and_axis_reverse(direction,value,reverse):
    ann=ts.anno_numeric([value],rg=[-1,1],labels_offset=1,
                        which='row' if direction in ('left','right') else 'column',
                        axis_param={'direction':'reverse' if reverse else 'normal'})
    node=text(draw(ann,direction=direction))
    coord=0 if direction in ('left','right') else 1
    baseline=ann._point(20,.5,100,40,direction)[coord]
    derivative=ann._point(20,1,100,40,direction)[coord]-ann._point(20,0,100,40,direction)[coord]
    movement=np.sign(value)*np.sign(derivative)
    size=12
    extent=text_width(node.text,size,family='DejaVu Sans') if coord==0 else size
    center=float(node.get('x' if coord==0 else 'y'))
    assert center==pytest.approx(baseline+movement*(Appearance(96).mm(1)+extent/2))

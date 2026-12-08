import io
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
from PIL import Image
import tilesig as ts
from tilesig.pdf_renderer import PdfSink
from tilesig.style import Appearance


def scene(ann,direction='up'):
    sink=PdfSink(300,300)
    renderer=SimpleNamespace(style='legacy',_annot_height=lambda h:100,_appearance=Appearance(96),_cartesian_scale=True)
    ann.draw(sink,100,150,50,[(0,len(ann.df))],0,direction,renderer)
    return sink


def pixels(ann):
    op=next(o for o in scene(ann)._ops if o[0]=='image')
    return np.asarray(Image.open(io.BytesIO(op[-1])).convert('RGB'))


@pytest.mark.parametrize('control,value',[('imaginary',True),('background',True),('numbers_gp',{'col':'red'}),('which','row'),('width',10)])
def test_implicit_data_rejects_unknown_or_explicit_only_controls(control,value):
    with pytest.raises(TypeError,match='explicit x|unsupported'):
        ts.anno_barplot(None,**{control:value})


def test_implicit_legacy_controls_remain_usable():
    ann=ts.anno_barplot(None,side='left',plot_color='red',show_values=True,height=60,agg='avg')
    assert isinstance(ann,ts.ExpressionAnnotation) and ann.df is None
    assert ann.side=='left' and ann.plot_color=='red' and ann.height==60


def test_scalar_baseline_uses_absolute_endpoints_and_does_not_mutate_data():
    ann=ts.anno_barplot([2.,4.],baseline=1,ylim=(0,5),colors='red',axis=False,border=False)
    im=pixels(ann)
    assert np.array_equal(im[90,25],[255,255,255])
    assert np.array_equal(im[70,25],[255,0,0])
    assert np.array_equal(im[50,25],[255,255,255])
    np.testing.assert_array_equal(ann.df.to_numpy().ravel(),[2.,4.])


@pytest.mark.parametrize('baseline,expected',[('min',(2.,4.)),('max',(2.,4.)),(1,(1.,4.))])
def test_baseline_resolution_and_explicit_extension(baseline,expected):
    ann=ts.anno_barplot([2.,4.],baseline=baseline,extend=0)
    assert ann._range()[1:]==expected
    padded=ts.anno_barplot([2.,4.],baseline=1,extend=.1)
    assert padded._range()[1:]==pytest.approx((1.,4.3))


def test_multiseries_beside_offsets_lengths_from_baseline_and_stacked_rejects_ambiguity():
    ann=ts.anno_barplot([[1.,2.]],beside=True,baseline=3,extend=0)
    assert ann._range()[1:]==(3.,5.)
    with pytest.raises(ValueError,match='stacked|baseline'):
        ts.anno_barplot([[1.,2.]],baseline=3)


def test_explicit_attach_false_creates_internal_series_gaps_but_omitted_preserves_native():
    kwargs=dict(beside=True,bar_width=.6,axis=False,border=False,colors=['red','blue'])
    default=pixels(ts.anno_barplot([[1.,1.]],**kwargs))
    joined=pixels(ts.anno_barplot([[1.,1.]],attach=True,**kwargs))
    separate=pixels(ts.anno_barplot([[1.,1.]],attach=False,**kwargs))
    np.testing.assert_array_equal(default,joined)
    assert not np.array_equal(joined,separate)
    assert np.array_equal(separate[50,24],[255,255,255])
    assert not np.array_equal(joined[50,24],[255,255,255])


def test_number_gp_rotation_offset_bind_to_ids_and_export(tmp_path):
    values=pd.Series([1.,2.],index=['a','b'])
    ann=ts.anno_barplot(values,add_numbers=True,numbers_gp={'col':['red','blue'],'fontsize':[8,12],'fontface':['bold','italic']},numbers_rot=30,numbers_offset=2,axis=False)
    h=ts.Heatmap(pd.DataFrame([[1.,2.]],columns=['a','b']),column_order=[1,0],top_annotation=ann,z_score=False,dpi=96)
    import xml.etree.ElementTree as ET
    for ext in ('svg','png','pdf'):h.save(tmp_path/('numbers.'+ext))
    nodes={e.text:e.attrib for e in ET.parse(tmp_path/'numbers.svg').getroot().iter() if e.tag.endswith('text') and 'rotate(-30' in e.attrib.get('transform','')}
    assert nodes['1']['fill']=='#ff0000' and nodes['1']['font-weight']=='bold'
    assert nodes['2']['fill']=='#0000ff' and nodes['2']['font-style']=='italic'
    assert 'rotate(-30' in nodes['1']['transform']
    zero=scene(ts.anno_barplot([1.],add_numbers=True,numbers_offset=0,axis=False))
    shifted=scene(ts.anno_barplot([1.],add_numbers=True,numbers_offset=2,axis=False))
    a=next(o for o in zero._ops if o[0]=='text');b=next(o for o in shifted._ops if o[0]=='text')
    assert abs(a[2]-b[2])==pytest.approx(2*96/25.4)


@pytest.mark.parametrize('kw',[{'baseline':float('nan')},{'baseline':'wrong'},{'extend':-1},{'numbers_offset':-1},{'numbers_rot':float('inf')},{'attach':'yes'}])
def test_invalid_explicit_controls_reject(kw):
    with pytest.raises((ValueError,TypeError)):ts.anno_barplot([1.],**kw)


@pytest.mark.parametrize('baseline,expected',[('min',(0.,5.5)),('max',(-.5,5.))])
def test_named_baseline_expands_only_its_opposite_side_with_explicit_ylim(baseline,expected):
    ann=ts.anno_barplot([2.,4.],baseline=baseline,ylim=(0,5),extend=.1)
    assert ann._range()[1:]==pytest.approx(expected)


def test_explicit_extension_keeps_unit_sum_stacked_fraction_range():
    ann=ts.anno_barplot([[.2,.8],[.6,.4]],extend=.2)
    assert ann._range()[1:]==(0.,1.)


@pytest.mark.parametrize('side',['top','bottom','left','right'])
@pytest.mark.parametrize('reverse',[False,True])
def test_number_glyph_bounds_fit_all_sides_and_axis_directions(tmp_path,side,reverse):
    from tilesig.name_layout import envelope
    import xml.etree.ElementTree as ET
    ann=ts.anno_barplot([1.,2.],side=side,height=70,add_numbers=True,numbers_gp={'fontsize':16,'fontface':'italic'},numbers_rot=40,numbers_offset=4,axis=False,axis_param={'direction':'reverse' if reverse else 'normal'})
    h=ts.Heatmap([[1.,2.],[3.,4.]],annotations=[ann],z_score=False,dpi=96,row_cluster=False,col_cluster=False,show_rownames=False,show_colnames=False,show_heatmap_legend=False)
    path=tmp_path/(side+'.svg');h.save(path)
    root=ET.parse(path).getroot();canvas=list(map(float,root.attrib['viewBox'].split()))
    for e in root.iter():
        if not e.tag.endswith('text') or e.text not in ('1','2') or 'transform' not in e.attrib:continue
        node=dict(text=e.text,x=float(e.attrib['x']),y=float(e.attrib['y']),size=float(e.attrib['font-size']),anchor=e.attrib['text-anchor'],rotation=-40,italic=True)
        x0,y0,x1,y1=envelope(node,h._appearance.font_family)
        assert x0>=0 and y0>=0 and x1<=canvas[2] and y1<=canvas[3]


def test_implicit_data_still_aggregates_original_matrix_after_explicit_order(tmp_path):
    import xml.etree.ElementTree as ET
    ann=ts.anno_barplot(None,side='top',agg='avg',show_values=True,plot_color='red',height=80,show_border=False)
    h=ts.Heatmap(pd.DataFrame([[10.,30.],[20.,50.]],columns=['a','b']),row_order=[0,1],column_order=[1,0],top_annotation=ann,z_score=False,dpi=96,show_heatmap_legend=False)
    path=tmp_path/'implicit.svg';h.save(path)
    text={e.text for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')}
    assert {'15.0','40.0'}<=text
    np.testing.assert_array_equal(h._matrix_sorted,[[30.,10.],[50.,20.]])


def test_beside_nonzero_baseline_draws_lengths_from_common_origin():
    im=pixels(ts.anno_barplot([[1.,2.]],beside=True,baseline=3,ylim=(0,6),colors=['red','blue'],axis=False,border=False))
    assert np.array_equal(im[65,17],[255,255,255])
    assert np.array_equal(im[40,17],[255,0,0])
    assert np.array_equal(im[20,17],[255,255,255])
    assert np.array_equal(im[20,32],[0,0,255])


def test_explicit_number_style_draws_zero_label_without_changing_native_omission():
    styled=scene(ts.anno_barplot([0.],add_numbers=True,numbers_gp={'col':'red'},axis=False))
    original=scene(ts.anno_barplot([0.],show_values=True,axis=False))
    assert any(op[0]=='text' and op[3]=='0' for op in styled._ops)
    assert not any(op[0]=='text' and op[3]=='0' for op in original._ops)


@pytest.mark.parametrize('background,expected',[(True,[221,221,221]),(False,[255,255,255]),('#123456',[18,52,86])])
def test_background_alias_changes_native_raster(background,expected):
    im=pixels(ts.anno_barplot([1.],background=background,axis=False,border=False))
    np.testing.assert_array_equal(im[20,0],expected)
    with pytest.raises(TypeError,match='background'):
        ts.anno_barplot([1.],background=background,background_color='white')


@pytest.mark.parametrize('dpi',[96,192])
def test_row_width_is_physical_band_thickness(dpi,tmp_path):
    ann=ts.anno_barplot([1.,2.],which='row',width=12,axis=False)
    h=ts.Heatmap([[1.,2.],[3.,4.]],left_annotation=ann,z_score=False,row_cluster=False,col_cluster=False,dpi=dpi)
    h.save(tmp_path/('width-'+str(dpi)+'.svg'))
    assert h._annot_height(h.left_annotations[0])==pytest.approx(12*dpi/25.4)
    with pytest.raises(ValueError,match='width'):
        ts.anno_barplot([1.],which='column',width=12)
    with pytest.raises(TypeError,match='width|height'):
        ts.anno_barplot([1.],which='row',width=12,height=40)


def test_bar_stroke_gp_draws_independent_series_edges_in_native_pixels(tmp_path):
    base=ts.anno_barplot([[1.,1.]],colors=['red','blue'],axis=False,border=False)
    outlined=ts.anno_barplot([[1.,1.]],colors=['red','blue'],gp={'col':['green','yellow'],'lwd':3},axis=False,border=False)
    a=pixels(base);b=pixels(outlined)
    assert not np.array_equal(a,b)
    assert np.array_equal(b[70,10],[0,128,0])
    assert np.array_equal(b[20,10],[255,255,0])
    assert np.array_equal(b[70,25],[255,0,0])
    assert np.array_equal(b[20,25],[0,0,255])
    absent=pixels(ts.anno_barplot([[1.,1.]],colors=['red','blue'],gp={'col':None,'lwd':3},axis=False,border=False))
    np.testing.assert_array_equal(a,absent)
    ann=ts.anno_barplot([1.,2.],gp={'col':'green','lwd':2},axis=False)
    h=ts.Heatmap([[1.,2.]],top_annotation=ann,z_score=False,dpi=96)
    for fmt in ('svg','png','pdf'):h.save(tmp_path/('stroke.'+fmt))


def test_scalar_stroke_styles_follow_original_ids_after_reordering():
    ann=ts.anno_barplot(pd.Series([1.,1.],index=['a','b']),colors='red',gp={'col':['green','yellow'],'lwd':3},axis=False,border=False)
    ann.df=ann.df.iloc[::-1].copy()
    im=pixels(ann)
    np.testing.assert_array_equal(im[50,10],[255,255,0])
    np.testing.assert_array_equal(im[50,60],[0,128,0])
    plain=pixels(ts.anno_barplot([1.],colors='red',axis=False,border=False))
    zero=pixels(ts.anno_barplot([1.],colors='red',gp={'col':'green','lwd':0},axis=False,border=False))
    np.testing.assert_array_equal(plain,zero)


@pytest.mark.parametrize('direction',['up','down','left','right'])
@pytest.mark.parametrize('reverse',[False,True])
def test_background_true_paints_item_and_tick_grid_before_bars(direction,reverse):
    ann=ts.anno_barplot([.2,.2],background=True,axis=False,border=False,ylim=(0,1),colors='red',axis_param={'at':[.3],'direction':'reverse' if reverse else 'normal'})
    op=next(o for o in scene(ann,direction)._ops if o[0]=='image')
    image=np.asarray(Image.open(io.BytesIO(op[-1])).convert('RGB'))
    if direction in ('left','right'):image=image.transpose(1,0,2)
    invert=(direction in ('up','left'))!=reverse
    tick=70 if invert else 30
    np.testing.assert_array_equal(image[tick,0],[255,255,255])
    np.testing.assert_array_equal(image[100-tick,0],[221,221,221])
    np.testing.assert_array_equal(image[50,25],[255,255,255])
    np.testing.assert_array_equal(image[50,5],[221,221,221])
    endpoint=90 if invert else 10
    np.testing.assert_array_equal(image[endpoint,25],[255,0,0])


def test_background_color_extension_has_no_grid_and_split_panels_keep_grid_local():
    ann=ts.anno_barplot([.1,.1],background='#f0f0f0',axis=False,border=False,ylim=(0,1),axis_param={'at':[.3]})
    im=pixels(ann);np.testing.assert_array_equal(im[70,0],[240,240,240])
    ann=ts.anno_barplot([.1,.1],background=True,axis=False,border=False,ylim=(0,1),axis_param={'at':[.3]})
    sink=PdfSink(300,300);renderer=SimpleNamespace(style='legacy',_annot_height=lambda h:100,_appearance=Appearance(96))
    ann.draw(sink,100,150,50,[(0,1),(1,2)],10,'up',renderer)
    images=[op for op in sink._ops if op[0]=='image']
    assert len(images)==2 and images[1][1]-images[0][1]==60
    for op in images:
        image=np.asarray(Image.open(io.BytesIO(op[-1])).convert('RGB'))
        np.testing.assert_array_equal(image[70,0],[255,255,255])
        np.testing.assert_array_equal(image[50,25],[255,255,255])


def test_styled_number_padding_formats_same_cleaned_missing_values_as_drawing(tmp_path):
    ann=ts.anno_barplot([1.,np.nan],add_numbers=True,numbers_format=lambda v:str(int(v)),numbers_gp={'col':'red'},axis=False)
    h=ts.Heatmap([[1.,2.]],top_annotation=ann,z_score=False,dpi=96,show_heatmap_legend=False)
    for fmt in ('svg','png','pdf'):h.save(tmp_path/('missing-numbers.'+fmt))
    import xml.etree.ElementTree as ET
    nodes=[e for e in ET.parse(tmp_path/'missing-numbers.svg').getroot().iter() if e.tag.endswith('text') and e.attrib.get('fill')=='#ff0000']
    assert {'0','1'}<={e.text for e in nodes}
    assert pd.isna(ann.df.iloc[1,0])

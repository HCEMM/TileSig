"""User-requested continuous-legend geometry, rounded ticks and customization."""
import xml.etree.ElementTree as ET
import numpy as np
import pytest
import tilesig as ts
from tilesig.style import Appearance


@pytest.mark.parametrize('lo,hi,expected',[
    (-3.2,3.2,[-3,-1.5,0,1.5,3]),(-2.5,2.5,[-2.5,0,2.5]),
    (-2.06,2.06,[-2,-1,0,1,2]),(0,3.2,[0,1.5,3]),(-12.3,12.3,[-12,-6,0,6,12])])
def test_default_ticks_are_inner_rounded_and_even(lo,hi,expected):
    from tilesig.legend_ticks import nice_ticks
    np.testing.assert_allclose(nice_ticks(lo,hi),expected)


@pytest.mark.parametrize('lo,hi',[(0,.0032),(5.12,5.18),(1e6+.1,1e6+.3)])
def test_narrow_scales_keep_distinct_honest_labels(lo,hi):
    lg=ts.Legend(col_fun=ts.colorRamp2([lo,hi],['blue','red']))
    l=lg._layout(Appearance(96))
    labels=[n['text'] for n in l['nodes']]
    assert len(labels)>=2 and len(labels)==len(set(labels))


@pytest.mark.parametrize('direction',['vertical','horizontal'])
def test_grey_bands_are_inside_full_cross_section_without_any_connector(direction,tmp_path):
    lg=ts.Legend(col_fun=ts.colorRamp2([-3.2,0,3.2],['blue','white','red']),direction=direction)
    a=Appearance(96);l=lg._layout(a);key=next(k for k in l['keys'] if 'gradient' in k)
    assert len(l['ticks'])==5 and not l['lines']
    for mark in l['ticks']:
        assert key['x']-1e-8<=mark['x'] and mark['x']+mark['w']<=key['x']+key['w']+1e-8
        assert key['y']-1e-8<=mark['y'] and mark['y']+mark['h']<=key['y']+key['h']+1e-8
    for fmt in ('png','pdf','svg'):lg.save(tmp_path/f'inside.{fmt}',dpi=96)
    root=ET.parse(tmp_path/'inside.svg').getroot()
    marks=[e for e in root.iter() if e.tag.endswith('rect') and e.get('fill')=='#e6e6e6']
    assert len(marks)==5
    assert not any(e.tag.endswith('line') for e in root.iter())


def test_explicit_precision_highlight_tick_color_and_border_are_independent(tmp_path):
    lg=ts.Legend(col_fun=ts.colorRamp2([-3.2,0,3.2],['blue','white','red']),at=[-3,0,3],
        label_format='.2f',labels_gp={'fontface':['plain','bold','plain'],'col':['black','purple','black']},
        tick_color='#ffeeaa',tick_width=1,border='blue')
    path=tmp_path/'custom.svg';lg.save(path,dpi=96)
    root=ET.parse(path).getroot();text={e.text:e for e in root.iter() if e.tag.endswith('text')}
    assert set(text)=={'-3.00','0.00','3.00'}
    assert text['0.00'].get('font-weight')=='bold' and text['0.00'].get('fill')=='#800080'
    assert sum(e.tag.endswith('rect') and e.get('fill')=='#ffeeaa' for e in root.iter())==3
    assert any(e.get('stroke')=='#0000ff' for e in root.iter() if e.tag.endswith('rect'))


@pytest.mark.parametrize('direction',['vertical','horizontal'])
def test_crowded_custom_labels_keep_true_positions_without_overlap(direction):
    vals=np.array([0,.001,.5,1.]);lg=ts.Legend(col_fun=ts.colorRamp2([0,1],['white','red']),
        at=vals,labels=['LOW','near low','middle','HIGH'],direction=direction)
    a=Appearance(96);l=lg._layout(a);key=l['keys'][0]
    nodes={n['text']:n for n in l['nodes']}
    # Measured glyph centers stay at their real scale coordinate; a second lane
    # resolves nearby labels instead of changing their numeric position.
    from tilesig.legends import _bounds
    boxes=[_bounds(n,a) for n in nodes.values()]
    for i,b in enumerate(boxes):
        for other in boxes[i+1:]:assert min(b[2],other[2])<=max(b[0],other[0]) or min(b[3],other[3])<=max(b[1],other[1])
    for value,label in zip(vals,['LOW','near low','middle','HIGH']):
        b=_bounds(nodes[label],a)
        actual=(b[1]+b[3])/2 if direction=='vertical' else (b[0]+b[2])/2
        offset=key['gradient_offset']
        expected=key['y']+offset+(1-value)*(key['h']-2*offset) if direction=='vertical' else key['x']+offset+value*(key['w']-2*offset)
        assert actual==pytest.approx(expected)


def test_heatmap_and_continuous_annotation_share_formatting_and_preserve_scale(tmp_path):
    ha=ts.HeatmapAnnotation(Score=[0.,1.,2.],annotation_legend_param={'Score':{'at':[0,1,2],'label_format':'.2f'}})
    p=ts.Heatmap([[-3.2,0,3.2]],z_score=False,row_cluster=False,col_cluster=False,
        vmin=-3.2,vmax=3.2,top_annotation=ha,dpi=96,heatmap_legend_param={'label_format':'.1f'})
    p.save(tmp_path/'heatmap.svg');l=p._last_layout
    objects={lg.title:lg for kind,lg,_ in l['legend_objects']}
    labels=lambda lg:[n['text'] for n in lg._layout(p._appearance)['nodes'] if n['text']!=lg.title]
    assert '3.0' in labels(objects['matrix']) and '2.00' in labels(objects['Score'])
    assert p.vmin==-3.2 and p.vmax==3.2


def test_invalid_new_legend_parameters_fail_clearly():
    ramp=ts.colorRamp2([0,1],['white','red'])
    for kwargs in ({'label_format':object()},{'tick_width':-1},{'tick_color':'not-a-color'}):
        with pytest.raises((TypeError,ValueError)):ts.Legend(col_fun=ramp,**kwargs)

@pytest.mark.parametrize('direction',['vertical','horizontal'])
@pytest.mark.parametrize('width',[.5,30,1000])
def test_tick_painted_stroke_is_fully_inside_gradient(direction,width):
    lg=ts.Legend(col_fun=ts.colorRamp2([0,1],['white','red']),at=[0,.5,1],direction=direction,tick_width=width)
    a=Appearance(96);l=lg._layout(a);key=l['keys'][0]
    assert len(l['ticks'])==3
    for mark in l['ticks']:
        assert mark['x']>=key['x']-1e-8 and mark['y']>=key['y']-1e-8
        assert mark['x']+mark['w']<=key['x']+key['w']+1e-8
        assert mark['y']+mark['h']<=key['y']+key['h']+1e-8


def test_automatic_narrow_ticks_do_not_reject_their_own_roundoff():
    lg=ts.Legend(col_fun=ts.colorRamp2([.877,.8774],['blue','red']))
    assert lg._layout(Appearance(96))['nodes']
    # Only generated values may be clipped for floating point tolerance.
    with pytest.raises(ValueError):ts.Legend(col_fun=lg.col_fun,at=[.8775])._layout(Appearance(96))


@pytest.mark.parametrize('lo,hi',[(1e16,1e16+2),(0,np.nextafter(0.,1.))])
def test_automatic_ticks_use_only_distinct_representable_values(lo,hi):
    from tilesig.legend_ticks import nice_ticks
    values=nice_ticks(lo,hi)
    assert len(values)>=2 and len(values)==len(np.unique(values))
    assert values.min()>=lo and values.max()<=hi


def test_legend_rounding_does_not_change_existing_annotation_axis_ticks():
    # The general axis helper is also used by integer oncoPrint counts.
    # Only continuous color legends receive the new rounded 3/5 policy.
    from tilesig.appearance import nice_ticks as axis_ticks
    np.testing.assert_array_equal(axis_ticks(0,3,n=3),[0,1,2,3])


@pytest.mark.parametrize('direction',['vertical','horizontal'])
@pytest.mark.parametrize('dpi',[96,300])
def test_default_bands_keep_six_steps_across_bar_thicknesses(direction,dpi):
    a=Appearance(dpi);ramp=ts.colorRamp2([-3.2,0,3.2],['blue','white','red'])
    for cross_mm in (2,4,8):
        key='grid_width' if direction=='vertical' else 'grid_height'
        lg=ts.Legend(col_fun=ramp,direction=direction,**{key:cross_mm})
        l=lg._layout(a);mark=l['ticks'][0]
        length=mark['w' if direction=='vertical' else 'h']
        assert length==pytest.approx(a.mm(cross_mm))
        assert l['tick_stroke_width']==pytest.approx(6*l['keys'][0]['gradient_step'])


@pytest.mark.parametrize('direction',['vertical','horizontal'])
def test_explicit_tick_dimensions_keep_physical_size_when_bar_changes(direction):
    a=Appearance(96);ramp=ts.colorRamp2([-3.2,0,3.2],['blue','white','red'])
    for cross_mm in (4,8):
        key='grid_width' if direction=='vertical' else 'grid_height'
        lg=ts.Legend(col_fun=ramp,direction=direction,tick_length=.8,tick_width=.5,**{key:cross_mm})
        l=lg._layout(a);length=l['ticks'][0]['w' if direction=='vertical' else 'h']
        assert length==pytest.approx(a.mm(.8))
        assert l['tick_stroke_width']==pytest.approx(a.pt(.5))


def test_explicit_and_automatic_tick_dimensions_can_be_selected_independently():
    a=Appearance(96);ramp=ts.colorRamp2([0,1],['white','red'])
    lg=ts.Legend(col_fun=ramp,grid_width=8,tick_width=.5)
    l=lg._layout(a)
    assert l['ticks'][0]['w']==pytest.approx(a.mm(8))
    assert l['tick_stroke_width']==pytest.approx(a.pt(.5))
    lg=ts.Legend(col_fun=ramp,grid_width=8,tick_length=2)
    layout=lg._layout(a)
    assert layout['tick_stroke_width']==pytest.approx(6*layout['keys'][0]['gradient_step'])


def test_automatic_tick_sizes_follow_later_bar_resize_without_changing_values():
    a=Appearance(96);ramp=ts.colorRamp2([-3.2,0,3.2],['blue','white','red'])
    lg=ts.Legend(col_fun=ramp);before=lg._layout(a);lg.grid_width=8;after=lg._layout(a)
    assert before['tick_stroke_width']==pytest.approx(6*before['keys'][0]['gradient_step'])
    assert after['tick_stroke_width']==pytest.approx(before['tick_stroke_width'])
    assert before['ticks'][0]['w']==pytest.approx(a.mm(4))
    assert after['ticks'][0]['w']==pytest.approx(a.mm(8))
    np.testing.assert_array_equal(before['keys'][0]['gradient'],after['keys'][0]['gradient'])
    assert [n['text'] for n in before['nodes']]==[n['text'] for n in after['nodes']]


@pytest.mark.parametrize('direction',['vertical','horizontal'])
@pytest.mark.parametrize('cross_mm',[2,4,8,.5])
def test_bands_are_flush_across_full_width_including_very_thin_bars(direction,cross_mm):
    a=Appearance(96);key='grid_width' if direction=='vertical' else 'grid_height'
    lg=ts.Legend(col_fun=ts.colorRamp2([-2.5,0,2.5],['blue','white','red']),direction=direction,
                 title='flush',title_position='leftcenter-rot',**{key:cross_mm})
    l=lg._layout(a);bar=l['keys'][0]
    assert len(l['ticks'])==3 and not l['lines']
    for mark in l['ticks']:
        assert mark['x']>=bar['x']-1e-8 and mark['y']>=bar['y']-1e-8
        assert mark['x']+mark['w']<=bar['x']+bar['w']+1e-8
        assert mark['y']+mark['h']<=bar['y']+bar['h']+1e-8
        if direction=='vertical':
            assert mark['x']==bar['x'] and mark['w']==bar['w']
        else:
            assert mark['y']==bar['y'] and mark['h']==bar['h']
    assert l['tick_stroke_width']==pytest.approx(6*bar['gradient_step'])

@pytest.mark.parametrize('direction',['vertical','horizontal'])
@pytest.mark.parametrize('cross_mm',[2,4,8])
def test_legacy_physical_tick_dimensions_keep_step_padding_and_label_gap(direction,cross_mm):
    # ComplexHeatmap 2.18 direct grid metrics: r-metrics.tsv; 2 R points use
    # 72.27/in, while grid lwd=1 is 1/96 inch (0.75 PostScript pt).
    a=Appearance(300);opts={'grid_width':cross_mm,'legend_height':24} if direction=='vertical' else {'grid_height':cross_mm,'legend_width':40}
    lg=ts.Legend(col_fun=ts.colorRamp2([-2.5,0,2.5],['blue','white','red']),at=[-2.5,0,2.5],direction=direction,tick_length=.8,tick_width=.75,**opts)
    l=lg._layout(a);bar=l['keys'][0];offset=5*bar['gradient_step']+a.pt(.75)/2
    assert l['tick_stroke_width']==pytest.approx(a.pt(.75))
    for mark in l['ticks']:assert mark['w' if direction=='vertical' else 'h']==pytest.approx(a.mm(.8))
    axis='y' if direction=='vertical' else 'x';size='h' if direction=='vertical' else 'w'
    centers=sorted(set(m[axis]+m[size]/2 for m in l['ticks']))
    assert centers[0]-bar[axis]==pytest.approx(offset)
    assert bar[axis]+bar[size]-centers[-1]==pytest.approx(offset)
    from tilesig.legends import _bounds
    boxes=[_bounds(n,a) for n in l['nodes']]
    gap=min(b[0] for b in boxes)-(bar['x']+bar['w']) if direction=='vertical' else min(b[1] for b in boxes)-(bar['y']+bar['h'])
    assert gap==pytest.approx(a.mm(1))


def test_r_default_vertical_height_and_font_dependent_minimum():
    a=Appearance(300);ramp=ts.colorRamp2([-2.5,0,2.5],['blue','white','red'])
    small=ts.Legend(col_fun=ramp,at=[-2.5,0,2.5])._layout(a)
    large=ts.Legend(col_fun=ramp,at=[-2.5,-1,0,1,2.5],labels_gp={'fontsize':20})._layout(a)
    assert small['keys'][0]['h']==pytest.approx(a.mm(21.1))
    assert large['keys'][0]['h']>small['keys'][0]['h']


def test_r_horizontal_automatic_width_grows_for_long_labels():
    a=Appearance(300);ramp=ts.colorRamp2([-2.5,0,2.5],['blue','white','red'])
    small=ts.Legend(col_fun=ramp,at=[-2.5,0,2.5],direction='horizontal')._layout(a)
    large=ts.Legend(col_fun=ramp,at=[-2.5,0,2.5],labels=['minimum value','central value','maximum value'],direction='horizontal')._layout(a)
    assert large['keys'][0]['w']>small['keys'][0]['w']


@pytest.mark.parametrize('direction',['vertical','horizontal'])
def test_color_bar_keeps_equal_steps_and_true_domain_without_changing_mapping(direction,tmp_path):
    a=Appearance(96);ramp=ts.colorRamp2([-3.2,0,3.2],['blue','white','red']);values=np.array([-3.2,-3,0,3,3.2])
    before=ramp(values,bytes=True).copy()
    lg=ts.Legend(col_fun=ramp,direction=direction);l=lg._layout(a);bar=l['keys'][0]
    span=bar['h' if direction=='vertical' else 'w']
    assert bar['gradient_step']==pytest.approx(span/256)
    assert bar['gradient_offset']==pytest.approx(8*span/256)
    assert bar['gradient_values'][0]==-3.2 and bar['gradient_values'][-1]==3.2
    lg.save(tmp_path/'caps.svg',dpi=96)
    rects=[e for e in ET.parse(tmp_path/'caps.svg').getroot().iter() if e.tag.endswith('rect')]
    assert len(rects)==256+5
    np.testing.assert_array_equal(ramp(values,bytes=True),before)
    assert [n['text'] for n in l['nodes']]==['-3','-1.5','0','1.5','3']

@pytest.mark.parametrize('direction',['vertical','horizontal'])
@pytest.mark.parametrize('dpi',[96,300])
def test_band_thickness_uses_six_steps_in_both_orientations(direction,dpi):
    a=Appearance(dpi);ramp=ts.colorRamp2([-2.5,0,2.5],['blue','white','red'])
    for mm,length,width in ((2,.8,.75),(4,.8,.75),(8,1.2,1.0)):
        dimension='grid_width' if direction=='vertical' else 'grid_height'
        l=ts.Legend(col_fun=ramp,direction=direction,**{dimension:mm})._layout(a)
        assert l['ticks'][0]['w' if direction=='vertical' else 'h']==pytest.approx(a.mm(mm))
        assert l['tick_stroke_width']==pytest.approx(6*l['keys'][0]['gradient_step'])

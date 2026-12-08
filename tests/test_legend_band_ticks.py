"""User-specified full-width grey markers: six strips thick, five-strip margins."""
import xml.etree.ElementTree as ET
import numpy as np
import pytest
import tilesig as ts
from tilesig.style import Appearance


@pytest.mark.parametrize('direction',['vertical','horizontal'])
@pytest.mark.parametrize('dpi',[96,300])
def test_six_step_bands_span_every_bar_width_with_five_step_end_margins(direction,dpi):
    a=Appearance(dpi)
    for mm in (2,4,8):
        dim={'grid_width':mm,'legend_height':24} if direction=='vertical' else {'grid_height':mm,'legend_width':40}
        lg=ts.Legend(col_fun=ts.colorRamp2([-2.5,0,2.5],['blue','white','red']),direction=direction,**dim)
        l=lg._layout(a);bar=l['keys'][0];marks=l['ticks']
        assert lg.tick_color=='#e6e6e6' and len(marks)==3 and not l['lines']
        axis,span=('y','h') if direction=='vertical' else ('x','w')
        cross,cross_span=('x','w') if direction=='vertical' else ('y','h')
        step=bar[span]/256
        for mark in marks:
            assert mark[cross]==pytest.approx(bar[cross])
            assert mark[cross_span]==pytest.approx(bar[cross_span])
            assert mark[span]==pytest.approx(6*step)
        starts=sorted(m[axis]-bar[axis] for m in marks)
        np.testing.assert_allclose(starts,[5*step,125*step,245*step])
        assert bar[span]-starts[-1]-marks[-1][span]==pytest.approx(5*step)


@pytest.mark.parametrize('direction',['vertical','horizontal'])
def test_five_rounded_bands_are_symmetric_without_losing_true_domain_or_color_mapping(direction):
    a=Appearance(300);ramp=ts.colorRamp2([-3.2,0,3.2],['blue','white','red']);values=np.array([-3.2,-3,-1.5,0,1.5,3,3.2]);before=ramp(values,bytes=True).copy()
    l=ts.Legend(col_fun=ramp,direction=direction)._layout(a);bar=l['keys'][0]
    axis,span=('y','h') if direction=='vertical' else ('x','w')
    step=bar[span]/256;centers=sorted(m[axis]+m[span]/2-bar[axis] for m in l['ticks'])
    np.testing.assert_allclose(centers,np.array([8,68,128,188,248])*step)
    assert [n['text'] for n in l['nodes']]==['-3','-1.5','0','1.5','3']
    np.testing.assert_array_equal(ramp(values,bytes=True),before)
    assert bar['gradient_values'][0]==-3.2 and bar['gradient_values'][-1]==3.2
    # Interpolation knots retain the numeric meaning beneath every band, even
    # when rounded outer labels lie inside the true color domain.
    np.testing.assert_allclose(np.interp(np.array([8,68,128,188,248])/256,bar['value_positions'],bar['position_values']),[-3,-1.5,0,1.5,3])


@pytest.mark.parametrize('direction',['vertical','horizontal'])
def test_grey_bands_export_once_per_label_in_all_native_formats(direction,tmp_path):
    lg=ts.Legend(col_fun=ts.colorRamp2([-2.5,0,2.5],['blue','white','red']),direction=direction)
    for fmt in ('png','pdf','svg'):lg.save(tmp_path/f'band.{fmt}',dpi=96)
    root=ET.parse(tmp_path/'band.svg').getroot()
    marks=[e for e in root.iter() if e.tag.endswith('rect') and e.get('fill')=='#e6e6e6']
    assert len(marks)==3
    assert not any(e.tag.endswith('line') for e in root.iter())


@pytest.mark.parametrize('kwargs',[{'tick_width':0},{'tick_length':0}])
def test_zero_still_hides_bands(kwargs):
    lg=ts.Legend(col_fun=ts.colorRamp2([0,1],['blue','red']),**kwargs)
    assert not lg._layout(Appearance(96))['ticks']

@pytest.mark.parametrize('positions',[[0],[1],[.123,.5,.999],[0,.25,.5,.75,1],[.8,.2]])
def test_relative_positions_accept_one_to_five_three_decimal_values(positions):
    lg=ts.Legend(col_fun=ts.colorRamp2([-2.5,0,2.5],['blue','white','red']),tick_positions=positions)
    a=Appearance(300);l=lg._layout(a);bar=l['keys'][0];step=bar['h']/256
    assert len(l['ticks'])==len(positions)
    for pos,mark in zip(positions,l['ticks']):
        center=mark['y']+mark['h']/2-bar['y']
        assert center==pytest.approx((8+(1-pos)*240)*step)
    expected=-2.5+5*np.asarray(positions)
    np.testing.assert_allclose([float(n['text']) for n in l['nodes']],expected)


@pytest.mark.parametrize('positions',[[],[0,.1,.2,.3,.4,1],[-.001],[1.001],[.1234],[float('nan')],[float('inf')],[.5,.5],.5,'0.5',[True]])
def test_invalid_relative_positions_fail_clearly(positions):
    with pytest.raises((ValueError,TypeError)):
        ts.Legend(col_fun=ts.colorRamp2([0,1],['blue','red']),tick_positions=positions)


def test_relative_positions_cannot_conflict_with_numeric_breaks_or_distances():
    ramp=ts.colorRamp2([0,1],['blue','red'])
    for kwargs in ({'at':[0,1]},{'break_dist':[1]}):
        with pytest.raises(ValueError):ts.Legend(col_fun=ramp,tick_positions=[0,1],**kwargs)


def test_custom_step_thickness_and_color_keep_full_span_and_five_step_margins(tmp_path):
    lg=ts.Legend(col_fun=ts.colorRamp2([0,1],['blue','red']),tick_positions=[0,.5,1],tick_thickness=10,tick_color='#123456ff')
    a=Appearance(96);l=lg._layout(a);bar=l['keys'][0];step=bar['h']/256
    starts=sorted(mark['y']-bar['y'] for mark in l['ticks'])
    np.testing.assert_allclose(starts,[5,123,241]*np.array(step))
    for mark in l['ticks']:
        assert mark['w']==bar['w'] and mark['h']==pytest.approx(10*step)
    lg.save(tmp_path/'custom.svg',dpi=96)
    assert sum(e.get('fill')=='#123456' for e in ET.parse(tmp_path/'custom.svg').getroot().iter())==3


@pytest.mark.parametrize('thickness',[-1,247,float('nan'),float('inf')])
def test_invalid_step_thickness_fails_clearly(thickness):
    with pytest.raises(ValueError):ts.Legend(col_fun=ts.colorRamp2([0,1],['blue','red']),tick_thickness=thickness)


def test_heatmap_and_annotation_forward_positions_color_and_step_thickness(tmp_path):
    params={'tick_positions':[0,.2,.6,1],'tick_thickness':8,'tick_color':'#123456ff','label_format':'.2f'}
    ha=ts.HeatmapAnnotation(Score=[0.,1.,2.],annotation_legend_param={'Score':params})
    p=ts.Heatmap([[-2.5,0,2.5]],z_score=False,row_cluster=False,col_cluster=False,vmin=-2.5,vmax=2.5,top_annotation=ha,dpi=96,heatmap_legend_param=params)
    p.save(tmp_path/'heatmap.svg')
    objects={lg.title:lg for _,lg,_ in p._last_layout['legend_objects']}
    for name in ('matrix','Score'):
        lg=objects[name];l=lg._layout(p._appearance)
        assert len(l['ticks'])==4 and lg.tick_color=='#123456'
        assert l['tick_stroke_width']==pytest.approx(8*l['keys'][0]['gradient_step'])
        np.testing.assert_array_equal(lg.tick_positions,[0,.2,.6,1])
    assert (p.vmin,p.vmax)==(-2.5,2.5)


def test_step_and_point_thickness_units_cannot_be_ambiguous():
    with pytest.raises(ValueError):ts.Legend(col_fun=ts.colorRamp2([0,1],['blue','red']),tick_thickness=6,tick_width=1)

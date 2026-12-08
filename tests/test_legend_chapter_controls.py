"""Legend scale, mapping and attachment contracts exercised by Chapter 5."""
import numpy as np
import pytest
import tilesig as ts
from tilesig.style import Appearance


def ramp():
    return ts.colorRamp2([0,2,10],['#245a81','#ffffff','#b77932'])


def gradient(legend):
    layout=legend._layout(Appearance(96))
    return layout,next(k for k in layout['keys'] if 'gradient' in k)


@pytest.mark.parametrize('direction',['horizontal','vertical'])
def test_decreasing_breaks_reverse_gradient_and_numeric_positions(direction):
    mapping=ramp();before=mapping([0,2,10],bytes=True).copy()
    layout,key=gradient(ts.Legend(col_fun=mapping,at=[10,2,0],direction=direction))
    assert key['gradient_values'][0]==10 and key['gradient_values'][-1]==0
    nodes={n['text']:n for n in layout['nodes']}
    assert nodes['0']['x']>nodes['10']['x'] if direction=='horizontal' else nodes['0']['y']<nodes['10']['y']
    np.testing.assert_array_equal(before,mapping([0,2,10],bytes=True))
    np.testing.assert_array_equal(key['gradient'][0],mapping([10],bytes=True)[0])


@pytest.mark.parametrize('reverse',[False,True])
def test_scalar_break_distance_matches_explicit_equal_intervals(reverse):
    at=[0,2,10] if not reverse else [10,2,0]
    _,one=gradient(ts.Legend(col_fun=ramp(),at=at,break_dist=1))
    _,vector=gradient(ts.Legend(col_fun=ramp(),at=at,break_dist=[1,1]))
    np.testing.assert_allclose(one['gradient_values'],vector['gradient_values'])


@pytest.mark.parametrize('distance',[0,-1,float('nan'),[1],[1,0],[1,2,3]])
def test_invalid_break_distances_have_clear_error(distance):
    with pytest.raises(ValueError,match='break_dist'):
        gradient(ts.Legend(col_fun=ramp(),at=[0,2,10],break_dist=distance))


@pytest.mark.parametrize('continuous',[False,True])
def test_boolean_border_selects_black_without_affecting_tick_colour(continuous):
    options={'col_fun':ramp()} if continuous else {'labels':['Observed'],'colors':['#245a81']}
    legend=ts.Legend(**options,border=True,tick_color='#739dff')
    assert legend.border=='#000000' and legend.tick_color=='#739dff'


@pytest.mark.parametrize('padding',[-1,float('nan'),float('inf')])
def test_measure_rejects_invalid_padding(padding):
    packed=ts.packLegend(ts.Legend(labels=['A'],colors=['#245a81']))
    with pytest.raises(ValueError,match='padding_mm'):
        packed.measure(padding_mm=padding)


@pytest.mark.parametrize('reverse',[False,True])
def test_discrete_mapping_legend_preserves_selected_colours_and_missing(reverse):
    mapping=ramp();at=[0,2,10] if not reverse else [10,2,0]
    legend=ts.color_mapping_legend(mapping,at=at,labels=['First','Second','Third'],
        color_bar='discrete',show_na=True,na_label='Unavailable')
    assert legend.col_fun is None
    assert legend.labels==['First','Second','Third','Unavailable']
    np.testing.assert_array_equal(ts.map_to_colors(mapping,at,hex=True),legend.colors[:3])
    assert legend.colors[-1]==ts.map_to_colors(mapping,[np.nan],hex=True)[0]
    assert ts.color_mapping_legend(mapping).col_fun is mapping


def test_unknown_mapping_legend_mode_rejected():
    with pytest.raises(ValueError,match='color_bar'):
        ts.color_mapping_legend(ramp(),color_bar='binned-ish')


@pytest.mark.parametrize('at',[[-1,2,10],[0,2,11],[0,float('nan'),10],[]])
def test_discrete_continuous_scale_rejects_outside_or_missing_breaks(at):
    with pytest.raises(ValueError,match='break|range|scale'):
        ts.color_mapping_legend(ramp(),color_bar='discrete',at=at)


@pytest.mark.parametrize('merge',[False,True])
def test_extra_legends_have_requested_sides_and_ignore_automatic_visibility(tmp_path,merge):
    extra=ts.Legend(labels=['Pilot'],colors=['#245a81'],title='Manual matrix key')
    annotation=ts.Legend(labels=['Recovered'],colors=['#b77932'],title='Manual track key')
    p=ts.Heatmap([[0.,1.],[2.,3.]],z_score=False,row_cluster=False,col_cluster=False,dpi=96,
        show_heatmap_legend=False,heatmap_legend_side='left',annotation_legend_side='bottom',
        heatmap_legend_list=[extra],annotation_legend_list=[annotation],merge_legends=merge)
    p.save(tmp_path/'attached.svg')
    objects={lg.title:(kind,side) for kind,lg,side in p._last_layout['legend_objects']}
    assert objects=={'Manual matrix key':('heatmap','left'),
        'Manual track key':('annotation','left' if merge else 'bottom')}
    assert p._matrix_sorted.tolist()==[[0.,1.],[2.,3.]]
    assert extra.direction=='vertical' and annotation.direction=='vertical'
    assert ts.draw_heatmap_legend(p).legends[0].title=='Manual matrix key'


@pytest.mark.parametrize('options',[
    {'heatmap_legend_list':['bad']},{'annotation_legend_list':'bad'},{'merge_legends':'yes'}])
def test_invalid_manual_legend_controls_fail_clearly(options):
    with pytest.raises((ValueError,TypeError),match='legend'):
        ts.Heatmap([[1.]],z_score=False,**options)._compute_layout()


def test_automatic_discrete_legend_keeps_same_numeric_matrix(tmp_path):
    mapping=ramp();matrix=np.array([[0.,2.,10.]])
    p=ts.Heatmap(matrix,col=mapping,z_score=False,row_cluster=False,col_cluster=False,dpi=96,
        heatmap_legend_param={'color_bar':'discrete','at':[0,2,10],'show_na':True})
    p.save(tmp_path/'discrete.svg')
    legend=p._last_layout['legend_objects'][0][1]
    assert legend.col_fun is None and len(legend.labels)==4
    np.testing.assert_array_equal(p._matrix_sorted,matrix)


def test_manual_legends_survive_composition_copy_and_deduplicate(tmp_path):
    legend=ts.Legend(labels=['Manual'],colors=['#245a81'],title='Shared manual')
    p=ts.Heatmap([[0.,1.],[2.,3.]],name='First',z_score=False,row_cluster=False,col_cluster=False,dpi=96,
        heatmap_legend_list=[legend],show_heatmap_legend=False)
    q=ts.copy_all(p);q.heatmap_name='Second'
    group=ts.HeatmapList(p,q);ts.copy_all(group).save(tmp_path/'shared.svg')
    assert (tmp_path/'shared.svg').read_text().count('Shared manual</text>')==1


@pytest.mark.parametrize('distinct_domain',[False,True])
def test_composed_automatic_keys_compare_visible_title_and_domain_not_source_name(tmp_path,distinct_domain):
    options=dict(z_score=False,row_cluster=False,col_cluster=False,dpi=96,
        vmin=0,vmax=3,heatmap_legend_param={'title':'Shared scale','at':[0,3]})
    a=ts.Heatmap([[0.,1.],[2.,3.]],name='First',**options)
    b=ts.Heatmap([[0.,1.],[2.,3.]],name='Second',**{**options,'vmax':6 if distinct_domain else 3})
    group=ts.HeatmapList(a,b);group.save(tmp_path/'composed.svg')
    legends=[lg for scene in group._shared_legend_scenes for lg in scene['packed'].legends]
    assert len(legends)==(2 if distinct_domain else 1)


@pytest.mark.parametrize('distance',[1e308,[1e308,1e308]])
def test_large_finite_break_distances_preserve_equal_interval_geometry(distance):
    _,expected=gradient(ts.Legend(col_fun=ramp(),at=[0,2,10],break_dist=1))
    actual_layout,actual=gradient(ts.Legend(col_fun=ramp(),at=[0,2,10],break_dist=distance))
    np.testing.assert_allclose(actual['gradient_values'],expected['gradient_values'])
    assert all(np.isfinite([n['x'],n['y']]).all() for n in actual_layout['nodes'])


@pytest.mark.parametrize('factory',[ts.anno_points,ts.anno_lines])
@pytest.mark.parametrize('side',['top','bottom','left','right'])
@pytest.mark.parametrize('border',[False,True])
def test_complex_track_frame_is_drawn_once_per_slice(factory,side,border):
    import pandas as pd
    import xml.etree.ElementTree as ET
    row=side in ('left','right')
    track=factory(pd.Series([1.,2.,3.],index=['0','1','2']),
        which='row' if row else 'column',border=border,axis=False)
    annotation=(ts.rowAnnotation if row else ts.HeatmapAnnotation)(Load=track,
        **{'annotation_width' if row else 'annotation_height':12})
    p=ts.Heatmap(np.arange(9).reshape(3,3),z_score=False,row_cluster=False,col_cluster=False,
        dpi=96,show_heatmap_legend=False,cluster_border_width=0,
        **{side+'_annotation':annotation})
    root=ET.fromstring(ts.draw(p))
    frames=[n for n in root.iter() if n.tag.endswith('rect') and n.get('fill')=='none']
    assert len(frames)==int(border)

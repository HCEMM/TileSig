"""Native decoration geometry and lifecycle exercised by Chapter 6."""
from io import StringIO
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def heat(name='Signal',**options):
    frame=pd.DataFrame(np.arange(24).reshape(6,4),index=[f'm{i}' for i in range(6)],columns=[f't{i}' for i in range(4)])
    defaults=dict(name=name,z_score=False,row_cluster=False,col_cluster=False,dpi=96,width=50,height=36,
        row_split=pd.Series(['A','A','B','B','C','C'],index=frame.index),
        column_split=pd.Series(['Early','Early','Late','Late'],index=frame.columns),
        row_gap=[1,4],column_gap=2,row_title=['First','Middle','Last'],label_policy='all')
    defaults.update(options)
    return ts.Heatmap(frame,**defaults)


def test_scaled_inset_context_maps_data_y_up_without_mutating_parent():
    sink=StringIO();parent=ts.DrawingContext(sink,10,20,200,100)
    ctx=parent.inset(left=.1,right=.1,top=.2,bottom=.1).scaled(xlim=(0,4),ylim=(-2,2),y_up=True)
    ctx.rect(x=1,y=-2,width=2,height=2,fill='navy')
    ctx.line(0,-2,4,2,color='black')
    ctx.text('Centre',x=2,y=0)
    root=ET.fromstring('<svg>'+sink.getvalue()+'</svg>')
    rectangle,line,text=list(root)
    assert {k:float(rectangle.get(k)) for k in ['x','y','width','height']}==pytest.approx(dict(x=70,y=75,width=80,height=35))
    assert [float(line.get(k)) for k in ['x1','y1','x2','y2']]==pytest.approx([30,110,190,40])
    assert [float(text.get(k)) for k in ['x','y']]==pytest.approx([110,75])
    assert (parent.x,parent.y,parent.width,parent.height)==(10,20,200,100)


@pytest.mark.parametrize('component',['heatmap_body','row_names'])
def test_component_crop_replays_only_its_registered_overlay(component,tmp_path):
    p=heat();seen=[]
    def mark(ctx):
        seen.append(component);ctx.text('CROP MARK',fontsize=8)
    def unrelated(ctx):
        raise AssertionError('A component crop must not run unrelated decorations')
    ts.decorate_component(p,component,mark,row_slice=1)
    ts.decorate_component(p,'column_names',unrelated)
    svg=ts.draw_component(p,component)
    assert 'CROP MARK' in svg and seen==[component]
    for fmt in ['png','svg','pdf']:
        path=tmp_path/('crop.'+fmt)
        assert ts.draw_component(p,component,path) is None
        assert path.stat().st_size>100
    assert seen==[component]*4


@pytest.mark.parametrize('options',[{'xlim':(0,0)},{'ylim':(2,1)},{'ylim':(0,np.nan)},{'xlim':[0,1,2]},{'y_up':'yes'}])
def test_scaled_context_rejects_invalid_domains(options):
    with pytest.raises((TypeError,ValueError)):
        ts.DrawingContext(StringIO(),0,0,100,80).scaled(**options)


@pytest.mark.parametrize('options',[{'left':-1},{'top':np.nan},{'left':.7,'right':.3},{'top':1}])
def test_inset_context_requires_finite_remaining_area(options):
    with pytest.raises((TypeError,ValueError)):
        ts.DrawingContext(StringIO(),0,0,100,80).inset(**options)


@pytest.mark.parametrize('function',[ts.decorate_dend,ts.decorate_dimnames,ts.decorate_title])
def test_unknown_decoration_axis_rejected_without_registration(function):
    p=heat()
    with pytest.raises(ValueError,match='which'):
        function(p,lambda ctx:None,which='rows')
    assert not getattr(p,'_decorations',[])


@pytest.mark.parametrize('selection',[True,-1,1.5])
def test_body_slice_rejects_boolean_negative_or_fractional_index(selection):
    p=heat()
    with pytest.raises((TypeError,IndexError,ValueError)):
        ts.decorate_heatmap_body(p,lambda ctx:None,row_slice=selection)
        ts.draw(p)


def test_row_name_slice_uses_only_selected_glyph_envelope():
    from tilesig.name_layout import envelope,union
    p=heat();seen=[]
    ts.decorate_row_names(p,lambda ctx:seen.append((ctx.x,ctx.y,ctx.width,ctx.height)),slice=np.int64(1))
    ts.draw(p)
    box=union(envelope(n,p._appearance.font_family) for n in p._last_layout['row_name_nodes'] if 2<=n['index']<4)
    assert seen==[pytest.approx((box[0],box[1],box[2]-box[0],box[3]-box[1]))]


def test_title_slice_tracks_original_slice_even_when_another_title_is_empty():
    from tilesig.name_layout import envelope
    p=heat(row_title=['','Second slice','Last slice']);seen=[]
    ts.decorate_row_title(p,lambda ctx:seen.append((ctx.x,ctx.y,ctx.width,ctx.height)),slice=1)
    ts.draw(p)
    node=next(n for n in p._last_layout['title_nodes'] if n['full_text']=='Second slice')
    box=envelope(node,p._appearance.font_family)
    assert seen==[pytest.approx((box[0],box[1],box[2]-box[0],box[3]-box[1]))]


def test_annotation_slice_uses_final_nonuniform_gap_geometry():
    from tilesig.appearance import _coord
    from tilesig.slice_geometry import slice_gaps
    frame=heat().df
    ann=ts.rowAnnotation(State=pd.Series(['A','B']*3,index=frame.index))
    p=heat(right_annotation=ann);seen=[]
    ts.decorate_annotation(p,'right_annotation:State',lambda ctx:seen.append((ctx.x,ctx.y,ctx.width,ctx.height)),slice=2)
    ts.draw(p);base=ts.get_component(p,'right_annotation:State');layout=p._last_layout
    y=layout['heatmap_y']+_coord(4,layout['cell_h'],p.row_breaks,slice_gaps(p,'row'))
    assert seen==[pytest.approx((base['x_px'],y,base['width_px'],2*layout['cell_h']))]


@pytest.mark.parametrize('label',['row_score','column_score','Quality_names','Quality_title'])
@pytest.mark.parametrize('qualified',[False,True])
def test_annotation_labels_do_not_change_slice_component_type(label,qualified):
    from tilesig.appearance import _coord
    from tilesig.slice_geometry import slice_gaps
    p=heat(top_annotation=ts.HeatmapAnnotation(**{label:['A','B']*2}))
    key='top_annotation:'+label if qualified else label
    seen=[]
    ts.decorate_annotation(p,key,lambda ctx:seen.append((ctx.x,ctx.y,ctx.width,ctx.height)),slice=1)
    ts.draw(p)
    base=ts.get_component(p,'top_annotation:'+label);layout=p._last_layout
    x=layout['heatmap_x']+_coord(2,layout['cell_w'],p.col_breaks,slice_gaps(p,'column'))
    assert seen==[pytest.approx((x,base['y_px'],2*layout['cell_w'],base['height_px']))]


def test_group_component_decorations_use_final_boxes_and_queries_do_not_draw(tmp_path):
    group=ts.HeatmapList(heat('Left'),heat('Right'),padding_mm=[8,3,2,5],column_title='Campaign')
    seen=[]
    def draw(ctx):
        seen.append((ctx.x,ctx.y,ctx.width,ctx.height));ctx.rect(stroke='#123456')
    assert ts.decorate_component(group,'Right/heatmap_body',draw,row_slice=1) is group
    ts.ht_size(group);ts.list_components(group);assert seen==[]
    group.save(tmp_path/'group.svg');assert len(seen)==1
    source=group._composed_views[1];box=ts.get_component(group,'Right/heatmap_body')
    expected=(box['x_px'],box['y_px']+source._last_layout['cell_h']*2+source._appearance.mm(1),box['width_px'],source._last_layout['cell_h']*2)
    assert seen[0]==pytest.approx(expected)
    assert '#123456' in (tmp_path/'group.svg').read_text()
    copied=ts.copy_all(group);ts.draw(copied);assert len(seen)==2
    ts.draw(group,padding_mm=9);assert len(seen)==3
    assert len(group._decorations)==1


def test_group_overlay_is_replayed_once_per_export_in_all_native_formats(tmp_path):
    group=heat('A')+heat('B');seen=[]
    ts.decorate_component(group,'0/heatmap_body',lambda ctx:seen.append(ctx.width))
    for fmt in ['png','svg','pdf']:group.save(tmp_path/('repeat.'+fmt))
    assert len(seen)==3


def test_same_annotation_name_on_two_sides_needs_qualified_component():
    p=heat(top_annotation=ts.HeatmapAnnotation(State=['A','B']*2),
        right_annotation=ts.rowAnnotation(State=['A','B']*3))
    ts.decorate_annotation(p,'State',lambda ctx:None)
    with pytest.raises(KeyError,match='component|ambiguous'):
        ts.draw(p)


def test_single_scalar_title_cannot_pretend_to_be_a_slice_title():
    p=heat(row_title='Whole row axis')
    ts.decorate_row_title(p,lambda ctx:None,slice=1)
    with pytest.raises(ValueError,match='slice|title'):
        ts.draw(p)

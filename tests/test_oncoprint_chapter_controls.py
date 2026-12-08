"""Event-layer and owner-resolved summary contracts used in Chapter 7."""
import numpy as np
import pandas as pd
import pytest
import xml.etree.ElementTree as ET
import tilesig as ts


def events():
    return pd.DataFrame([['Base;Flag',''],['Flag','Base']],index=['Channel A','Channel B'],columns=['Run 1','Run 2'])


@pytest.mark.parametrize('vectorized',[False,True])
def test_explicit_event_mapping_controls_paint_order(vectorized):
    seen=[]
    def record(name):return lambda f,x,y,w,h:seen.append(name)
    plot=ts.oncoPrint(events(),alter_fun={'Flag':record('Flag'),'background':record('background'),'Base':record('Base')},
        alter_fun_is_vectorized=vectorized,dpi=96)
    ts.draw(plot)
    expected=['background','Flag','Base'] if vectorized else ['background','Flag','Base','background','background','Flag','background','Base']
    assert seen==expected


def test_preview_accepts_one_type_name_without_splitting_characters():
    plot=ts.test_alter_fun({'Base':ts.alter_graphic(fill='navy')},type='Base',dpi=96)
    assert plot.alteration_counts=={'Base':1}


@pytest.mark.parametrize('which,wrapper',[('column',False),('column',True),('row',False),('row',True)])
def test_dynamic_event_bar_supports_one_native_border(which,wrapper):
    track=ts.anno_oncoprint_barplot(which=which,border=True,axis=False)
    if wrapper:
        track=(ts.HeatmapAnnotation if which=='column' else ts.rowAnnotation)(Count=track,border=True)
    side='top' if which=='column' else 'right'
    plot=ts.oncoPrint(events(),**{side+'_annotation':track},dpi=96)
    ts.prepare(plot)
    attached=getattr(plot,side+'_annotations')[0];resolved=attached._resolved(plot)
    assert attached.border and resolved.border
    root=ET.fromstring(ts.draw(plot))
    frames=[node for node in root.iter() if node.tag.endswith('rect') and node.get('fill')=='none' and node.get('stroke') in ('black','#000000')]
    assert len(frames)==1


@pytest.mark.parametrize('wrapped_width',[None,26])
def test_dynamic_event_bar_row_width_matches_measured_and_drawn_band(wrapped_width):
    track=ts.anno_oncoprint_barplot(which='row',width=31,axis=False,label='Count')
    if wrapped_width is not None:track=ts.rowAnnotation(Count=track,annotation_width=wrapped_width)
    plot=ts.oncoPrint(events(),right_annotation=track,dpi=96)
    expected=31 if wrapped_width is None else wrapped_width
    assert ts.component_width(plot,'right_annotation:Count')==pytest.approx(expected)
    attached=plot.right_annotations[0]
    assert plot._annot_height(attached._resolved(plot))/plot.dpi*25.4==pytest.approx(expected)


@pytest.mark.parametrize('options',[{'width':0},{'width':np.inf},{'width':3,'height':30},{'which':'column','width':3}])
def test_dynamic_event_bar_rejects_invalid_row_width(options):
    with pytest.raises((TypeError,ValueError)):
        ts.anno_oncoprint_barplot(**{'which':'row',**options})


@pytest.mark.parametrize('options',[{'which':'row','side':'top'},{'which':'column','side':'left'},{'side':'centre'}])
def test_dynamic_event_bar_rejects_conflicting_orientation(options):
    with pytest.raises(ValueError,match='side|which'):
        ts.anno_oncoprint_barplot(**options)


def test_default_event_summaries_recompute_after_opposite_axis_subset():
    data=pd.DataFrame([['A','A','A'],['','A','']],index=['r1','r2'],columns=['c1','c2','c3'])
    source=ts.oncoPrint(data,dpi=96)
    ts.prepare(source)
    selected=source[['r2','r1'],['c3','c1']]
    assert selected.right_annotations[0].df.to_dict()=={'A':{'r2':0,'r1':2}}
    assert selected.top_annotations[0].df.to_dict()=={'A':{'c3':1,'c1':1}}
    assert source.right_annotations[0].df.to_dict()=={'A':{'r1':3,'r2':1}}
    assert selected.alteration_percentages.to_dict()=={'r2':pytest.approx(100/3),'r1':100}
    renamed=ts.rename_heatmap(selected,rows=['R2','R1'],columns=['C3','C1'])
    ts.draw(renamed)
    assert renamed.right_annotations[0].df.to_dict()=={'A':{'R2':0,'R1':2}}


@pytest.mark.parametrize('form',['dict','list'])
@pytest.mark.parametrize('operation',['order','subset','rename'])
def test_dynamic_item_colors_follow_original_ids_through_object_operations(form,operation):
    colors={'c1':'red','c2':'blue','c3':'green'}
    track=ts.anno_oncoprint_barplot(type='A',item_colors=colors if form=='dict' else list(colors.values()))
    data=pd.DataFrame([['A','A','A'],['A','','A']],index=['r1','r2'],columns=list(colors))
    plot=ts.oncoPrint(data,top_annotation=track,dpi=96,
        **({'column_order':['c3','c1','c2']} if operation=='order' else {}))
    expected={'c3':'#008000','c1':'#ff0000','c2':'#0000ff'}
    if operation=='subset':
        plot=plot[:,['c1','c3']];expected={'c1':'#ff0000','c3':'#008000'}
    elif operation=='rename':
        plot=ts.rename_heatmap(plot,columns=['X','Y','Z']);expected={'X':'#ff0000','Y':'#0000ff','Z':'#008000'}
    ts.prepare(plot)
    resolved=plot.top_annotations[0]._resolved(plot)
    assert resolved.item_colors.to_dict()==expected
    ts.draw(plot)
    assert track.bar_options['item_colors']==(colors if form=='dict' else list(colors.values()))


def test_dynamic_item_colors_bind_extra_annotation_before_empty_row_filtering():
    data=pd.DataFrame([['',''],['A',''],['','A']],index=['empty','r1','r2'],columns=['c1','c2'])
    track=ts.anno_oncoprint_barplot(type='A',which='row',side='left',item_colors=['red','blue','green'])
    plot=ts.oncoPrint(data,annotations=[track],remove_empty_rows=True,dpi=96)
    ts.prepare(plot)
    attached=next(t for t in plot.left_annotations if isinstance(t,ts.OncoPrintBarAnnotation))
    assert attached._resolved(plot).item_colors.to_dict()=={'r1':'#0000ff','r2':'#008000'}


@pytest.mark.parametrize('constructor_filter',[False,True])
def test_renamed_item_can_reuse_removed_source_id_without_color_collision(constructor_filter):
    data=pd.DataFrame([['A','A','']],columns=['one','two','unused'])
    track=ts.anno_oncoprint_barplot(type='A',item_colors={'one':'red','two':'blue','unused':'green'})
    plot=ts.oncoPrint(data,top_annotation=track,remove_empty_columns=constructor_filter,dpi=96)
    if not constructor_filter:plot=plot[:,['one','two']]
    renamed=ts.rename_heatmap(plot,columns=['unused','T'])
    ts.prepare(renamed)
    assert renamed.top_annotations[0]._resolved(renamed).item_colors.to_dict()=={'unused':'#ff0000','T':'#0000ff'}

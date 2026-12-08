"""User-visible appearance regressions found in the paired R packet."""
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import pytest

import tilesig as ts
from tilesig.name_layout import envelope


def frame():
    return pd.DataFrame(np.arange(24).reshape(4,6),
                        index=['g1','g2','g3','g4'],columns=list('abcdef'))


def heat(**kwargs):
    return ts.re_size(ts.Heatmap(frame(),row_cluster=False,col_cluster=False,
        z_score=False,dpi=96,width_mm=60,**kwargs),width=60,height=40)


def texts(path):
    return [e.text for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')]


def test_default_split_titles_follow_final_slices_and_have_measured_components(tmp_path):
    row_groups=np.array(['Á','Á','B','B'])
    column_groups=np.array(['X','X','Y','Y','Z','Z'])
    h=heat(row_split=row_groups,column_split=column_groups)
    h.save(tmp_path/'split.svg');l=h._last_layout
    nodes=l['title_nodes']
    rows,columns=ts.row_order(h),ts.column_order(h)
    assert [n['text'] for n in nodes if n['component']=='row_title']==row_groups[rows][::2].tolist()
    assert [n['text'] for n in nodes if n['component']=='column_title']==column_groups[columns][::2].tolist()
    assert {'Á','B','X','Y','Z'}<=set(texts(tmp_path/'split.svg'))
    row=[n for n in nodes if n['component']=='row_title']
    assert row[0]['y']==pytest.approx(l['heatmap_y']+l['cell_h'])
    assert row[1]['y']==pytest.approx(l['heatmap_y']+3*l['cell_h']+h.row_gap_pixels)
    for n in nodes:
        x0,y0,x1,y1=envelope(n,h._appearance.font_family)
        assert 0<=x0<x1<=l['full_w'] and 0<=y0<y1<=l['full_h']
    box=ts.get_component(h,'row_title')
    assert box['height_px']>=row[-1]['y']-row[0]['y']
    np.testing.assert_array_equal(h._matrix_sorted,frame().iloc[rows,columns])


def test_explicit_empty_titles_suppress_defaults_and_scalar_title_remains_global(tmp_path):
    h=heat(row_split=['A','A','B','B'],column_split=['X']*3+['Y']*3,
           row_title='',column_title='Whole axis')
    h.save(tmp_path/'explicit.svg')
    assert [(n['component'],n['text']) for n in h._last_layout['title_nodes']]==[('column_title','Whole axis')]


def test_vector_slice_titles_validate_count_and_repeat_without_mutation(tmp_path):
    h=heat(row_split=['A','A','B','B'],row_title=['First','Second'])
    h.save(tmp_path/'first.svg');h.save(tmp_path/'second.svg')
    assert (tmp_path/'first.svg').read_bytes()==(tmp_path/'second.svg').read_bytes()
    assert [n['text'] for n in h._last_layout['title_nodes']]==['First','Second']
    with pytest.raises(ValueError,match='title.*slice'):
        heat(row_split=['A','A','B','B'],row_title=['one','two','three'])._compute_layout()


def test_original_cluster_label_option_does_not_double_automatic_column_titles():
    h=heat(column_split=['X']*3+['Y']*3,show_cluster_labels=True)
    l=h._compute_layout()
    assert len(l['cluster_label_nodes'])==2
    assert not [n for n in l['title_nodes'] if n['component']=='column_title']


@pytest.mark.parametrize('vertical',[False,True])
def test_composition_has_one_outer_shared_name_band_and_external_legends(tmp_path,vertical):
    a=heat(name='First');b=heat(name='Second')
    h=(a|b) if vertical else (a+b)
    h.save(tmp_path/'group.svg')
    assert texts(tmp_path/'group.svg').count('a' if vertical else 'g1')==1
    boxes=h._component_boxes
    body0=boxes['0/heatmap_body'];body1=boxes['1/heatmap_body']
    names=boxes['1/column_names' if vertical else '1/row_names']
    assert names[1 if vertical else 0]>=max(b[1]+b[3] if vertical else b[0]+b[2] for b in (body0,body1))
    legends=[boxes[f'{i}/heatmap_legend'] for i in (0,1)]
    assert all(box[0]>=max(body0[0]+body0[2],body1[0]+body1[2]) for box in legends)
    assert texts(tmp_path/'group.svg').count('First')==1 and texts(tmp_path/'group.svg').count('Second')==1
    assert a.show_rownames and b.show_rownames and a.show_colnames and b.show_colnames
    # Adjacent panels no longer reserve legends or shared names between bodies.
    if not vertical:
        assert (body1[0]-body0[0]-body0[2])*25.4/a.dpi<10


def test_composition_merges_only_identical_legends_and_preserves_child_export(tmp_path):
    a=heat(name='Same');b=heat(name='Same')
    a.save(tmp_path/'before.svg');h=a+b;h.save(tmp_path/'combined.svg');a.save(tmp_path/'after.svg')
    assert texts(tmp_path/'combined.svg').count('Same')==1
    assert (tmp_path/'before.svg').read_bytes()==(tmp_path/'after.svg').read_bytes()
    b=heat(name='Same',vmin=-100,vmax=100)
    (a+b).save(tmp_path/'different.svg')
    assert texts(tmp_path/'different.svg').count('Same')==2


def test_independent_composition_layout_survives_copy_selection_and_add(tmp_path):
    h=ts.HeatmapList(heat(name='First'),heat(name='Second'),layout='independent')
    for candidate in (h,ts.copy_all(h),h[:],h+heat(name='Third')):
        assert candidate.layout=='independent'
        candidate.save(tmp_path/'independent.svg')
        assert texts(tmp_path/'independent.svg').count('g1')==len(candidate.heatmaps)


@pytest.mark.parametrize('vectorized',[False,True])
def test_oncoprint_r_background_and_count_band_presentation(tmp_path,vectorized):
    from PIL import Image
    h=ts.re_size(ts.oncoPrint(pd.DataFrame([['M',''],['','M']],index=['Gene1','Gene2']),
        col={'M':'red'},alter_fun={'M':ts.alter_graphic(fill='red')},
        alter_fun_is_vectorized=vectorized,dpi=96),width=60,height=40)
    h.save(tmp_path/'onco.png');l=h._last_layout
    image=np.asarray(Image.open(tmp_path/'onco.png').convert('RGB'))
    yy=round(l['heatmap_y']+l['cell_h']/2);xx=round(l['heatmap_x']+1.5*l['cell_w'])
    np.testing.assert_array_equal(image[yy,xx],[204,204,204])
    for ann in h.top_annotations+h.right_annotations:
        assert h._annot_height(ann)*25.4/h.dpi==pytest.approx(20)
        assert not ann.border
    axis=h.right_annotations[0]._axis_model(True)
    assert axis.side=='top' and axis.labels_rot==0
    assert h._last_layout['row_names_box'][0]<ts.get_component(h,'right_annotation:Alterations')['x_px']
    assert h.alteration_counts=={'M':2}


def test_oncoprint_user_background_and_axis_settings_take_precedence(tmp_path):
    from PIL import Image
    ann=ts.anno_oncoprint_barplot(which='row',height=31,
            axis_param={'side':'bottom','labels_rot':45},border=True)
    h=ts.oncoPrint(pd.DataFrame([['M','']]),right_annotation=ann,dpi=96,
        alter_fun={'M':ts.alter_graphic(fill='red'),
                   'background':ts.alter_graphic(fill='#123456',width=1,height=1)})
    h.save(tmp_path/'custom.png');l=h._last_layout
    image=np.asarray(Image.open(tmp_path/'custom.png').convert('RGB'))
    np.testing.assert_array_equal(image[round(l['heatmap_y']+l['cell_h']/2),round(l['heatmap_x']+1.5*l['cell_w'])],[18,52,86])
    resolved=h.right_annotations[0]._resolved(h)
    assert resolved.height==31 and resolved.border
    axis=resolved._axis_model(True)
    assert axis.side=='bottom' and axis.labels_rot==45


def test_annotation_legend_order_uses_levels_without_changing_track_colors(tmp_path):
    ann=ts.HeatmapAnnotation(Group=['C','A','B','C','A','B'],
                           col={'Group':{'C':'blue','A':'red','B':'green'}})
    h=heat(top_annotation=ann);h.save(tmp_path/'ordered.svg')
    lg=next(lg for kind,lg,side in h._last_layout['legend_objects'] if kind=='annotation')
    assert lg.labels==['A','B','C']
    assert lg.colors==['#ff0000','#008000','#0000ff']
    factor=pd.Series(pd.Categorical(['A','B','C','A','B','C'],categories=['C','B','A']),index=frame().columns)
    h=heat(top_annotation=ts.HeatmapAnnotation(Group=factor))
    h._compute_layout()
    lg=next(lg for kind,lg,side in h._last_layout['legend_objects'] if kind=='annotation')
    assert lg.labels==['C','B','A']


def test_categorical_heatmap_legend_follows_declared_mapping_order():
    h=ts.Heatmap(pd.DataFrame([['A','B']]),col={'B':'blue','A':'red'},dpi=96)
    h._compute_layout();lg=h._last_layout['legend_objects'][0][1]
    assert lg.labels==['B','A'] and lg.colors==['#0000ff','#ff0000']


@pytest.mark.parametrize('dpi',[96,150,300])
def test_dendrogram_stroke_override_is_physical_and_does_not_change_tree(tmp_path,dpi):
    h=ts.Heatmap([[0.,1.],[3.,2.]],row_split=1,column_split=1,z_score=False,dpi=dpi,
                 row_dend_gp={'col':'#123456','lwd':2},column_dend_gp={'lwd':0})
    h.save(tmp_path/'trees.svg');l=h._last_layout
    tree=h.row_linkage.copy()
    root=ET.parse(tmp_path/'trees.svg').getroot()
    groups=[e for e in root.iter() if e.tag.endswith('g') and e.attrib.get('stroke')=='#123456']
    assert groups and float(groups[0].attrib['stroke-width'])==pytest.approx(2*dpi/72)
    assert l['col_dendro_h']>0
    h.save(tmp_path/'trees.png');h.save(tmp_path/'trees.pdf')
    np.testing.assert_array_equal(h.row_linkage,tree)


def test_standalone_tree_export_keeps_the_heatmap_stroke_style(tmp_path):
    h=ts.Heatmap([[0.,1.],[3.,2.]],row_split=1,z_score=False,dpi=96,
                 row_dend_gp={'col':'#123456','lwd':2})
    ts.draw_component(h,'row_dend',tmp_path/'component.svg')
    root=ET.parse(tmp_path/'component.svg').getroot()
    lines=[e for e in root.iter() if e.tag.endswith('line')]
    assert lines and all(e.attrib['stroke']=='#123456' for e in lines)
    assert all(float(e.attrib['stroke-width'])==pytest.approx(96/36) for e in lines)


def test_top_annotation_legend_precedes_matrix_and_bottom_follows():
    h=heat(name='Signal',top_annotation=ts.HeatmapAnnotation(Top=['A']*6),
           bottom_annotation=ts.HeatmapAnnotation(Bottom=['B']*6))
    h._compute_layout()
    assert [lg.title for kind,lg,side in h._last_layout['legend_objects']]==['Top','Signal','Bottom']


@pytest.mark.parametrize('polyline',[False,True])
def test_native_thin_axis_lines_preserve_fractional_ink_width(tmp_path,polyline):
    from tilesig.png_renderer import OrderedPngSink
    from PIL import Image
    sink=OrderedPngSink(80,40)
    fragment='<polyline points="10.25,20.25 70.25,20.25 70.25,30.25" stroke="black" stroke-width="1.5" fill="none"/>' if polyline else '<line x1="10.25" y1="20.25" x2="70.25" y2="20.25" stroke="black" stroke-width="1.5"/>'
    sink.write(fragment);sink.finalize(tmp_path/'thin.png',80,40)
    image=np.asarray(Image.open(tmp_path/'thin.png').convert('RGB'))
    # Integrated coverage of an interior cross-section equals the physical
    # stroke width; integer thickness rounding made it roughly twice as heavy.
    assert np.sum(1-image[:,40,0]/255)==pytest.approx(1.5,abs=.015)


def test_default_oncoprint_count_ticks_do_not_crowd_the_twenty_mm_axis():
    h=ts.oncoPrint(pd.DataFrame([['M;A','M',''],['M','','A']]),dpi=96)
    axis=h.right_annotations[0]._axis_model(True)
    np.testing.assert_array_equal(axis.at,[0,1,2,3])


@pytest.mark.parametrize('explicit',[False,True])
def test_neighboring_long_slice_titles_do_not_overlap(explicit):
    options=dict(row_split=['Long row group one']*2+['Long row group two']*2,
                 column_split=['Long category one']*3+['Long category two']*3)
    if explicit:options.update(row_title=['Descriptive row one','Descriptive row two'],
                               column_title=['Descriptive column one','Descriptive column two'])
    h=heat(**options);l=h._compute_layout()
    for component in ('row_title','column_title'):
        boxes=[envelope(n,h._appearance.font_family) for n in l['title_nodes'] if n['component']==component]
        assert len(boxes)==2
        a,b=boxes
        assert min(a[2],b[2])<=max(a[0],b[0]) or min(a[3],b[3])<=max(a[1],b[1])


@pytest.mark.parametrize('axis',['row','column'])
def test_vector_titles_follow_group_identity_after_subset_reorder_and_rename(axis):
    split=['A','A','B','B'] if axis=='row' else ['A']*3+['B']*3
    h=ts.Heatmap(frame(),row_cluster=False,col_cluster=False,z_score=False,dpi=96,
                 **{axis+'_split':split,axis+'_title':['Group A','Group B']})
    selection=['g3','g4','g1','g2'] if axis=='row' else ['d','e','f','a','b','c']
    sub=h[selection,:] if axis=='row' else h[:,selection]
    l=sub._compute_layout()
    assert [n['text'] for n in l['title_nodes'] if n['component']==axis+'_title']==['Group B','Group A']
    only=h[['g3','g4'],:] if axis=='row' else h[:,['d','e','f']]
    renamed=ts.rename_heatmap(only,**({'rows':['new1','new2']} if axis=='row' else {'columns':['new1','new2','new3']}))
    l=renamed._compute_layout()
    assert [n['text'] for n in l['title_nodes'] if n['component']==axis+'_title']==['Group B']
    assert h._matrix_sorted is None  # Selection prepares a private copy only.
    group=ts.HeatmapList(h,ts.copy_all(h),direction='horizontal' if axis=='row' else 'vertical')
    selected=group[['g3','g4'],:] if axis=='row' else group[:,['d','e','f']]
    selected._scene(False)
    assert selected._composed_views[0]._last_layout['title_nodes'][0]['text']=='Group B'


@pytest.mark.parametrize('vertical,side',[(False,'right'),(False,'left'),(True,'bottom'),(True,'top')])
def test_shared_names_are_outside_standalone_outer_annotations(vertical,side):
    h=heat(**({'column_names_side':side} if vertical else {'row_names_side':side}))
    ann=ts.columnAnnotation(Group=list('AABBCC')) if vertical else ts.rowAnnotation(Group=list('AABB'))
    outer_last=side in ('right','bottom')
    objects=[h,ann] if outer_last else [ann,h]
    group=ts.HeatmapList(*objects,direction='vertical' if vertical else 'horizontal')
    group._scene(False);owner=1 if outer_last else 0;axis='column_names' if vertical else 'row_names'
    box=group._component_boxes[f'{owner}/{axis}']
    annotation=group._component_boxes[f'{owner}/'+('top' if vertical else 'left')+'_annotation:Group']
    assert box[2]>0 and box[3]>0
    coord=1 if vertical else 0;size=3 if vertical else 2
    if outer_last:assert box[coord]>=annotation[coord]+annotation[size]
    else:assert box[coord]+box[size]<=annotation[coord]


def test_oncoprint_default_row_names_use_ten_points_and_explicit_pixels_win():
    h=ts.oncoPrint(pd.DataFrame([['M','']]),dpi=150)
    h._compute_layout()
    assert h.row_fontsize==pytest.approx(10*150/72)
    explicit=ts.oncoPrint(pd.DataFrame([['M','']]),dpi=150,row_fontsize=17)
    explicit._compute_layout();assert explicit.row_fontsize==17


def test_tiny_slice_title_lanes_keep_all_groups_without_collisions():
    h=ts.re_size(ts.Heatmap(np.arange(28).reshape(14,2),row_split=[f'G{i}' for i in range(14)],
        row_cluster=False,col_cluster=False,z_score=False,dpi=96,show_rownames=False),width=50,height=30)
    nodes=h._compute_layout()['title_nodes']
    boxes=[envelope(n,h._appearance.font_family) for n in nodes]
    assert len(boxes)==14
    for i,a in enumerate(boxes):
        for b in boxes[i+1:]:
            assert min(a[2],b[2])<=max(a[0],b[0]) or min(a[3],b[3])<=max(a[1],b[1])

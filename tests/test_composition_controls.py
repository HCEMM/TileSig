"""User-facing composition controls and source-identity query contracts."""
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def heat(name='A',reverse=False,**options):
    frame=pd.DataFrame([[0,1,4],[2,5,1],[6,2,3],[4,0,7]],
        index=['s0','s1','s2','s3'],columns=['x','y','z'])
    if reverse:frame=frame.iloc[::-1]
    return ts.Heatmap(frame,name=name,z_score=False,row_cluster=False,col_cluster=False,
        width=35,height=30,dpi=96,show_heatmap_legend=False,**options)


@pytest.mark.parametrize('main',['B',1])
@pytest.mark.parametrize('vertical',[False,True])
def test_explicit_reference_aligns_ids_without_reordering_components(main,vertical):
    a=heat('A');b=heat('B',row_order=['s3','s1','s0','s2'],column_order=['z','x','y'])
    group=ts.HeatmapList(a,b,direction='vertical' if vertical else 'horizontal',main_heatmap=main)
    ts.prepare(group)
    assert group.heatmaps==[a,b]
    expected=['z','x','y'] if vertical else ['s3','s1','s0','s2']
    assert group.aligned_names==expected
    for p in group._composed_views:assert list(p.col_names if vertical else p.row_names)==expected
    assert list(a.df.index)==['s0','s1','s2','s3']


@pytest.mark.parametrize('value',['missing',True,-1,2,1.2])
def test_reference_rejects_invalid_or_ambiguous_selection(value):
    with pytest.raises((ValueError,TypeError)):ts.HeatmapList(heat(),heat('B'),main_heatmap=value)
    with pytest.raises(ValueError):ts.HeatmapList(heat(),heat(),main_heatmap='A')


def test_per_boundary_gaps_have_measured_physical_effect_and_survive_selection():
    children=[heat(k) for k in ['A','B','C']]
    base=ts.HeatmapList(*children,gap_mm=[2,2]);wide=ts.HeatmapList(*children,gap_mm=[2,9])
    ts.prepare(base);ts.prepare(wide)
    assert (wide._component_boxes['2/heatmap_body'][0]-base._component_boxes['2/heatmap_body'][0])*25.4/96==pytest.approx(7)
    sub=wide[:,['A','C']]
    assert list(sub.gap_mm)==[11]
    ts.prepare(sub)


@pytest.mark.parametrize('gap',[[1],[-1,2],[1,np.nan],True])
def test_invalid_gap_vectors_fail_before_render(gap):
    with pytest.raises((ValueError,TypeError)):ts.HeatmapList(heat(),heat('B'),heat('C'),gap_mm=gap)


def test_overall_titles_padding_and_settings_survive_copy_subset_add_rename(tmp_path):
    group=ts.HeatmapList(heat(),heat('B'),main_heatmap='B',gap_mm=3,
        column_title='Shared campaign',row_title='Monitoring sites',padding_mm=[3,4,5,6],
        column_title_gp={'fontsize':15,'col':'navy','fontface':'bold'})
    group.save(tmp_path/'titles.svg')
    text=(tmp_path/'titles.svg').read_text()
    assert 'Shared campaign' in text and 'Monitoring sites' in text
    for box in group._component_boxes.values():
        x,y,w,h=box
        assert x>=0 and y>=0 and x+w<=group._last_layout['full_w']+1 and y+h<=group._last_layout['full_h']+1
    for candidate in [ts.copy_all(group),group[:],group+heat('C'),ts.rename_heatmap_list(group,['X','Y'])]:
        assert candidate.column_title=='Shared campaign' and candidate.row_title=='Monitoring sites'
        assert candidate.padding_mm==group.padding_mm
        assert candidate.main_heatmap==1
        ts.prepare(candidate)
    removed=group[:,['A']]
    ts.prepare(removed)


@pytest.mark.parametrize('padding',[[-1,0,0,0],[1,2],np.inf,True])
def test_invalid_padding_fails(padding):
    with pytest.raises((ValueError,TypeError)):ts.HeatmapList(heat(),padding_mm=padding)


def test_list_queries_use_reference_positions_and_independent_axis_maps():
    a=heat('A');b=heat('B',reverse=True,row_order=['s3','s1','s0','s2'])
    group=ts.HeatmapList(a,b,main_heatmap='B')
    np.testing.assert_array_equal(ts.row_order(group),ts.row_order(b))
    independent=ts.column_order(group)
    assert set(independent)=={'A','B'}
    np.testing.assert_array_equal(ts.column_order(group,name='B'),ts.column_order(b))
    assert ts.row_dend(group) is None
    assert ts.column_dend(group)=={'A':None,'B':None}
    with pytest.raises(ValueError):ts.column_order(heat()+heat())


def test_draw_overrides_are_copy_based_and_unknown_keywords_are_rejected():
    group=heat()+heat('B')
    svg=ts.draw(group,column_title='One export',main_heatmap='B',padding_mm=2)
    assert 'One export' in svg and group.column_title is None and group.main_heatmap is None
    with pytest.raises(TypeError):ts.draw(group,misspelled_option=True)
    with pytest.raises(TypeError):ts.draw(heat(),misspelled_option=True)


def test_long_overall_titles_do_not_intersect():
    group=ts.HeatmapList(ts.re_size(heat(),width=15,height=15),
        row_title='Overall monitoring stations across the entire campaign and measurement period',
        column_title='Environmental measurements across all monitored locations and sampling dates')
    ts.prepare(group)
    x,y,w,h=group._component_boxes['row_title'];xx,yy,ww,hh=group._component_boxes['column_title']
    assert min(x+w,xx+ww)<=max(x,xx) or min(y+h,yy+hh)<=max(y,yy)


def test_draw_with_path_preserves_existing_object_return_contract(tmp_path):
    group=heat()+heat('B')
    assert ts.draw(group,tmp_path/'group.svg') is group
    assert group.save(tmp_path/'saved.svg') is None


@pytest.mark.parametrize('row',[False,True])
@pytest.mark.parametrize('border',[False,True])
def test_bar_annotation_has_one_frame_without_renderer_overlay(row,border):
    import xml.etree.ElementTree as ET
    frame=heat().df
    ids=frame.index if row else frame.columns
    track=ts.anno_barplot(pd.Series(np.arange(1,len(ids)+1),index=ids),
        which='row' if row else 'column',gp={'fill':'navy'},border=border)
    collection=ts.rowAnnotation(Load=track,annotation_width=12) if row else ts.HeatmapAnnotation(Load=track,annotation_height=12)
    h=heat(cluster_border_width=0,**{'left_annotation' if row else 'top_annotation':collection})
    root=ET.fromstring(ts.draw(h))
    frames=[n for n in root.iter() if n.tag.endswith('rect') and n.get('fill')=='none']
    assert len(frames)==int(border)

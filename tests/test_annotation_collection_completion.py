"""Collection controls must reach native drawing, not only object signatures."""
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
from PIL import Image
import tilesig as ts


def render(collection,path):
    h=ts.Heatmap([[1.,2.],[3.,4.]],top_annotation=collection,
        row_cluster=False,col_cluster=False,z_score=False,dpi=96,show_heatmap_legend=False)
    h.save(path);return h,ET.parse(path).getroot()


@pytest.mark.parametrize('kind',['df','named','object'])
def test_collection_border_draws_outer_split_boxes(kind,tmp_path):
    options={'df':pd.DataFrame({'Group':['A','B']})} if kind=='df' else {'Group':ts.anno_simple(['A','B']) if kind=='object' else ['A','B']}
    ha=ts.HeatmapAnnotation(border=True,**options)
    h,root=render(ha,tmp_path/'border.svg')
    # Collection border encloses the track, independent of per-cell gp grids.
    frames=[e for e in root.iter() if e.tag.endswith('rect') and e.get('fill')=='none' and e.get('stroke')=='#000000']
    frames=[e for e in frames if float(e.get('height'))==pytest.approx(h._annot_height(ha[0]))]
    assert len(frames)==1
    assert float(frames[0].get('width'))==pytest.approx(h._last_layout['heatmap_w'])
    assert frames[0].get('stroke')=='#000000'


def test_collection_legend_boolean_vector_applies_per_track():
    ha=ts.HeatmapAnnotation(A=['x','y'],B=['x','y'],show_legend=[False,True])
    assert [t._show_legend for t in ha]==[False,True]


@pytest.mark.parametrize('key,value',[
 ('show_legend',[True]),('show_legend',{'missing':False}),('show_legend','no'),
 ('show_legend',[True,1]),('border',[True]),('border',{'missing':True}),('border','yes')])
def test_collection_boolean_controls_validate_names_lengths_and_types(key,value):
    with pytest.raises((ValueError,TypeError),match='border|show_legend'):
        ts.HeatmapAnnotation(A=['x','y'],B=['x','y'],**{key:value})


def test_collection_border_mapping_retains_caller_track_and_explicit_false():
    original=ts.anno_simple(['A','B'],border=True)
    ha=ts.HeatmapAnnotation(A=original,B=['A','B'],border={'A':False,'B':True})
    assert original.border is True
    assert [t.border for t in ha]==[False,True]


def test_numeric_collection_na_override_changes_actual_mapping_without_mutation(tmp_path):
    mapping=ts.colorRamp2([0,1],['white','red']);before=mapping.na_color.copy()
    ha=ts.HeatmapAnnotation(Score=[0.,np.nan],col={'Score':mapping},na_col='#00ff00')
    h,root=render(ha,tmp_path/'na.svg')
    np.testing.assert_array_equal(ha[0].color_mappings['Score']([np.nan],bytes=True),[[0,255,0]])
    np.testing.assert_array_equal(mapping.na_color,before)
    h.save(tmp_path/'na.png');h.save(tmp_path/'na.pdf')
    pixels=np.asarray(Image.open(tmp_path/'na.png').convert('RGB'))
    assert np.any(np.all(pixels==[0,255,0],axis=-1))


def test_omitted_na_keeps_custom_mapping_and_existing_track_policy():
    mapping=ts.ColorMapping([0,1],['white','red'],na_col='#0000ff')
    ha=ts.HeatmapAnnotation(Score=[0.,np.nan],col={'Score':mapping})
    np.testing.assert_array_equal(ha[0].color_mappings['Score']([np.nan],bytes=True),[[0,0,255]])
    track=ts.anno_simple(['A',None],na_col='#0000ff',border=True)
    out=ts.HeatmapAnnotation(A=track)
    assert out[0].na_col=='#0000ff' and out[0].border is True


def test_named_legend_override_can_enable_existing_hidden_simple_track():
    original=ts.anno_simple(['A','B']);original._show_legend=False
    out=ts.HeatmapAnnotation(A=original,show_legend={'A':True})
    assert out[0]._show_legend is True and original._show_legend is False


def test_explicit_default_grey_can_override_custom_mapping_without_changing_omitted_default():
    mapping=ts.ColorMapping([0,1],['white','red'],na_col='blue')
    out=ts.HeatmapAnnotation(A=[0.,np.nan],col={'A':mapping},na_col='grey')
    np.testing.assert_array_equal(out[0].color_mappings['A']([np.nan],bytes=True),[[128,128,128]])
    np.testing.assert_array_equal(mapping([np.nan],bytes=True),[[0,0,255]])


@pytest.mark.parametrize('family',['DejaVu Serif','DejaVu Sans Mono'])
def test_collection_name_family_reaches_glyphs_and_layout_metrics(tmp_path,family):
    from tilesig.annotation_names import name_extent
    from tilesig.style import text_width
    ha=ts.HeatmapAnnotation(WWWiii=['A','B'],annotation_name_gp={'fontfamily':family,'fontface':'bold'},annotation_name_rot=0)
    h,root=render(ha,tmp_path/'family.svg')
    node=next(e for e in root.iter() if e.tag.endswith('text') and e.text=='WWWiii')
    assert node.get('font-family')==family and node.get('font-weight')=='bold'
    size=float(node.get('font-size'))
    assert name_extent(ha[0],h)==pytest.approx(text_width('WWWiii',size,bold=True,family=family)+h._appearance.mm(1)+size*.5)
    h.save(tmp_path/'family.png');h.save(tmp_path/'family.pdf')


@pytest.mark.parametrize('value',['',42,[None]])
def test_collection_name_family_validation(value):
    with pytest.raises((TypeError,ValueError),match='fontfamily'):
        ts.HeatmapAnnotation(A=['x','y'],annotation_name_gp={'fontfamily':value})


@pytest.mark.parametrize('which,side',[('row','top'),('column','left'),('column','diagonal')])
def test_collection_native_side_conflicts_reject_before_tracks(which,side):
    with pytest.raises(ValueError,match='side'):
        ts.HeatmapAnnotation(A=['x','y'],which=which,side=side)


def test_na_override_preserves_specialized_mapping_class_and_nonmissing_colors():
    from tilesig.compatibility_extra import break_mapping
    mapping=break_mapping([0,.5,1],['black','red'],{})
    collection=ts.HeatmapAnnotation(A=[.25,.75,np.nan],col={'A':mapping},na_col='green')
    copied=collection[0].color_mappings['A']
    assert type(copied) is type(mapping)
    np.testing.assert_array_equal(copied([.25,.75],bytes=True),mapping([.25,.75],bytes=True))
    np.testing.assert_array_equal(copied([np.nan],bytes=True),[[0,128,0]])


@pytest.mark.parametrize('key',['show_legend','border'])
def test_collection_boolean_controls_do_not_treat_explicit_none_as_omission(key):
    with pytest.raises(TypeError,match=key):ts.HeatmapAnnotation(A=['x','y'],**{key:None})

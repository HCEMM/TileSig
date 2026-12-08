"""Discrete legend source-reference layout and user-selected Set1 defaults."""
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts
from tilesig.style import Appearance

SET1=['#e41a1c','#377eb8','#4daf4a','#984ea3','#ff7f00','#ffff33','#a65628','#f781bf','#999999']


@pytest.mark.parametrize('dpi',[96,300])
def test_default_grey_frames_touch_without_white_gaps_even_for_tall_labels(dpi,tmp_path):
    lg=ts.Legend(labels=['A','B','C','B'],colors=['red','blue','green','#ff7f00'],title='Group',labels_gp={'fontsize':18})
    a=Appearance(dpi);l=lg._layout(a);keys=l['keys'];sw=a.pt(1)
    assert lg.border=='#e6e6e6'
    for top,bottom in zip(keys,keys[1:]):
        assert top['x']==bottom['x'] and top['w']==bottom['w']
        assert top['y']+top['h']+sw/2==pytest.approx(bottom['y']-sw/2)
    for fmt in ('png','pdf','svg'):lg.save(tmp_path/f'frame.{fmt}',dpi=dpi)
    rects=[e for e in ET.parse(tmp_path/'frame.svg').getroot().iter() if e.tag.endswith('rect')]
    assert len(rects)==4 and all(e.get('stroke')=='#e6e6e6' for e in rects)


@pytest.mark.parametrize('by_row',[False,True])
def test_r_discrete_grid_fill_and_row_specific_heights(by_row):
    labels=['A','B','C','D','E','F'];lg=ts.Legend(labels=labels,colors=['red']*6,ncol=2,by_row=by_row,labels_gp={'fontsize':[9,18,9,9,9,9]})
    a=Appearance(300);l=lg._layout(a);keys=l['keys']
    expected=[(0,0),(0,1),(1,0),(1,1),(2,0),(2,1)] if by_row else [(0,0),(1,0),(2,0),(0,1),(1,1),(2,1)]
    xs=sorted(set(k['x'] for k in keys));ys=sorted(set(k['y'] for k in keys))
    assert [(ys.index(k['y']),xs.index(k['x'])) for k in keys]==expected
    heights=[next(k['h'] for k in keys if k['y']==y) for y in ys]
    assert max(heights)>min(heights)
    for row in ys:assert len({k['h'] for k in keys if k['y']==row})==1


def test_r_discrete_direction_does_not_silently_replace_explicit_grid_structure():
    lg=ts.Legend(labels=['A','B','C'],colors=['red']*3,direction='horizontal')
    keys=lg._layout(Appearance(96))['keys']
    assert len({k['x'] for k in keys})==1 and len({k['y'] for k in keys})==3
    row=ts.Legend(labels=['A','B','C'],colors=['red']*3,nrow=1)._layout(Appearance(96))['keys']
    assert len({k['y'] for k in row})==1


def test_empty_trailing_grid_columns_are_trimmed_like_r():
    args={'labels':['A','B'],'colors':['red','blue']}
    np.testing.assert_allclose(ts.Legend(**args,ncol=8).measure(),ts.Legend(**args,ncol=2).measure())


def test_set1_is_shared_by_default_standalone_heatmap_and_annotation(tmp_path):
    lg=ts.Legend(labels=list('ABC'))
    assert lg.colors==SET1[:3]
    data=pd.DataFrame([list('ABC')]);h=ts.Heatmap(data,dpi=96)
    h.save(tmp_path/'heatmap.svg')
    from matplotlib.colors import to_hex
    assert [to_hex(h._category_colors[i]) for i in (1,2,3)]==SET1[:3]
    ha=ts.HeatmapAnnotation(Group=list('ABC'))
    p=ts.Heatmap([[0.,1.,2.]],top_annotation=ha,row_cluster=False,col_cluster=False,z_score=False,dpi=96)
    p.save(tmp_path/'annotation.svg')
    legend=next(lg for _,lg,_ in p._last_layout['legend_objects'] if lg.title=='Group')
    assert legend.colors==SET1[:3]


def test_named_palettes_custom_lists_and_explicit_colors_have_consistent_priority():
    assert ts.Legend(labels=['A','B'],discrete_palette='Set2').colors==['#66c2a5','#fc8d62']
    assert ts.Legend(labels=['A','B'],discrete_palette=['red','blue']).colors==['#ff0000','#0000ff']
    assert ts.Legend(labels=['A'],colors=['purple'],discrete_palette='Set2').colors==['#800080']
    h=ts.Heatmap(pd.DataFrame([['A','B']]),col='Set2')
    from matplotlib.colors import to_hex
    assert [to_hex(h._category_colors[i]) for i in (1,2)]==['#66c2a5','#fc8d62']


def test_palette_is_frozen_in_annotations_and_global_choice_is_resettable(tmp_path):
    try:
        ts.ht_opt(discrete_palette='Set2')
        ha=ts.HeatmapAnnotation(Group=list('AB'))
        ts.ht_opt(RESET=True)
        h=ts.Heatmap([[0,1]],top_annotation=ha,row_cluster=False,col_cluster=False,z_score=False,dpi=96)
        h.save(tmp_path/'frozen.svg')
        lg=next(lg for _,lg,_ in h._last_layout['legend_objects'] if lg.title=='Group')
        assert lg.colors==['#66c2a5','#fc8d62']
        assert ts.Legend(labels=['A']).colors==SET1[:1]
    finally:ts.ht_opt(RESET=True)


def test_set1_extension_keeps_first_nine_and_does_not_repeat_colors():
    lg=ts.Legend(labels=[str(i) for i in range(120)])
    assert lg.colors[:9]==SET1 and len(set(lg.colors))==120


def test_border_override_and_disable_are_retained(tmp_path):
    for border,expected in ((False,'none'),('#123456','#123456')):
        p=tmp_path/f'{expected}.svg';ts.Legend(labels=['A'],colors=['red'],border=border).save(p,dpi=96)
        rect=next(e for e in ET.parse(p).getroot().iter() if e.tag.endswith('rect'))
        assert rect.get('stroke')==expected


def test_variable_frame_widths_still_touch_at_painted_edges():
    lg=ts.Legend(labels=['A','B','C'],colors=['red','blue','green'],legend_gp={'lwd':[.5,2,1]})
    a=Appearance(300);keys=lg._layout(a)['keys'];widths=[a.pt(v) for v in (.5,2,1)]
    left_edges=[k['x']-w/2 for k,w in zip(keys,widths)]
    right_edges=[k['x']+k['w']+w/2 for k,w in zip(keys,widths)]
    np.testing.assert_allclose(left_edges,left_edges[0]);np.testing.assert_allclose(right_edges,right_edges[0])
    for i in range(2):assert keys[i]['y']+keys[i]['h']+widths[i]/2==pytest.approx(keys[i+1]['y']-widths[i+1]/2)


def test_r_column_gap_and_custom_row_gap_are_independent():
    a=Appearance(300);lg=ts.Legend(labels=['A','B','C','D'],colors=['red']*4,ncol=2,row_gap=1)
    assert lg.gap==1 and lg.column_gap==2
    keys=lg._layout(a)['keys'];stroke=a.pt(1)
    assert keys[1]['y']-stroke/2-(keys[0]['y']+keys[0]['h']+stroke/2)==pytest.approx(a.mm(1))


def test_mixed_font_wrapping_uses_actual_row_heights():
    args={'labels':list('ABCDEF'),'colors':['red']*6,'labels_gp':{'fontsize':[8,18,8,8,8,8]}}
    fixed=ts.Legend(**args,nrow=3);w,h=fixed.measure(dpi=96)
    packed=ts.packLegend(ts.Legend(**args),max_width=w+4.1,max_height=h+4.1)
    pw,ph=packed.measure(dpi=96)
    assert pw<=w+4.1 and ph<=h+4.1


def test_annotation_named_and_explicit_short_list_palettes_match_body_and_legend(tmp_path):
    for palette,expected in (('Set2',['#66c2a5','#fc8d62']),(['red','blue'],['#ff0000','#0000ff'])):
        ha=ts.HeatmapAnnotation(Group=list('AB'),discrete_palette=palette)
        h=ts.Heatmap([[0,1]],top_annotation=ha,z_score=False,row_cluster=False,col_cluster=False,dpi=96)
        h.save(tmp_path/f'{expected[0]}.svg')
        lg=next(lg for _,lg,_ in h._last_layout['legend_objects'] if lg.title=='Group')
        assert lg.colors==expected


def test_legacy_palette_exactly_reproduces_saved_native_colors():
    from pathlib import Path
    import json
    from matplotlib.colors import to_hex
    expected=json.loads((Path(__file__).resolve().parents[1]/'validation/discrete_legends_2026-11-12/before-legacy-colors.json').read_text())
    lg=ts.Legend(labels=[str(i) for i in range(120)],discrete_palette='legacy')
    assert lg.colors==[to_hex(np.asarray(c)/255) for c in expected]


@pytest.mark.parametrize('palette',['no-such-palette',[],['red']])
def test_invalid_or_short_explicit_palettes_fail_clearly(palette):
    with pytest.raises((ValueError,TypeError)):ts.Legend(labels=['A','B'],discrete_palette=palette)


def test_categorical_color_mapping_is_an_explicit_palette_override():
    mapping=ts.ColorMapping(colors={'B':'purple','A':'orange'})
    h=ts.Heatmap(pd.DataFrame([['A','B']]),col=mapping)
    from matplotlib.colors import to_hex
    assert [to_hex(h._category_colors[i]) for i in (1,2)]==['#ffa500','#800080']


def test_explicit_specialized_colors_override_even_a_short_global_palette():
    try:
        ts.ht_opt(discrete_palette=['pink'])
        bars=ts.anno_barplot(pd.DataFrame({'X':[1,2],'Y':[2,1]}),colors={'X':'red','Y':'blue'},show_legend=True)
        assert bars.colors=={'X':'red','Y':'blue'}
        onco=ts.oncoPrint(pd.DataFrame([['A','B']]),col={'A':'red','B':'blue'},dpi=96)
        assert onco.alteration_counts=={'A':1,'B':1}
    finally:ts.ht_opt(RESET=True)

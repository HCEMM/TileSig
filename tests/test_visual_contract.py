"""P01: actual text envelopes, explicit visual controls and native geometry."""
import math
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
from PIL import ImageFont
from tilesig import Heatmap,HeatmapConfig,component_width
from tilesig.style import font_path


def bounds(e,family='DejaVu Sans'):
    a=e.attrib;size=float(a['font-size'])
    anchor={'start':'l','middle':'m','end':'r'}[a.get('text-anchor','start')]+'m'
    box=ImageFont.truetype(font_path(a.get('font-weight')=='bold',family),max(1,round(size))).getbbox(e.text or '',anchor=anchor)
    theta=math.radians(float(a.get('transform','rotate(0,').split('(')[1].split(',')[0]))
    points=np.array([[box[0],box[1]],[box[0],box[3]],[box[2],box[1]],[box[2],box[3]]])
    rotated=points@np.array([[math.cos(theta),math.sin(theta)],[-math.sin(theta),math.cos(theta)]])
    rotated+=np.array([float(a['x']),float(a['y'])])
    return np.r_[rotated.min(axis=0),rotated.max(axis=0)]


@pytest.mark.parametrize('rowrot,colrot',[(0,0),(90,90),(45,30),(-45,-30)])
@pytest.mark.parametrize('row_side,col_side',[('right','bottom'),('left','top')])
def test_rotated_long_unicode_names_fit_canvas_and_avoid_body(tmp_path,rowrot,colrot,row_side,col_side):
    names=['Árvíztűrő tükörfúrógép hosszú név '+str(i) for i in range(3)]
    ht=Heatmap(pd.DataFrame(np.arange(9).reshape(3,3),index=names,columns=names),
               row_names_rot=rowrot,column_names_rot=colrot,row_names_side=row_side,column_names_side=col_side,
               dpi=96,width_mm=35,label_policy='all',z_score=False,show_heatmap_legend=False)
    path=tmp_path/'labels.svg';ht.save(path);root=ET.parse(path).getroot()
    w,h=map(float,root.attrib['viewBox'].split()[2:]);l=ht._last_layout
    nodes=[e for e in root.iter() if e.tag.endswith('text') and (e.text or '').startswith('Árvíztűrő')]
    assert len(nodes)==6
    for e in nodes:
        x0,y0,x1,y1=bounds(e)
        assert x0>=-1 and y0>=-1 and x1<=w+1 and y1<=h+1
        # No name glyph box enters the heatmap body.
        assert x1<=l['heatmap_x']+1 or x0>=l['heatmap_x']+l['heatmap_w']-1 or y1<=l['heatmap_y']+1 or y0>=l['heatmap_y']+l['heatmap_h']-1
    row_text=nodes[:3]
    assert all(float(e.attrib.get('transform','rotate(0,').split('(')[1].split(',')[0])==-rowrot for e in row_text)


def test_zero_dendrogram_sizes_hide_only_the_tree_and_negative_sizes_fail():
    ht=Heatmap(np.arange(16).reshape(4,4),row_split=1,column_split=1,row_dend_width_mm=0,column_dend_height_mm=0,dpi=96,use_gpu=False)
    l=ht._compute_layout()
    assert l['row_dendro_w']==0 and l['col_dendro_h']==0
    assert ht.row_linkage is not None and ht.col_linkage is not None
    for setting in ({'row_dend_width_mm':-1},{'column_dend_height_mm':float('nan')}):
        with pytest.raises(ValueError,match='dend'):Heatmap(np.arange(9).reshape(3,3),**setting)._compute_layout()


@pytest.mark.parametrize('row_side,col_side',[('left','top'),('right','bottom')])
def test_dendrogram_sides_and_component_geometry_preserve_tree(tmp_path,row_side,col_side):
    ht=Heatmap(np.arange(16).reshape(4,4),row_split=1,column_split=1,row_dend_side=row_side,column_dend_side=col_side,
               dpi=96,z_score=False,show_rownames=False,show_colnames=False,use_gpu=False)
    ht.save(tmp_path/'tree.svg');l=ht._last_layout
    from tilesig.decorations import components
    boxes=components(ht)
    assert (boxes['row_dend'][0]>=l['heatmap_x']+l['heatmap_w'])==(row_side=='right')
    assert (boxes['column_dend'][1]>=l['heatmap_y']+l['heatmap_h'])==(col_side=='bottom')
    paths=[e for e in ET.parse(tmp_path/'tree.svg').getroot().iter() if e.tag.endswith('polyline')]
    assert len(paths)==6
    ht.save(tmp_path/'tree.png');ht.save(tmp_path/'tree.pdf')


def test_long_titles_fit_canvas_and_zero_name_fonts_emit_no_labels(tmp_path):
    ht=Heatmap([[1.,2.],[3.,4.]],column_title='Árvíztűrő hosszú oszlopcím '*10,row_title='Hosszú sorcím '*10,
               row_fontsize=0,col_fontsize=0,width_mm=30,dpi=96,z_score=False,show_heatmap_legend=False)
    path=tmp_path/'titles.svg';ht.save(path);root=ET.parse(path).getroot()
    nodes=[e for e in root.iter() if e.tag.endswith('text')]
    assert len(nodes)==2
    w,h=map(float,root.attrib['viewBox'].split()[2:])
    for e in nodes:
        x0,y0,x1,y1=bounds(e)
        assert x0>=-1 and y0>=-1 and x1<=w+1 and y1<=h+1


@pytest.mark.parametrize('primitive',[
 '<rect x="10" y="10" width="30" height="30" fill="none" stroke="black" stroke-width="0"/>',
 '<line x1="10" y1="10" x2="40" y2="40" stroke="black" stroke-width="0"/>',
 '<polyline points="10,10 40,10 40,40" fill="none" stroke="black" stroke-width="0"/>',
 '<polygon points="10,10 40,10 40,40" fill="none" stroke="black" stroke-width="0"/>'])
def test_zero_width_stroke_is_invisible_in_native_exports(tmp_path,primitive):
    from tilesig.png_renderer import OrderedPngSink
    from tilesig.unicode_pdf import UnicodePdfSink
    from PIL import Image
    sink=OrderedPngSink(50,50);sink.font_family='DejaVu Sans';sink.dpi=96
    sink.write(primitive);sink.finalize(tmp_path/'zero.png',50,50)
    assert np.asarray(Image.open(tmp_path/'zero.png').convert('RGB')).min()==255
    # The common primitive model must not pass zero-width PDF hairlines on.
    for op in sink._ops:
        if op[0]=='rect':assert op[6] is None
        if op[0]=='polygon':assert op[3] is None
        assert op[0] not in ('line','lines')
    pdf=UnicodePdfSink(50,50,dpi=96);pdf._ops=sink._ops;pdf.finalize(tmp_path/'zero.pdf',50,50)


def test_categorical_missing_default_matches_r_grey_and_custom_color_wins(tmp_path):
    from PIL import Image
    for override,expected in [({},[190,190,190]),({'na_col':'#123456'},[18,52,86])]:
        ht=Heatmap(pd.DataFrame([['A',None],['B','A']]),col={'A':'red','B':'blue'},width_mm=40,dpi=96,
                   show_rownames=False,show_colnames=False,show_heatmap_legend=False,**override)
        path=tmp_path/('na'+str(len(override))+'.png');ht.save(path);l=ht._last_layout
        image=np.asarray(Image.open(path).convert('RGB'))
        pixel=image[int(l['heatmap_y']+l['cell_h']/2),int(l['heatmap_x']+l['cell_w']*1.5)]
        np.testing.assert_array_equal(pixel,expected)


def test_unavailable_font_uses_one_resolved_family_in_all_native_formats(tmp_path):
    from tilesig.style import font_path
    ht=Heatmap([[1.,2.]],font_family='Definitely Missing Heatmap Font 123456',dpi=96,z_score=False)
    path=tmp_path/'font.svg'
    with pytest.warns(UserWarning,match='font'):ht.save(path)
    assert ht._appearance.font_family!='Definitely Missing Heatmap Font 123456'
    assert ht._appearance.font_family in path.read_text()
    ht.save(tmp_path/'font.png');ht.save(tmp_path/'font.pdf')


@pytest.mark.parametrize('dpi',[96,150,300])
def test_visual_components_keep_physical_sizes_across_dpi(dpi):
    ht=Heatmap(np.arange(16).reshape(4,4),width_mm=90,dpi=dpi,row_split=1,column_split=1,
               row_dend_side='right',column_dend_side='bottom',z_score=False,use_gpu=False)
    l=ht._compute_layout()
    assert l['heatmap_w']/dpi*25.4==pytest.approx(90)
    assert l['heatmap_h']/dpi*25.4==pytest.approx(67.5)
    assert l['row_dendro_w']/dpi*25.4==pytest.approx(6)
    assert l['col_dendro_h']/dpi*25.4==pytest.approx(6)
    assert ht.row_fontsize/dpi*72==pytest.approx(12)
    assert ht.col_fontsize/dpi*72==pytest.approx(12)


def test_display_truncation_keeps_full_source_identifiers(tmp_path):
    name='Árvíztűrő őű '+('long_identifier_'*40)
    ht=Heatmap(pd.DataFrame([[1.,2.]],index=[name]),dpi=96,z_score=False)
    path=tmp_path/'metadata.svg';ht.save(path);text=path.read_text()
    nodes=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')]
    assert any((e.text or '').endswith('…') for e in nodes)
    assert ht.row_names.tolist()==[name]


def test_auto_labels_account_for_rotated_along_axis_footprint(tmp_path):
    names=['Long gene name '+str(i) for i in range(20)]
    ht=Heatmap(pd.DataFrame(np.arange(400).reshape(20,20),index=names,columns=names),row_names_rot=90,column_names_rot=0,
               dpi=96,width_mm=90,z_score=False,show_heatmap_legend=False)
    with pytest.warns(UserWarning,match='dense'):ht.save(tmp_path/'thin.svg')
    l=ht._last_layout
    for nodes,along in [(l['row_name_nodes'],1),(l['column_name_nodes'],0)]:
        envelopes=sorted([bounds(ET.fromstring(f'<text x="{n["x"]}" y="{n["y"]}" font-size="{n["size"]}" text-anchor="{n["anchor"]}" transform="rotate({n["rotation"]},0,0)">{n["text"]}</text>')) for n in nodes],key=lambda b:b[along])
        assert len(nodes)<20
        assert all(second[along]>=first[along+2] for first,second in zip(envelopes,envelopes[1:]))


@pytest.mark.parametrize('setting',[{'row_names_rot':float('nan')},{'column_names_rot':float('inf')},{'row_fontsize':-1}])
def test_invalid_name_geometry_fails_before_canvas_allocation(setting):
    with pytest.raises(ValueError):Heatmap([[1.,2.]],dpi=96,**setting)._compute_layout()


@pytest.mark.parametrize('row_side,col_side',[('left','top'),('right','bottom')])
def test_rotated_name_bands_and_titles_do_not_overlap_at_corners(tmp_path,row_side,col_side):
    names=['Árvíztűrő hosszú génfelirat '*3+str(i) for i in range(4)]
    ht=Heatmap(pd.DataFrame(np.arange(16).reshape(4,4),index=names,columns=names),row_names_side=row_side,column_names_side=col_side,
               row_names_rot=45,column_names_rot=30,column_title='Árvíztűrő cím',row_title='Gének',width_mm=60,dpi=96,z_score=False,label_policy='all')
    path=tmp_path/'corner.svg';ht.save(path);l=ht._last_layout
    from tilesig.name_layout import envelope
    def overlaps(a,b):return min(a[2],b[2])-max(a[0],b[0])>.1 and min(a[3],b[3])-max(a[1],b[1])>.1
    groups=[l['row_name_nodes'],l['column_name_nodes'],l['title_nodes']]
    for i,first in enumerate(groups):
        for second in groups[i+1:]:
            assert all(not overlaps(envelope(a,ht._appearance.font_family),envelope(b,ht._appearance.font_family)) for a in first for b in second)


def test_saved_reference_packet_matches_native_physical_sizes_and_r_order():
    import json,re
    from pathlib import Path
    from PIL import Image
    folder=Path(__file__).resolve().parents[1]/'validation/visual-contract'
    cases=json.loads((folder/'cases.json').read_text())
    measurements=pd.read_csv(folder/'r-measurements.tsv',sep='\t')
    assert len(cases)==6 and len(measurements)==36
    assert measurements.order_identical.all()
    for case in cases:
        for g in case['dpi']:
            dpi=g['dpi'];base=folder/case['case'];width=g['canvas_width_px'];height=g['canvas_height_px']
            with Image.open(base/f'python-{dpi}.png') as raster:
                assert raster.size==(width,height)
                assert raster.info['dpi'][0]==pytest.approx(dpi,abs=.1)
            svg=ET.parse(base/f'python-{dpi}.svg').getroot()
            np.testing.assert_allclose(list(map(float,svg.attrib['viewBox'].split())),[0,0,width,height])
            assert float(svg.attrib['width'].removesuffix('mm'))==pytest.approx(width/dpi*25.4,abs=.001)
            pdf=(base/f'python-{dpi}.pdf').read_bytes()
            box=re.search(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]',pdf)
            assert box
            np.testing.assert_allclose([float(box[1]),float(box[2])],[width*72/dpi,height*72/dpi],atol=.001)
            reference=measurements[(measurements['case']==case['case'])&(measurements['dpi']==dpi)]
            np.testing.assert_allclose(reference.body_width_mm,g['body_width_mm'])
            np.testing.assert_allclose(reference.body_height_mm,g['body_height_mm'])


def test_existing_cluster_labels_get_measured_space_and_keep_fractional_centers(tmp_path):
    ht=Heatmap(np.arange(18).reshape(3,6),column_split=['Első hosszú klaszternév őű']*3+['Második hosszú klaszternév őű']*3,
               cluster_columns=False,show_cluster_labels=True,show_rownames=False,show_colnames=False,
               show_heatmap_legend=False,column_title='Csoportok',width_mm=45,dpi=96,z_score=False)
    path=tmp_path/'clusters.svg';ht.save(path);root=ET.parse(path).getroot()
    w,h=map(float,root.attrib['viewBox'].split()[2:]);l=ht._last_layout
    nodes=[e for e in root.iter() if e.tag.endswith('text')]
    assert len(nodes)==3
    for e in nodes:
        x0,y0,x1,y1=bounds(e)
        assert x0>=-1 and y0>=-1 and x1<=w+1 and y1<=h+1
    labels=[e for e in nodes if e.text!='Csoportok']
    expected=l['heatmap_x']+1.5*l['cell_w']
    assert float(labels[0].attrib['x'])==pytest.approx(expected)

"""Independent axis families must survive measurements and every native export."""
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts
from tilesig.name_layout import envelope
from tilesig.png_renderer import OrderedPngSink
from tilesig.style import text_width


def frame():
    return pd.DataFrame([[0.,1.],[2.,3.]],index=['iiii WWWW','row two'],columns=['Column WWW','Column iii'])


def heat(**kwargs):
    return ts.pheatmap(frame(),scale='none',cluster_rows=False,cluster_cols=False,
        show_rownames=True,show_colnames=True,label_policy='all',dpi=96,width_mm=45,**kwargs)


def texts(path):
    return {e.text:e.attrib for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')}


def test_axis_families_drive_measured_nodes_and_exports(tmp_path):
    h=heat(fontfamily='DejaVu Sans',fontfamily_row='DejaVu Sans Mono',fontfamily_col='DejaVu Serif')
    h.save(tmp_path/'axis.svg');nodes=h._last_layout
    for key,family in [('row_name_nodes','DejaVu Sans Mono'),('column_name_nodes','DejaVu Serif')]:
        assert nodes[key] and all(n['family']==family for n in nodes[key])
        for node in nodes[key]:
            assert envelope(node,'DejaVu Sans')==envelope(node,family)
    t=texts(tmp_path/'axis.svg')
    assert t['iiii WWWW']['font-family']=='DejaVu Sans Mono'
    assert t['Column WWW']['font-family']=='DejaVu Serif'
    for suffix in ('png','pdf'):
        path=tmp_path/('axis.'+suffix);h.save(path);assert path.stat().st_size>100
    pdf=(tmp_path/'axis.pdf').read_bytes()
    assert b'DejaVuSansMono' in pdf and b'DejaVuSerif' in pdf
    composed=h+h
    composed.save(tmp_path/'list.svg')
    assert texts(tmp_path/'list.svg')['iiii WWWW']['font-family']=='DejaVu Sans Mono'
    ts.draw_component(h,'column_names',tmp_path/'names.svg')
    assert texts(tmp_path/'names.svg')['Column WWW']['font-family']=='DejaVu Serif'


def test_raster_text_explicit_family_matches_same_global_family(tmp_path):
    from PIL import Image
    markup='<text x="8" y="40" font-size="24" font-family="DejaVu Serif" dominant-baseline="middle">iiii WWWW</text>'
    for name,family in [('explicit','DejaVu Sans'),('global','DejaVu Serif')]:
        sink=OrderedPngSink(200,80);sink.font_family=family;sink.write(markup)
        sink.finalize(str(tmp_path/(name+'.png')),200,80)
    assert np.array_equal(np.asarray(Image.open(tmp_path/'explicit.png')),np.asarray(Image.open(tmp_path/'global.png')))


def test_family_changes_name_truncation_and_omitted_retains_common():
    a=heat(fontfamily='DejaVu Serif');b=heat(fontfamily='DejaVu Serif',fontfamily_row='DejaVu Sans Mono')
    na=a._compute_layout()['row_name_nodes'][0];nb=b._compute_layout()['row_name_nodes'][0]
    assert na.get('family','DejaVu Serif')=='DejaVu Serif'
    assert nb['family']=='DejaVu Sans Mono'
    assert envelope(na,'DejaVu Serif')[2]-envelope(na,'DejaVu Serif')[0] != envelope(nb,'DejaVu Serif')[2]-envelope(nb,'DejaVu Serif')[0]
    np.testing.assert_array_equal(a.df.to_numpy(),b.df.to_numpy())


def test_gp_family_follows_original_ids_and_validates(tmp_path):
    h=heat(row_order=[1,0],row_names_gp={'fontfamily':['DejaVu Sans Mono','DejaVu Serif']})
    h.save(tmp_path/'gp.svg');t=texts(tmp_path/'gp.svg')
    assert t['iiii WWWW']['font-family']=='DejaVu Sans Mono'
    assert t['row two']['font-family']=='DejaVu Serif'
    sub=ts.rename_heatmap(h[['iiii WWWW'],:],rows=['renamed'])
    sub.save(tmp_path/'sub.svg');assert texts(tmp_path/'sub.svg')['renamed']['font-family']=='DejaVu Sans Mono'
    with pytest.raises(TypeError,match='fontfamily'):
        heat(fontfamily_row='DejaVu Serif',row_names_gp={'fontfamily':'DejaVu Sans'})
    for invalid in ('',[],42):
        with pytest.raises((ValueError,TypeError),match='fontfamily'):
            heat(row_names_gp={'fontfamily':invalid})._compute_layout()


def test_missing_axis_family_uses_one_resolved_family_for_metrics_and_svg(tmp_path):
    with pytest.warns(UserWarning,match='font family'):
        h=heat(fontfamily_row='Definitely Missing Axis Font 123456')
        h.save(tmp_path/'fallback.svg')
    node=h._last_layout['row_name_nodes'][0]
    assert node['family']!='Definitely Missing Axis Font 123456'
    assert texts(tmp_path/'fallback.svg')['iiii WWWW']['font-family']==node['family']


def test_font_metadata_survives_copy_and_native_scene_transforms(tmp_path):
    import copy
    from tilesig.api import _ops_svg
    from tilesig.pdf_renderer import PdfSink
    sink=PdfSink(200,80)
    sink.write('<text x="8" y="40" font-size="24" font-family="DejaVu Serif">WWW</text>')
    for copier in (copy.copy,copy.deepcopy):
        font=copier(sink._ops[0][4]);assert font.family=='DejaVu Serif' and isinstance(font,str)
        cloned=copier(sink);svg=_ops_svg(cloned,200,80,96,'DejaVu Sans')
        assert 'font-family="DejaVu Serif"' in svg
    h=heat(fontfamily_row='DejaVu Sans Mono',fontface_row='bold',fontfamily_col='DejaVu Serif',fontface_col='italic')
    for suffix in ('png','pdf'):
        path=tmp_path/('list.'+suffix);(h+h).save(path);assert path.stat().st_size>100
    pdf=(tmp_path/'list.pdf').read_bytes()
    assert b'DejaVuSansMono-Bold' in pdf and b'DejaVuSerif-Italic' in pdf


def test_explicit_common_axis_family_preserves_omitted_layout_and_pixels(tmp_path):
    from PIL import Image
    a=heat();b=heat(fontfamily_row='DejaVu Sans',fontfamily_col='DejaVu Sans')
    for obj,name in ((a,'default'),(b,'explicit')):obj.save(tmp_path/(name+'.png'))
    assert np.array_equal(np.asarray(Image.open(tmp_path/'default.png')),np.asarray(Image.open(tmp_path/'explicit.png')))
    for key in ('full_w','full_h','heatmap_x','heatmap_y','heatmap_w','heatmap_h'):
        assert a._last_layout[key]==b._last_layout[key]


def test_axis_family_uses_same_metrics_for_truncation():
    from tilesig.name_layout import fit_text
    h=heat(fontfamily_row='DejaVu Sans Mono',row_names_max_width_mm=12)
    node=h._compute_layout()['row_name_nodes'][0]
    assert node['text']==fit_text('iiii WWWW',node['size'],12*96/25.4,'DejaVu Sans Mono')
    assert node['text'].endswith('…')

"""A CSS-named native callback fill must survive every native export sink."""
import numpy as np
from PIL import Image
import xml.etree.ElementTree as ET
import tilesig as ts
from tilesig.pdf_renderer import PdfSink


def test_named_callback_color_is_real_png_pixel_and_pdf_fill(tmp_path):
    ann=ts.anno_customize(['A'],graphics={'A':lambda ctx:ctx.rect(fill='purple')},height=20)
    h=ts.Heatmap([[1.]],top_annotation=ann,row_cluster=False,col_cluster=False,z_score=False,dpi=96,show_heatmap_legend=False)
    h.save(tmp_path/'named.svg');h.save(tmp_path/'named.png');h.save(tmp_path/'named.pdf')
    node=next(e for e in ET.parse(tmp_path/'named.svg').getroot().iter() if e.tag.endswith('rect') and e.get('fill')=='purple')
    x=int(float(node.get('x'))+float(node.get('width'))/2);y=int(float(node.get('y'))+float(node.get('height'))/2)
    np.testing.assert_array_equal(np.asarray(Image.open(tmp_path/'named.png').convert('RGB'))[y,x],[128,0,128])
    sink=PdfSink(20,20);sink.write('<rect x="0" y="0" width="10" height="10" fill="purple"/>')
    assert sink._ops[0][5]==(128/255,0,128/255)
    assert PdfSink._color('rebeccapurple')==(102/255,51/255,153/255)
    assert PdfSink._color('none') is None and PdfSink._color('invalid-color') is None

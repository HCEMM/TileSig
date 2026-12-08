"""Round markers share true circle geometry, including subpixel outlines."""
import io
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
import tilesig as ts
from tilesig.graphics import draw_marker
from tilesig.png_renderer import OrderedPngSink
from tilesig.pdf_renderer import PdfSink
from tilesig.unicode_pdf import UnicodePdfSink


def test_dot_default_black_and_optional_edge_override():
    assert ts.DotHeatmap([[1]],[[1]]).dot_edge_color=='#000000'
    assert ts.DotHeatmap([[1]],[[1]],dot_edge_color=None).dot_edge_color is None
    assert ts.DotHeatmap([[1]],[[1]],dot_edge_color='red').dot_edge_color=='#ff0000'


def test_outlined_marker_is_one_true_circle():
    stream=io.StringIO();draw_marker(stream,24,24,8.35,21,col='black',fill='red',linewidth=.8)
    nodes=list(ET.fromstring('<g>'+stream.getvalue()+'</g>'))
    assert len(nodes)==1 and nodes[0].tag=='circle'
    assert nodes[0].get('stroke')=='#000000' and float(nodes[0].get('stroke-width'))==.8


def test_subpixel_circle_has_radial_symmetry_and_black_ring(tmp_path):
    sink=OrderedPngSink(48,48)
    sink.write('<circle cx="24" cy="24" r="8.35" fill="red" stroke="black" stroke-width="1.4"/>')
    sink.finalize(tmp_path/'circle.png',48,48)
    image=np.asarray(Image.open(tmp_path/'circle.png').convert('RGB'))
    np.testing.assert_array_equal(image,np.rot90(image))
    assert np.any((image[:,:,0]<100)&(image[:,:,1]<100)&(image[:,:,2]<100))
    np.testing.assert_array_equal(image[24,24],[255,0,0])


def test_circle_outline_is_retained_in_both_pdf_sinks(tmp_path):
    for cls in [PdfSink,UnicodePdfSink]:
        sink=cls(48,48)
        sink.write('<circle cx="24" cy="24" r="8.35" fill="none" stroke="black" stroke-width=".8"/>')
        assert len(sink._ops)==1 and sink._ops[0][0]=='circle'
        sink.finalize(tmp_path/(cls.__name__+'.pdf'),48,48)
        assert (tmp_path/(cls.__name__+'.pdf')).read_bytes().startswith(b'%PDF')

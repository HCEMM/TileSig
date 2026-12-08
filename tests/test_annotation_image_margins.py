"""Scalar and four-edge image margins share physical fitting geometry."""
import io
from types import SimpleNamespace
import xml.etree.ElementTree as ET
import pytest
from PIL import Image
import tilesig as ts
from tilesig.annotations_extra import AnnotationPanel
from tilesig.style import Appearance


@pytest.mark.parametrize('direction',['up','down','left','right'])
def test_four_edge_image_space_fits_asymmetric_content_rectangle(direction):
    a=Appearance(96);track=ts.anno_image([Image.new('RGB',(20,10),'blue')],space=[1,2,3,4])
    class Sink(io.StringIO):pass
    sink=Sink();sink.plotter=SimpleNamespace(_appearance=a)
    vertical=direction in ('left','right');cross=100.;depth=70.;pixel=100.
    along=160.;near=cross-depth if direction in ('up','left') else cross
    x,y,w,h=(near,along-pixel/2,depth,pixel) if vertical else (along-pixel/2,near,pixel,depth)
    panel=AnnotationPanel(sink,x,y,w,h,(0,),('unit',),(track.df.iloc[0,0],),direction,12)
    track._render(sink,[track.df.iloc[0,0]],[panel],{0:along},cross,depth,pixel,direction,12)
    image=ET.fromstring('<svg>'+sink.getvalue()+'</svg>')[0]
    xx,yy,ww,hh=[float(image.attrib[k]) for k in ['x','y','width','height']]
    top,right,bottom,left=[a.mm(v) for v in [1,2,3,4]]
    ratio=min((w-left-right)/20,(h-top-bottom)/10)
    assert ww==pytest.approx(20*ratio) and hh==pytest.approx(10*ratio)
    assert xx+ww/2==pytest.approx(x+left+(w-left-right)/2)
    assert yy+hh/2==pytest.approx(y+top+(h-top-bottom)/2)


@pytest.mark.parametrize('value',[[1,2],[1,2,3],[-1,0,0,0],[1,float('nan'),1,1],[True,1,1,1],[1,float('inf'),1,1]])
def test_image_margin_vector_rejects_invalid_shape_or_values(value):
    with pytest.raises(ValueError,match='space'):ts.anno_image(['unused.png'],space=value)

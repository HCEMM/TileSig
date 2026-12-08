import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
from PIL import Image
import tilesig as ts
import pytest


def test_3d_heatmap_draws_portable_prism_faces(tmp_path):
    assert hasattr(ts,'Heatmap3D')
    p=ts.Heatmap3D(pd.DataFrame([[1.,2.],[3.,4.]]),cluster_rows=False,cluster_columns=False,dpi=96)
    p.save(tmp_path/'3d.svg');p.save(tmp_path/'3d.png');p.save(tmp_path/'3d.pdf')
    root=ET.parse(tmp_path/'3d.svg').getroot()
    assert sum(e.tag.endswith('polygon') for e in root.iter())==8
    assert np.asarray(Image.open(tmp_path/'3d.png').convert('RGB')).std()>0
    assert (tmp_path/'3d.pdf').read_bytes().startswith(b'%PDF')


def test_polygon_primitives_are_not_dropped_by_raster_sink(tmp_path):
    from tilesig.png_renderer import OrderedPngSink
    p=OrderedPngSink(30,30)
    p.write('<polygon points="5,5 25,5 25,25 5,25" fill="#00ff00" stroke="black"/>')
    p.finalize(tmp_path/'polygon.png',30,30)
    image=np.asarray(Image.open(tmp_path/'polygon.png').convert('RGB'))
    np.testing.assert_array_equal(image[15,15],[0,255,0])


def test_3d_rejects_negative_values_like_r_reference():
    with pytest.raises(ValueError,match='nonnegative'):ts.Heatmap3D([[-1.,1.]])


def test_embedded_images_preserve_alpha_in_native_raster(tmp_path):
    import cv2
    from tilesig.png_renderer import OrderedPngSink
    pixels=np.empty((2,2,4),np.uint8);pixels[:]=[0,0,255,128]
    _,encoded=cv2.imencode('.png',pixels)
    p=OrderedPngSink(4,4);p.write_image(0,0,4,4,encoded.tobytes());p.finalize(tmp_path/'alpha.png',4,4)
    actual=np.asarray(Image.open(tmp_path/'alpha.png').convert('RGB'))[1,1]
    np.testing.assert_allclose(actual,[255,127,127],atol=1)

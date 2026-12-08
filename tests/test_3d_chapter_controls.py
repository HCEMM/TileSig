"""Projected-prism broadcast and native drawing contracts, Chapter12."""
import math
from io import StringIO
import xml.etree.ElementTree as ET
import numpy as np
import pytest
import tilesig as ts


def primitives(**kwargs):
    sink=StringIO();ts.bar3D(sink,**kwargs)
    return list(ET.fromstring('<svg>'+sink.getvalue()+'</svg>'))


def points(node):return np.array([[float(v) for v in pair.split(',')] for pair in node.get('points').split()])


def test_bar3d_broadcasts_one_angle_per_bar():
    nodes=primitives(x=[0,30,60],y=50,width=10,height=20,depth=8,theta=[0,60,90],fill=['red','green','blue'])
    assert len(nodes)==9
    for i,(dx,dy) in enumerate([(8,0),(4,4*math.sqrt(3)),(0,8)]):
        cap=points(nodes[i*3+2])
        np.testing.assert_allclose(cap[1]-cap[0],[dx,-dy],atol=1e-10)


def test_bar3d_angle_participates_in_numpy_geometry_broadcast():
    nodes=primitives(x=np.array([[0],[30]]),y=50,width=10,height=20,depth=8,theta=np.array([0,90]))
    assert len(nodes)==12
    assert [float(nodes[i].get('x')) for i in range(0,12,3)]==[0,0,30,30]


@pytest.mark.parametrize('angles',[[0,float('nan')],[-1,30],[30,91]])
def test_bar3d_rejects_invalid_members_of_angle_vectors(angles):
    with pytest.raises(ValueError,match='theta'):
        primitives(x=[0,30],y=50,width=10,height=20,theta=angles)


def test_heatmap3d_can_use_an_explicit_neutral_base_in_native_exports(tmp_path):
    from PIL import Image
    p=ts.Heatmap3D([[1.,2.]],base_color='white',col=['red','blue'],row_cluster=False,col_cluster=False,
        width=60,height=25,dpi=96,show_heatmap_legend=False,show_row_names=False,show_column_names=False)
    for fmt in ['png','svg','pdf']:p.save(tmp_path/('base.'+fmt))
    l=p._last_layout
    pixel=np.array(Image.open(tmp_path/'base.png').convert('RGB'))[round(l['heatmap_y']+2),round(l['heatmap_x']+2)]
    np.testing.assert_array_equal(pixel,[255,255,255])
    assert (tmp_path/'base.pdf').read_bytes().startswith(b'%PDF-')
    nodes=list(ET.parse(tmp_path/'base.svg').iter())
    floor=next(n for n in nodes if n.tag.endswith('rect') and n.get('fill')=='#ffffff' and abs(float(n.get('width'))-l['heatmap_w'])<1e-6)
    assert nodes.index(floor)<next(i for i,n in enumerate(nodes) if n.tag.endswith('polygon'))


def test_heatmap3d_none_base_keeps_default_native_picture(tmp_path):
    from PIL import Image
    for key,opts in [('default',{}),('explicit',{'base_color':None})]:
        p=ts.Heatmap3D([[1.,2.]],row_cluster=False,col_cluster=False,dpi=96,**opts)
        p.save(tmp_path/(key+'.png'))
    np.testing.assert_array_equal(np.array(Image.open(tmp_path/'default.png')),np.array(Image.open(tmp_path/'explicit.png')))


def test_vertical_projection_keeps_depth_at_full_front_width():
    plot=ts.Heatmap3D([[1.]],bar_width=1,bar_angle=90,depth=.15,
        width=30,height=30,dpi=96,row_cluster=False,col_cluster=False)
    root=ET.fromstring(ts.draw(plot))
    cap=[node for node in root.iter() if node.tag.endswith('polygon')][1]
    offset=points(cap)[1]-points(cap)[0]
    l=plot._last_layout
    np.testing.assert_allclose(offset,[0,-min(l['cell_w'],l['cell_h'])*.15],atol=1e-10)


@pytest.mark.parametrize('limits',[(-2,-1),(0,float('nan'))])
def test_automatic_prisms_reject_invalid_prepared_values_before_drawing(limits):
    plot=ts.Heatmap3D([[1.,2.]],vmin=limits[0],vmax=limits[1],base_color='white',
        row_cluster=False,col_cluster=False,show_heatmap_legend=False,width=50,height=20,dpi=96)
    with pytest.raises(ValueError,match='finite nonnegative prepared values'):
        ts.draw(plot)

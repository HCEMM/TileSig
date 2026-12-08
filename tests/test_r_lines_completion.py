"""Real native smoothed line geometry and independent marker styles."""
import io
from types import SimpleNamespace
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
from tilesig import anno_lines


def draw(track,direction='down',bounds=None):
    out=io.StringIO();n=len(track.df)
    renderer=SimpleNamespace(_auto_font=lambda _:10,_auto_annot_height=lambda _:40,
                             _matrix_sorted=np.zeros((n,n)))
    track.draw(out,80,80,20,bounds or ((0,n),),7,direction,renderer)
    return ET.fromstring('<svg>'+out.getvalue()+'</svg>')


def points(node):
    return np.array([[float(x) for x in p.split(',')] for p in node.get('points').split()])


@pytest.mark.parametrize('direction',['down','up','left','right'])
def test_smooth_is_actual_quadratic_local_fit_with_dense_native_geometry(direction):
    root=draw(anno_lines(np.arange(8.)**2,smooth=True,ylim=(0,49),extend=0,axis=False,border=False),direction)
    curves=root.findall('polyline')
    assert len(curves)==1
    xy=points(curves[0]);assert len(xy)==100
    along=xy[:,1] if direction in ('left','right') else xy[:,0]
    cross=xy[:,0] if direction in ('left','right') else xy[:,1]
    expected=4+32*((along-90)/20)**2/49
    np.testing.assert_allclose(cross,80+(-1 if direction in ('up','left') else 1)*expected,atol=.001)
    assert len(root.findall('circle'))==8


def test_marker_gp_is_separate_from_line_gp_and_follows_original_ids():
    ann=anno_lines(pd.Series([0.,1.,2.],index=['A','B','C']),add_points=True,
                   gp={'col':'blue','lwd':4},pt_gp={'col':['red','green','black']},axis=False,border=False)
    ann.df=ann.df.reindex(['C','A','B'])
    root=draw(ann)
    assert root.find('polyline').get('stroke')=='#0000ff'
    assert [c.get('fill') for c in root.findall('circle')]==['#000000','#ff0000','#008000']


def test_marker_gp_matrix_recycles_by_series():
    root=draw(anno_lines([[0,1],[1,2],[2,3]],add_points=True,gp={'col':'blue'},
                        pt_gp={'col':['red','green']},axis=False,border=False))
    assert [c.get('fill') for c in root.findall('circle')]==['#ff0000','#008000']*3


def test_smooth_preserves_split_and_missing_gaps_and_explicit_point_optout():
    ann=anno_lines([0.,1.,2.,np.nan,4.,5.,6.,7.],smooth=True,add_points=False,axis=False,border=False)
    root=draw(ann,bounds=((0,5),(5,8)))
    curves=root.findall('polyline');assert len(curves)==2
    assert all(len(points(c))==100 for c in curves)
    assert not root.findall('circle')
    assert points(curves[0])[:,0].max()<points(curves[1])[:,0].min()


def test_omitted_and_false_smoothing_retain_original_svg():
    common={'axis':False,'border':False}
    a=draw(anno_lines([1.,4.,2.],**common));b=draw(anno_lines([1.,4.,2.],smooth=False,**common))
    assert ET.tostring(a)==ET.tostring(b)
    assert len(points(a.find('polyline')))==3


@pytest.mark.parametrize('opts',[{'smooth':'yes'},{'pt_gp':{'lty':2}}])
def test_invalid_controls_reject(opts):
    with pytest.raises((TypeError,ValueError)):anno_lines([1.,2.,3.],**opts)


def test_point_fill_and_width_have_real_marker_geometry():
    root=draw(anno_lines([0.,1.,0.],add_points=True,pch=21,gp={'col':'blue','lwd':5},
                        pt_gp={'col':'red','fill':'yellow','lwd':2},axis=False,border=False))
    assert root.find('polyline').get('stroke-width')=='5'
    assert [c.get('fill') for c in root.findall('circle')]==['#ffff00']*3
    outlines=root.findall('circle')
    assert len(outlines)==3
    assert all(p.get('stroke')=='#ff0000' and p.get('stroke-width')=='2.0' for p in outlines)


def test_smoothing_and_marker_styles_survive_native_pdf_scene_parser():
    from tilesig.pdf_renderer import PdfSink
    track=anno_lines([0.,1.,4.,9.,16.,25.,36.,49.],smooth=True,
                     gp={'col':'blue'},pt_gp={'col':'red'},axis=False,border=False)
    sink=PdfSink(page_w=300,page_h=200)
    renderer=SimpleNamespace(_auto_font=lambda _:10,_auto_annot_height=lambda _:40,
                             _matrix_sorted=np.zeros((8,8)))
    track.draw(sink,80,80,20,((0,8),),7,'down',renderer)
    lines=[op for op in sink._ops if op[0]=='lines']
    assert len(lines)==1 and len(lines[0][1])==99
    assert len([op for op in sink._ops if op[0]=='circle'])==8


def test_three_observation_fit_retains_quadratic_at_boundary_neighborhoods():
    from tilesig.annotations_extra import LinesAnnotation
    x,y=LinesAnnotation._smooth_run([0.,1.,2.],[0.,1.,4.])
    np.testing.assert_allclose(y,x*x,atol=1e-7)

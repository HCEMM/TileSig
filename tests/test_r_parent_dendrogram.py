"""Parent separator geometry on the retained native split tree and sinks."""
import io
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import pytest

from tilesig import Heatmap

TREE=np.array([[0,1,2,2],[2,3,4,2],[4,5,10,4]],float)


def plot(flag=None):
    opts={} if flag is None else {'show_parent_dend_line':flag}
    return Heatmap(pd.DataFrame(np.arange(12.).reshape(4,3)),cluster_rows=TREE,
                   row_split=2,cluster_columns=False,z_score=False,dpi=96,**opts)


def paths(h,side='top',breaks=(2,)):
    out=io.StringIO()
    h._write_dendro_paths(out,TREE,100,100,side,10,20,cell_size=20,
                          breaks=np.array(breaks),gap_pixels=10)
    return ET.fromstring('<svg>'+out.getvalue()+'</svg>')


def separator(root):
    return [p for p in root if p.attrib.get('class')=='parent-dend-separator']


@pytest.mark.parametrize('side,constant', [('top',80.),('bottom',60.),('left',70.),('right',50.)])
def test_true_marks_native_child_parent_boundary_on_each_side(side,constant):
    root=paths(plot(True),side)
    marks=separator(root)
    assert len(marks)>2
    for mark in marks:
        points=np.array([[float(v) for v in pair.split(',')] for pair in mark.attrib['points'].split()])
        axis=1 if side in ('top','bottom') else 0
        np.testing.assert_allclose(points[:,axis],constant)
    # Actual explicit dash fragments ensure native PDF/PNG parsers see gaps.
    assert all('stroke-dasharray' not in mark.attrib for mark in marks)
    assert len([p for p in root if not p.attrib.get('class')])==3


def test_omitted_and_false_preserve_tree_geometry_and_numeric_state():
    omitted=plot();disabled=plot(False);enabled=plot(True)
    for h in (omitted,disabled,enabled):h._compute_clustering()
    assert ET.tostring(paths(omitted))==ET.tostring(paths(disabled))
    assert not separator(paths(disabled))
    for name in ('row_linkage','_row_order','_matrix_sorted','row_breaks'):
        np.testing.assert_array_equal(getattr(omitted,name),getattr(enabled,name))


def test_numpy_boolean_true_is_not_silently_ignored():
    assert separator(paths(plot(np.bool_(True))))


@pytest.mark.parametrize('breaks',[(),(1,3)])
def test_no_marker_without_complete_child_subtrees(breaks):
    assert not separator(paths(plot(True),breaks=breaks))


def test_export_sinks_include_actual_separator_segments(tmp_path):
    from tilesig.pdf_renderer import PdfSink
    h=plot(True)
    plain=plot(False)
    for obj in (h,plain):
        obj.save(str(tmp_path/('on' if obj is h else 'off'))+'.svg')
    assert 'parent-dend-separator' in (tmp_path/'on.svg').read_text()
    assert 'parent-dend-separator' not in (tmp_path/'off.svg').read_text()
    # Native scene parser must receive the same fragmented lines used in SVG.
    sink=PdfSink(page_w=200,page_h=200)
    sink.write('<g stroke="black" fill="none">')
    h._write_dendro_paths(sink,TREE,100,100,'top',10,20,cell_size=20,breaks=np.array([2]),gap_pixels=10)
    sink.write('</g>')
    assert len(sink._ops)>3
    h.save(str(tmp_path/'on.pdf'));h.save(str(tmp_path/'on.png'))
    assert (tmp_path/'on.pdf').read_bytes().startswith(b'%PDF-')
    from PIL import Image
    assert Image.open(tmp_path/'on.png').width>0


@pytest.mark.parametrize('axis',['row','column'])
def test_categorical_split_has_display_only_child_parent_tree(axis):
    frame=pd.DataFrame([[0.,1.,4.],[1.,0.,3.],[9.,7.,2.],[8.,6.,1.]])
    if axis=='column':frame=frame.T
    options={axis+'_split':['A','A','B','B'],'show_parent_dend_line':True,'z_score':False,'use_gpu':False}
    h=Heatmap(frame,**options)
    h._compute_clustering()
    key='row' if axis=='row' else 'col'
    assert getattr(h,key+'_linkage') is None
    order=getattr(h,'_'+key+'_order').copy();values=h._matrix_sorted.copy()
    svg=h._render_svg()[0]
    assert 'parent-dend-separator' in svg
    assert getattr(h,key+'_linkage') is None
    np.testing.assert_array_equal(getattr(h,'_'+key+'_order'),order)
    np.testing.assert_array_equal(h._matrix_sorted,values)


def test_display_tree_distance_workspace_is_guarded():
    from tilesig.parent_dendrogram import display_linkage
    h=Heatmap(pd.DataFrame([[0.,1.,4.],[1.,0.,3.],[9.,7.,2.],[8.,6.,1.]]),
              row_split=['A','A','B','B'],show_parent_dend_line=True,z_score=False,use_gpu=False,ordering=None)
    h._compute_clustering()
    h._visual_options['max_clustering_bytes']=1
    with pytest.raises(ValueError,match='workspace.*max_clustering_bytes'):
        display_linkage(h,'row')


def test_display_tree_rejects_nonhierarchical_clustering():
    from tilesig.parent_dendrogram import display_linkage
    h=Heatmap(pd.DataFrame([[0.,1.,4.],[1.,0.,3.],[9.,7.,2.],[8.,6.,1.]]),
              row_split=['A','A','B','B'],show_parent_dend_line=True,z_score=False,use_gpu=False,ordering=None)
    h._compute_clustering();h.cluster_method='kmeans'
    with pytest.raises(ValueError,match='hierarchical'):
        display_linkage(h,'row')

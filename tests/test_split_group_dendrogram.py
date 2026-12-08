"""Split trees end at visual block centers, without changing scientific state."""
import io
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import pytest

from tilesig import Heatmap, HeatmapConfig


def frame():
    return pd.DataFrame([[0, 1, 2], [1, 2, 0], [4, 0, 2],
                         [7, 4, 0], [6, 5, 1], [8, 3, 2]], dtype=float)


@pytest.mark.parametrize('axis', ['row', 'column'])
@pytest.mark.parametrize('side', ['near', 'far'])
def test_default_tree_has_one_centered_leaf_per_unequal_block(axis, side):
    matrix=frame() if axis=='row' else frame().T
    opts={axis+'_split':['A','A','B','C','C','C'], 'cluster_rows':False,
          'cluster_columns':False, 'z_score':False, 'dpi':127,
          axis+'_gap':[2,5], 'width':50, 'height':60}
    orient=('left' if side=='near' else 'right') if axis=='row' else ('top' if side=='near' else 'bottom')
    opts[axis+'_dend_side']=orient
    h=Heatmap(matrix, **opts)
    layout=h._compute_layout();key='row' if axis=='row' else 'col'
    tree=getattr(h,'_display_'+key+'_linkage')
    assert tree is not None
    assert tree.shape==(2,4)  # Three blocks, not six sample leaves.
    assert layout['row_dendro_w' if axis=='row' else 'col_dendro_h']==pytest.approx(30)
    out=io.StringIO()
    # Hand geometry: blocks [0:2], [2:3], [3:6], cell=10, gaps 4 and 9.
    h._write_dendro_paths(out,tree,100,100,orient,0,0,cell_size=10,
                         breaks=np.array([2,3]),gap_pixels=np.array([4,9]))
    root=ET.fromstring('<svg>'+out.getvalue()+'</svg>')
    lines=root.findall('polyline')
    assert len(lines)==2
    leaf_coords=[]
    for line in lines:
        points=np.array([[float(v) for v in pair.split(',')] for pair in line.attrib['points'].split()])
        for point in (points[0],points[-1]):
            baseline=0 if orient in ('bottom','right') else 100
            height_axis=0 if axis=='row' else 1
            if point[height_axis]==baseline:leaf_coords.append(point[1-height_axis])
    assert sorted(leaf_coords)==[10,29,58]


def test_group_display_preserves_values_order_and_scientific_tree():
    options=dict(row_split=3,column_split=2,ordering=None,z_score=False,use_gpu=False)
    group=Heatmap(frame(),**options)
    full=Heatmap(frame(),split_dendrogram='full',**options)
    group._compute_layout();full._compute_layout()
    assert group._display_row_linkage.shape[0]==len(group.row_breaks)
    for name in ('row_linkage','col_linkage','_matrix_sorted','_row_order','_col_order','row_breaks','col_breaks'):
        np.testing.assert_array_equal(getattr(group,name),getattr(full,name))
    np.testing.assert_array_equal(full._display_row_linkage,full.row_linkage)


def test_default_auto_splits_draw_and_manual_sizes_work():
    h=Heatmap(frame(),row_split=['A','A','B','B','C','C'],column_split=2,
              row_dend_width=4,column_dend_height=8,dpi=127,z_score=False,use_gpu=False)
    layout=h._compute_layout()
    assert layout['row_dendro_w']==20
    assert layout['col_dendro_h']==40
    assert h.row_linkage is None and h.col_linkage is None


@pytest.mark.parametrize('options',[{'show_row_dend':False},{'cluster_dendrogram':False},{'row_dend_width':0}])
def test_hidden_group_tree_reserves_no_space(options):
    h=Heatmap(frame(),row_split=['A','A','B','B','C','C'],**options)
    assert h._compute_layout()['row_dendro_w']==0


def test_single_categorical_block_uses_item_limit_and_numeric_one_keeps_full_tree():
    single=Heatmap(frame(),row_split=['A']*6,z_score=False,use_gpu=False)
    assert single._compute_layout()['row_dendro_w']>0
    assert single._display_row_linkage.shape==(5,4)
    full=Heatmap(frame(),row_split=1,z_score=False,use_gpu=False)
    assert full._compute_layout()['row_dendro_w']>0
    assert full._display_row_linkage.shape==(5,4)


@pytest.mark.parametrize('mode',['bad',False,[],None])
def test_invalid_split_dendrogram_mode_is_rejected(mode):
    with pytest.raises((ValueError,TypeError),match='split_dendrogram'):
        Heatmap(frame(),split_dendrogram=mode)


def test_config_group_mode_and_full_mode_round_trip(tmp_path):
    config=HeatmapConfig(split_dendrogram='full')
    path=tmp_path/'config.yaml';config.to_yaml(path)
    assert HeatmapConfig.from_yaml(path).split_dendrogram=='full'


@pytest.mark.parametrize('profiles',[[0.,0.,2.],[0.,0.,0.],[0.,0.,1.,100000.]])
def test_equal_or_tiny_profile_distances_keep_every_terminal_branch_visible(profiles):
    h=Heatmap(np.array(profiles)[:,None],row_split=list('ABCD')[:len(profiles)],cluster_rows=False,
              z_score=False,use_gpu=False)
    h._compute_layout();out=io.StringIO()
    tree=h._display_row_linkage
    h._write_dendro_paths(out,tree,60,90,'left',0,0,cell_size=30,breaks=h.row_breaks)
    root=ET.fromstring('<svg>'+out.getvalue()+'</svg>')
    visible=[]
    for line in root.findall('polyline'):
        points=np.array([[float(v) for v in pair.split(',')] for pair in line.attrib['points'].split()])
        for tip,next_point in ((points[0],points[1]),(points[3],points[2])):
            if tip[0]==60 and next_point[0]<60:visible.append(tip[1])
    assert sorted(visible)==([15,45,75] if len(profiles)==3 else [15,45,75,105])
    assert np.count_nonzero(np.asarray(tree)[:,2]==0)>=1


def test_deep_tied_group_tree_drawing_avoids_recursive_sample_tree_traversal():
    n=1100
    h=Heatmap(np.ones((n,1)),row_split=np.arange(n),cluster_rows=False,z_score=False,
              use_gpu=False,show_row_names=False,row_gap=0)
    h._compute_layout();out=io.StringIO()
    h._write_dendro_paths(out,h._display_row_linkage,60,2200,'left',0,0,
                         cell_size=2,breaks=h.row_breaks)
    assert out.getvalue().count('<polyline')==n-1


def test_group_means_read_deferred_permutation_in_chunks_without_full_conversion():
    from tilesig.gpu_raster import OrderedMatrix
    from tilesig.parent_dendrogram import display_linkage
    class Bounded(OrderedMatrix):
        def __array__(self,*args,**kwargs):raise AssertionError('full conversion')
        @property
        def T(self):raise AssertionError('full transpose')
    h=Heatmap(frame(),row_split=['A','A','B','B','C','C'],column_split=['X','Y','Y'],
              cluster_rows=False,cluster_columns=False,z_score=False,use_gpu=False)
    h._compute_clustering()
    h._matrix_sorted=Bounded(h._matrix_sorted,np.arange(6),np.arange(3))
    assert display_linkage(h,'row').shape==(2,4)
    assert display_linkage(h,'col').shape==(1,4)


def test_workspace_guard_is_skipped_for_zero_sized_tree_band():
    h=Heatmap(frame(),row_split=['A','A','B','B','C','C'],cluster_rows=False,
              cluster_columns=False,z_score=False,row_dend_width=0,max_clustering_bytes=1,ordering=None)
    assert h._compute_layout()['row_dendro_w']==0


def test_group_workspace_guard_precedes_profile_allocation():
    from tilesig.parent_dendrogram import display_linkage
    h=Heatmap(frame(),row_split=['A','A','B','B','C','C'],cluster_rows=False,z_score=False)
    h._compute_clustering();h._visual_options['max_clustering_bytes']=1
    with pytest.raises(ValueError,match='split dendrogram workspace'):
        display_linkage(h,'row')


def test_shared_row_tree_uses_reference_profiles_when_last_panel_draws_it():
    from tilesig import HeatmapList
    h=Heatmap(frame(),row_split=['A','A','B','C','C','C'],cluster_rows=False,
              z_score=False,row_dend_side='right',row_dend_width=9,use_gpu=False)
    other=Heatmap(frame().iloc[::-1]*np.array([9,1,3]),z_score=False,use_gpu=False)
    group=HeatmapList(h,other)
    group._scene()
    owner=group._composed_views[-1]
    np.testing.assert_array_equal(owner._display_row_linkage,h._display_row_linkage)
    assert owner._last_layout['row_dendro_w']==pytest.approx(9*owner.dpi/25.4)


def test_categorical_cell_group_tree_is_invariant_to_category_code_assignment():
    data=pd.DataFrame([['red','blue'],['red','red'],['blue','blue'],
                       ['green','blue'],['green','red'],['green','green']])
    opts=dict(row_split=['A','A','B','B','C','C'],use_gpu=False)
    a=Heatmap(data,col={'red':'red','blue':'blue','green':'green'},**opts)
    b=Heatmap(data.replace({'red':'z','blue':'x','green':'y'}),col={'z':'red','x':'blue','y':'green'},**opts)
    a._compute_layout();b._compute_layout()
    np.testing.assert_allclose(a._display_row_linkage,b._display_row_linkage)


def test_prepared_numeric_storage_can_be_reused_with_full_or_group_display():
    from tilesig import prepare_heatmap
    prepared=prepare_heatmap(frame(),row_split=3,ordering=None,z_score=False,use_gpu=False)
    full=prepared.heatmap(split_dendrogram='full')
    group=prepared.heatmap(split_dendrogram='groups')
    full._compute_layout();group._compute_layout()
    assert full._matrix_sorted is group._matrix_sorted
    assert full._display_row_linkage.shape==(5,4)
    assert group._display_row_linkage.shape==(2,4)


def test_group_tree_is_shared_by_svg_pdf_png_and_component_exports(tmp_path):
    from tilesig import draw_component
    from PIL import Image
    h=Heatmap(frame(),row_split=['A','A','B','C','C','C'],column_split=['X','Y','Y'],
              cluster_rows=False,cluster_columns=False,z_score=False,use_gpu=False,
              show_row_names=False,show_column_names=False,show_heatmap_legend=False,dpi=96)
    for extension in ('svg','pdf','png'):h.save(tmp_path/('groups.'+extension))
    root=ET.fromstring((tmp_path/'groups.svg').read_text())
    assert len(root.findall('.//{http://www.w3.org/2000/svg}polyline'))==3
    assert (tmp_path/'groups.pdf').read_bytes().startswith(b'%PDF-')
    with Image.open(tmp_path/'groups.png') as img:
        assert img.size==(int(h._last_layout['full_w']),int(h._last_layout['full_h']))
    tree_svg=draw_component(h,'row_dend')
    # The component's native scene serializes each U as three line segments.
    tree_root=ET.fromstring(tree_svg)
    assert len(tree_root.findall('.//{http://www.w3.org/2000/svg}line'))==6


def test_compressed_split_uses_current_display_block_centers():
    h=Heatmap(frame(),row_split=['A','A','B','B','C','C'],row_compression=2,
              cluster_rows=False,cluster_columns=False,z_score=False,use_gpu=False,ordering=None)
    h._compute_layout()
    assert h._matrix_sorted.shape[0]==3
    np.testing.assert_array_equal(h._display_row_linkage._display_block_bounds,[0,1,2,3])


def test_aligned_composition_does_not_build_discarded_secondary_shared_tree():
    from tilesig import HeatmapList
    opts=dict(cluster_rows=False,cluster_columns=False,ordering=None,z_score=False,use_gpu=False)
    ref=Heatmap(frame(),row_dendrogram='none',**opts)
    secondary=Heatmap(frame(),row_split=list('ABCDEF'),max_clustering_bytes=32,**opts)
    group=HeatmapList(ref,secondary)
    group._scene(render=False)
    assert all(view._last_layout['row_dendro_w']==0 for view in group._composed_views)
    assert secondary.row_dendro is True


def test_shared_full_tree_keeps_reference_separator_and_height_transform():
    from tilesig import HeatmapList
    tree=np.array([[0,1,2,2],[2,3,4,2],[4,5,10,4]],float)
    matrix=frame().iloc[:4]
    ref=Heatmap(matrix,cluster_rows=tree,row_split=2,cluster_columns=False,
                z_score=False,row_dend_side='right',show_parent_dend_line=True,dendro_power=.5)
    other=Heatmap(matrix,z_score=False)
    group=HeatmapList(ref,other)
    group._scene(render=False)
    owner=group._composed_views[-1]
    def paths(obj):
        out=io.StringIO()
        obj._write_dendro_paths(out,ref._display_row_linkage,60,120,'right',0,0,
                              cell_size=30,breaks=ref.row_breaks)
        return out.getvalue()
    assert 'parent-dend-separator' in paths(owner)
    assert paths(owner)==paths(ref)

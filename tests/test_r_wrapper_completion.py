"""Effects, geometry and failures for formerly unsupported pheatmap controls."""
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
from scipy.cluster.hierarchy import leaves_list
import tilesig as ts


def matrix():return pd.DataFrame([[0.,1.,4.],[1.,2.,5.],[10.,11.,8.],[11.,12.,9.]],index=list('abcd'),columns=list('XYZ'))


def test_cell_dimensions_are_points_per_displayed_cell(tmp_path):
    h=ts.pheatmap(matrix(),cellwidth=12,cellheight=9,scale='none',cluster_rows=False,cluster_cols=False,dpi=144,label_policy='all')
    h.save(tmp_path/'cells.svg');l=h._last_layout
    assert l['cell_w']==pytest.approx(24) and l['cell_h']==pytest.approx(18)


@pytest.mark.parametrize('opts',[{'cellwidth':0},{'cellheight':float('inf')},{'cellwidth':10,'width':40}])
def test_invalid_or_conflicting_cell_sizes_reject(opts):
    with pytest.raises((TypeError,ValueError),match='cell|width'):ts.pheatmap(matrix(),**opts)


def test_custom_breaks_bin_and_saturate_with_explicit_domain():
    h=ts.pheatmap(matrix(),color=['blue','red'],breaks=[0,5,10],scale='none',cluster_rows=False,cluster_cols=False)
    np.testing.assert_array_equal(h.cmap([-1,0,4.9,5,10,11],bytes=True),[[0,0,255]]*3+[[255,0,0]]*3)
    assert h.vmin==0 and h.vmax==10
    assert h.cmap(np.array([np.nan]),bytes=True).shape==(1,3)


def test_equal_length_breaks_use_continuous_native_mapping():
    h=ts.pheatmap(matrix(),color=['blue','white','red'],breaks=[0,5,10],scale='none')
    np.testing.assert_array_equal(h.cmap([0,5,10],bytes=True),[[0,0,255],[255,255,255],[255,0,0]])


@pytest.mark.parametrize('breaks',[[0,0,1],[2,1,0],[0,float('nan'),10]])
def test_invalid_breaks_reject(breaks):
    with pytest.raises(ValueError,match='breaks'):ts.pheatmap(matrix(),color=['blue','red'],breaks=breaks)


def test_kmeans_k_aggregates_input_and_exposes_membership():
    original=matrix();before=original.copy(deep=True)
    h=ts.pheatmap(original,kmeans_k=2,scale='none',cluster_rows=False,cluster_cols=False,random_state=12)
    membership=h.kmeans_membership
    assert set(membership.index)==set(original.index) and len(h.kmeans_centers)==2
    for group,ids in membership.groupby(membership):
        np.testing.assert_allclose(h.kmeans_centers.loc[group],original.loc[ids.index].mean())
    assert h.raw_matrix.shape==(2,3)
    pd.testing.assert_frame_equal(original,before)


def test_kmeans_input_aggregation_rejects_ambiguous_row_annotations():
    with pytest.raises(ValueError,match='kmeans_k.*annotation'):ts.pheatmap(matrix(),kmeans_k=2,annotation_row=pd.DataFrame({'a':[1,2,3,4]},index=list('abcd')))


def test_clustering_callback_changes_real_tree_and_display_order():
    seen=[]
    def reverse_children(tree,values):
        seen.append(values.copy());result=tree.copy();result[:,:2]=result[:,:2][:,::-1];return result
    h=ts.pheatmap(matrix(),scale='none',cluster_rows=True,cluster_cols=False,clustering_method='complete',clustering_callback=reverse_children)
    assert len(seen)==1
    np.testing.assert_array_equal(seen[0],matrix())
    np.testing.assert_array_equal(ts.row_order(h),leaves_list(h.row_linkage))
    np.testing.assert_array_equal(h._matrix_sorted,matrix().to_numpy()[ts.row_order(h)])
    assert list(ts.row_order(h))==[3,2,1,0]


def test_bad_callback_tree_fails_validation():
    with pytest.raises(ValueError,match='linkage|tree|shape'):ts.pheatmap(matrix(),cluster_rows=True,cluster_cols=False,clustering_callback=lambda z,x:np.zeros((1,1)))


def test_annotation_alias_and_drop_levels_copy_input(tmp_path):
    ann=pd.DataFrame({'group':pd.Categorical(['A','A','B'],categories=['A','B','unused'])},index=list('XYZ'))
    for drop in [True,False]:
        h=ts.pheatmap(matrix(),annotation=ann,drop_levels=drop,scale='none',cluster_rows=False,cluster_cols=False)
        h.save(tmp_path/f'annotation-{drop}.svg')
        text=(tmp_path/f'annotation-{drop}.svg').read_text()
        assert ('>unused<' in text) is (not drop)
    assert list(ann.group.cat.categories)==['A','B','unused']


def test_font_faces_and_explicit_file_and_draw_are_effective(tmp_path):
    calls=[];path=tmp_path/'saved.svg'
    h=ts.pheatmap(matrix(),scale='none',cluster_rows=False,cluster_cols=False,fontface_row='bold',fontface_col='italic',filename=path,run_draw=True,layer_fun=lambda *args:calls.append(1),dpi=96)
    nodes={n.text:n.attrib for n in ET.parse(path).getroot().iter() if n.tag.endswith('text')}
    assert nodes['a']['font-weight']=='bold' and nodes['X']['font-style']=='italic'
    assert calls==[1] # filename already performs the requested draw
    assert h._last_layout


def test_callback_with_compression_rejects_instead_of_rebinding_wrong_ids():
    with pytest.raises(ValueError,match='callback.*compression'):ts.pheatmap(matrix(),clustering_callback=lambda z,x:z,row_compression=2)


def test_callback_rejects_a_nonhierarchical_algorithm_instead_of_skipping_it():
    with pytest.raises(ValueError,match='callback.*hierarchical'):
        ts.pheatmap(matrix(),cluster_rows=True,cluster_cols=False,cluster_method='kmeans',clustering_callback=lambda z,x:z)


def test_kmeans_rejects_legacy_row_annotation_instead_of_losing_its_ids():
    annotation=ts.rowAnnotation(df=pd.DataFrame({'Group':list('AABB')},index=list('abcd')))[0]
    with pytest.raises(ValueError,match='kmeans_k.*annotation'):
        ts.pheatmap(matrix(),kmeans_k=2,annotations=[annotation])

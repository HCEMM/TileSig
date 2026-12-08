import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts

Z=np.array([[0.,1.,1.,2.],[2.,3.,2.,3.]])


def test_tree_coordinates_root_height_and_adjustment_preserve_ids():
    tree=ts.Dendrogram(Z,labels=['a','b','c'])
    assert tree.leaf_labels==('c','a','b') and ts.dend_heights(tree)==2
    np.testing.assert_allclose(ts.dend_xy(tree)['x'],[.5,1.5,2.5])
    adjusted=ts.adjust_dend_by_x(tree,[1.,4.,10.])
    np.testing.assert_allclose(ts.dend_xy(adjusted)['x'],[1,4,10])
    segments=ts.dend_segments(adjusted)
    np.testing.assert_allclose(segments['node_x'],[4.,10.,1.,7.,4.])
    np.testing.assert_array_equal(adjusted.linkage,Z)
    assert adjusted.leaf_labels==tree.leaf_labels
    assert ts.dend_heights(None)==0
    np.testing.assert_allclose(ts.dend_heights([tree,tree]),[2,2])


@pytest.mark.parametrize('bad',[
    [[0,0,1,2],[2,3,2,3]],[[0,1,1,3],[2,3,2,3]],[[0,.5,1,2],[2,3,2,3]],
    [[0,3,1,2],[1,2,2,3]],[[0,1,-1,2],[2,3,2,3]],[[0,1,np.nan,2],[2,3,2,3]],
])
def test_invalid_topology_or_heights_fail_before_drawing(bad):
    with pytest.raises(ValueError,match='linkage|height|reference|count|tree'):ts.Dendrogram(bad,labels=['a','b','c'])


def test_singleton_empty_and_inverted_height_contract():
    one=ts.Dendrogram(np.empty((0,4)),labels=['only'])
    assert one.leaf_labels==('only',) and ts.dend_heights(one)==0
    assert ts.dend_segments(one)['segments'].shape==(0,4)
    with pytest.raises(ValueError,match='empty|leaf|labels'):ts.Dendrogram(np.empty((0,4)),labels=[])
    inverted=Z.copy();inverted[:,2]=[3,2]
    tree=ts.Dendrogram(inverted,labels=['a','b','c'])
    assert ts.dend_heights(tree)==2 and ts.dend_segments(tree)['segments'][:,[1,3]].max()==3
    with pytest.raises(ValueError,match='unique'):ts.Dendrogram(Z,labels=['a','a','c'])
    with pytest.raises(ValueError,match='increasing'):ts.adjust_dend_by_x(tree,[2,1,3])


def test_merge_parent_order_children_ids_heights_and_only_parent():
    parent=ts.Dendrogram([[1,0,5,2]],labels=['A','B'])
    a=ts.Dendrogram([[0,1,2,2]],labels=['a1','a2']);b=ts.Dendrogram(np.empty((0,4)),labels=['b'])
    merged=ts.merge_dendrogram(parent,{'A':a,'B':b})
    assert merged.leaf_labels==('b','a1','a2') and ts.dend_heights(merged)==7
    assert ts.dend_heights(parent)==5 and ts.dend_heights(a)==2
    cap=ts.merge_dendrogram(parent,[a,b],only_parent=True)
    assert cap.leaf_labels==('B','A')
    np.testing.assert_allclose(ts.dend_segments(cap)['node_y'][:2],[2,0])
    with pytest.raises(ValueError,match='children'):ts.merge_dendrogram(parent,[a])
    with pytest.raises(ValueError,match='unique'):ts.merge_dendrogram(parent,[a,a])


@pytest.mark.parametrize('mode',['between','within'])
def test_group_trees_preserve_original_ids_and_flat_child_heights(mode):
    data=pd.DataFrame([[0,10,1,14],[0,0,0,0]],columns=['a','b','c','d'])
    fun=ts.cluster_between_groups if mode=='between' else ts.cluster_within_group
    tree=fun(data,['X','Y','X','Y'])
    assert set(tree.leaf_labels)==set(data.columns)
    assert tree.leaf_labels in (('a','c','b','d'),('b','d','a','c'))
    np.testing.assert_allclose(np.sort(tree.linkage[:,2]),[0,0,11.5])
    transposed=fun(data.T,['X','Y','X','Y'],axis=0)
    assert transposed.leaf_labels==tree.leaf_labels
    one=fun(data,['X']*4);assert set(one.leaf_labels)==set(data.columns) and ts.dend_heights(one)==0
    singleton=fun(data.iloc[:,:1],['X']);assert singleton.leaf_labels==('a',)
    with pytest.raises(ValueError,match='missing|group'):fun(data,['X',None,'X','Y'])
    with pytest.raises(ValueError,match='empty'):fun(data.iloc[:,:0],[])


def test_group_clustering_budget_precedes_any_pairwise_distance(monkeypatch):
    from tilesig import clustering
    def forbidden(*args,**kwargs):raise AssertionError('pdist was called')
    monkeypatch.setattr(clustering,'pdist',forbidden)
    with pytest.raises(ValueError,match='budget'):ts.cluster_within_group(np.ones((2,100)),['X']*100,max_bytes=1)
    with pytest.raises(ValueError,match='budget'):ts.cluster_between_groups(np.ones((2,100)),list(range(100)),max_bytes=1)


def test_explicit_matrix_helpers_and_linkage_id_remapping():
    data=pd.DataFrame([[0.,0.],[1.,0.],[5.,0.]],index=['a','b','c'])
    tree=ts.make_row_cluster(data)
    np.testing.assert_allclose(tree.linkage[:,2],[1,5])
    mapped=tree.to_linkage(labels=['c','b','a'])
    assert ts.Dendrogram(mapped,labels=['c','b','a']).leaf_labels==tree.leaf_labels
    ht=ts.Heatmap(data,cluster_rows=mapped,row_order=None,z_score=False,dpi=96)
    # Owner adapters preserve its existing computed tree rather than selecting a new default.
    row=ts.make_row_cluster(ht);np.testing.assert_array_equal(row.linkage,ts.row_dend(ht))
    assert ts.make_column_cluster(data.T).leaf_labels==tree.leaf_labels


@pytest.mark.parametrize('facing',['bottom','top','left','right'])
@pytest.mark.parametrize('reverse',[False,True])
def test_native_dendrogram_scene_four_sides_and_reverse(tmp_path,facing,reverse):
    tree=ts.Dendrogram(Z,labels=['a','b','c'])
    scene=ts.dendrogramGrob(tree,facing=facing,order='reverse' if reverse else 'normal',width=50,height=20,gp={'col':['#123456','#654321'],'lwd':[1,2]})
    assert scene.measure(dpi=96)==pytest.approx((54,24))
    for fmt in ('svg','png','pdf'):scene.save(tmp_path/f'{facing}-{reverse}.{fmt}',dpi=96)
    root=ET.parse(tmp_path/f'{facing}-{reverse}.svg').getroot()
    lines=[e for e in root.iter() if e.tag.endswith('line')]
    assert len(lines)==6 and {'#123456','#654321'}=={e.attrib['stroke'] for e in lines}
    w,h=map(float,root.attrib['viewBox'].split()[2:])
    assert all(0<=float(e.attrib[k])<= (w if k.startswith('x') else h) for e in lines for k in ('x1','x2','y1','y2'))
    assert '<svg' in ts.draw_dend(tree,facing=facing)


def test_native_scene_budget_and_gp_validation(tmp_path):
    tree=ts.Dendrogram(Z)
    with pytest.raises(ValueError,match='budget|canvas'):ts.dendrogramGrob(tree,width=10000,height=10000).save(tmp_path/'huge.png',dpi=300)
    with pytest.raises(TypeError,match='unsupported|unknown'):ts.dendrogramGrob(tree,gp={'bogus':1})


def test_owner_adapters_use_retained_ids_after_numeric_cleaning():
    data=pd.DataFrame([[0.,0.,np.nan],[1.,0.,np.nan],[np.nan,np.nan,np.nan],[5.,0.,np.nan]],index=['a','b','missing','c'],columns=['x','y','missing'])
    ht=ts.Heatmap(data,row_split=1,column_split=1,z_score=False,dpi=96,use_gpu=False)
    tree=ts.make_row_cluster(ht)
    assert set(tree.labels)=={'a','b','c'}
    assert set(ts.make_column_cluster(ht).labels)=={'x','y'}


def test_group_levels_unused_categories_and_single_group_behave_explicitly():
    data=pd.DataFrame([[0,1,8,9],[0,0,0,0]],columns=list('abcd'))
    groups=pd.Categorical(['X','X','Y','Y'],categories=['Y','UNUSED','X'],ordered=True)
    tree=ts.cluster_between_groups(data,groups)
    assert tree.metadata['group_order']==('Y','X') and set(tree.labels)==set('abcd')
    within=ts.cluster_within_group(pd.DataFrame([[5,0,4],[0,0,0]],columns=list('abc')),['G']*3)
    assert within.leaf_labels!=tuple('abc') and ts.dend_heights(within)==0


def test_tree_array_ownership_and_id_remap_failures_are_explicit():
    source=Z.copy();tree=ts.Dendrogram(source,labels=['a','b','c']);source[:]=0
    exposed=tree.linkage;exposed[:]=0
    np.testing.assert_array_equal(tree.linkage,Z)
    with pytest.raises(ValueError,match='labels|IDs'):tree.to_linkage(labels=['a','a','c'])
    cap=ts.merge_dendrogram(ts.Dendrogram([[0,1,3,2]],labels=['A','B']),[tree,ts.Dendrogram(np.empty((0,4)),labels=['d'])],only_parent=True)
    with pytest.raises(ValueError,match='leaf heights'):cap.to_linkage()


def test_r_node_merge_and_group_fixtures_match_explicit_contract():
    from pathlib import Path
    folder=Path(__file__).resolve().parents[1]/'validation/dendrograms'
    fixture=pd.read_csv(folder/'r-nodes.tsv',sep='\t')
    for name,tree in [('basic',ts.Dendrogram(Z,labels=list('abc'))),('adjusted',ts.adjust_dend_by_x(ts.Dendrogram(Z,labels=list('abc')),[1,4,10]))]:
        geom=ts.dend_segments(tree);members=[{label} for label in tree.labels]
        for row in tree.linkage:members.append(members[int(row[0])]|members[int(row[1])])
        for node,ids in enumerate(members):
            part=fixture[(fixture['case']==name)&(fixture['key']=='|'.join(sorted(ids)))]
            np.testing.assert_allclose([geom['node_x'][node],geom['node_y'][node]],[part.iloc[0].x,part.iloc[0].height])
    parent=ts.Dendrogram([[1,0,5,2]],labels=['A','B']);a=ts.Dendrogram([[0,1,2,2]],labels=['a1','a2']);b=ts.Dendrogram(np.empty((0,4)),labels=['b'])
    reference=pd.read_csv(folder/'r-merge.tsv',sep='\t')
    assert ts.dend_heights(ts.merge_dendrogram(parent,[a,b]))==reference[reference['case']=='merged']['height'].max()
    cap=ts.merge_dendrogram(parent,[a,b],only_parent=True)
    np.testing.assert_allclose(ts.dend_segments(cap)['node_y'][:2],[2,0])
    data=pd.DataFrame([[0,10,1,14],[0,0,0,0]],columns=list('abcd'))
    groups=pd.read_csv(folder/'r-groups.tsv',sep='\t')
    for mode,fun in [('between',ts.cluster_between_groups),('within',ts.cluster_within_group)]:
        tree=fun(data,['X','Y','X','Y']);part=groups[groups['mode']==mode]
        assert tree.leaf_labels==tuple(part['id'])
        np.testing.assert_allclose(ts.dend_heights(tree),part.root_height)


@pytest.mark.parametrize('facing',['left','right'])
@pytest.mark.parametrize('reverse',[False,True])
def test_horizontal_normal_order_matches_r_bottom_to_top(tmp_path,facing,reverse):
    path=tmp_path/'horizontal.svg'
    ts.dendrogramGrob(ts.Dendrogram(Z),facing=facing,order='reverse' if reverse else 'normal').save(path,dpi=96)
    root=ET.parse(path).getroot();h=float(root.attrib['viewBox'].split()[3])
    lines=[e for e in root.iter() if e.tag.endswith('line')]
    # Segment3 begins at the first displayed leaf c (original leaf2).
    assert (float(lines[3].attrib['y1'])>h/2)==(not reverse)


def test_existing_fast_linkage_accepts_small_sparse_input_without_changing_algorithm(monkeypatch):
    from scipy.sparse import csr_matrix
    from tilesig.renderer import _fast_linkage
    values=np.array([[0.,0.],[1.,0.],[5.,0.]])
    np.testing.assert_allclose(_fast_linkage(csr_matrix(values)),_fast_linkage(values))


def test_sparse_fast_linkage_memory_guard_precedes_dense_conversion(monkeypatch):
    from scipy.sparse import csr_matrix
    from tilesig import renderer
    monkeypatch.setattr(renderer,'_available_ram_bytes',lambda:100)
    def forbidden(*args,**kwargs):raise AssertionError('dense conversion started')
    monkeypatch.setattr(csr_matrix,'toarray',forbidden)
    with pytest.raises(ValueError,match='memory|budget'):renderer._fast_linkage(csr_matrix((100,100)))


def test_categorical_series_declared_group_order_matches_factor_contract():
    data=pd.DataFrame([[0.,1.,10.,12.]],columns=list('abcd'))
    groups=pd.Series(pd.Categorical(['X','X','Y','Y'],categories=['Y','UNUSED','X']))
    assert ts.cluster_between_groups(data,groups).metadata['group_order']==('Y','X')


def test_saved_native_reference_packet_has_physical_sizes_and_leaf_identity():
    from pathlib import Path
    import json,re
    from PIL import Image
    folder=Path(__file__).resolve().parents[1]/'validation/dendrograms'
    records=json.loads((folder/'cases.json').read_text());reference=pd.read_csv(folder/'r-measurements.tsv',sep='\t')
    assert len(records)==12 and len(reference)==24
    for case in records:
        dpi=case['dpi'];stem=folder/f"python-{case['case']}-{dpi}";w,h=case['width_px'],case['height_px']
        assert case['leaf_ids']==['c','a','b']
        root=ET.parse(stem.with_suffix('.svg')).getroot()
        np.testing.assert_allclose(list(map(float,root.attrib['viewBox'].split())),[0,0,w,h])
        with Image.open(stem.with_suffix('.png')) as image:assert image.size==(w,h) and image.info['dpi'][0]==pytest.approx(dpi,abs=.1)
        box=re.search(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]',stem.with_suffix('.pdf').read_bytes())
        assert box
        np.testing.assert_allclose([float(box[1]),float(box[2])],[w*72/dpi,h*72/dpi],atol=.001)
        part=reference[(reference.facing==case['case'])&(reference.dpi==dpi)]
        np.testing.assert_allclose(part.width_mm,case['width_mm']);np.testing.assert_allclose(part.height_mm,case['height_mm'])
    order=json.loads((folder/'heatmap-order.json').read_text())
    assert order['displayed_columns']==order['tree_leaf_ids']


def test_large_flat_group_tree_remains_usable_by_existing_heatmap_layout_dependency():
    from scipy.cluster.hierarchy import dendrogram
    n=2048
    tree=ts.cluster_between_groups(np.arange(n,dtype=float).reshape(1,n),['G']*n,max_bytes=1)
    # The retained Heatmap tree renderer uses this geometry-only SciPy call.
    layout=dendrogram(tree.to_linkage(),no_plot=True)
    assert layout['leaves']==list(range(n))


def test_owner_tree_source_ids_survive_between_block_ordering_and_compression():
    frame=pd.DataFrame([[1.,3.],[2.,4.],[3.,5.],[9.,11.],[10.,12.],[11.,13.]],index=list('abcdef'))
    owner=ts.Heatmap(frame,row_split=2,row_cluster_order='avg_desc',z_score=False,use_gpu=False)
    tree=ts.make_row_cluster(owner)
    assert tree.labels==tuple(frame.index)
    compressed=ts.Heatmap(frame,row_split=1,row_compression=2,z_score=False,use_gpu=False)
    full=ts.make_row_cluster(compressed)
    assert full.labels==tuple(frame.index) and len(compressed.row_names)==3


def test_merge_rejects_children_keys_that_collide_after_string_conversion():
    parent=ts.Dendrogram([[0,1,1,2]],labels=['1','B'])
    def leaf(name):return ts.Dendrogram(np.empty((0,4)),labels=[name])
    with pytest.raises(ValueError,match='unique|collision|children'):
        ts.merge_dendrogram(parent,{1:leaf('a'),'1':leaf('b'),'B':leaf('c')})


def test_sparse_guard_accounts_for_wide_input_dtype_before_densifying(monkeypatch):
    from scipy.sparse import csr_matrix
    from tilesig import renderer
    matrix=csr_matrix(np.ones((2,100),dtype=np.longdouble))
    monkeypatch.setattr(renderer,'_available_ram_bytes',lambda:7000)
    def forbidden(*args,**kwargs):raise AssertionError('longdouble densification started')
    monkeypatch.setattr(csr_matrix,'toarray',forbidden)
    with pytest.raises(ValueError,match='memory|budget'):renderer._fast_linkage(matrix)


@pytest.mark.parametrize('axis',[0,1])
def test_compressed_owner_adapter_returns_full_source_tree_on_both_axes(axis):
    frame=pd.DataFrame([[1.,3.],[2.,4.],[3.,5.],[9.,11.],[10.,12.],[11.,13.]],index=list('abcdef'))
    frame=frame if axis==0 else frame.T
    kwargs={'row_split':1,'row_compression':2} if axis==0 else {'column_split':1,'col_compression':2}
    owner=ts.Heatmap(frame,z_score=False,use_gpu=False,**kwargs)
    tree=ts.make_row_cluster(owner) if axis==0 else ts.make_column_cluster(owner)
    assert tree.labels==tuple(frame.index if axis==0 else frame.columns)
    assert len(owner.row_names if axis==0 else owner.col_names)==3


def test_large_balanced_flat_tree_renders_in_retained_opencv_heatmap():
    n=2048;matrix=pd.DataFrame(np.arange(n,dtype=float).reshape(1,n))
    tree=ts.cluster_between_groups(matrix,['G']*n,max_bytes=1)
    heatmap=ts.Heatmap(matrix,cluster_columns=tree.to_linkage(labels=matrix.columns),cluster_rows=False,z_score=False,show_column_names=False,show_row_names=False,show_heatmap_legend=False,width_mm=30,dpi=96,use_gpu=False)
    assert '<svg' in heatmap._render_svg()[0]
    assert tuple(heatmap.col_names)==tree.leaf_labels


def test_between_block_display_labels_stay_bound_to_final_numeric_rows():
    frame=pd.DataFrame([[1.,3.],[2.,4.],[3.,5.],[9.,11.],[10.,12.],[11.,13.]],index=list('abcdef'))
    owner=ts.Heatmap(frame,row_split=2,row_cluster_order='avg_desc',z_score=False,use_gpu=False)
    owner._compute_clustering()
    expected=frame.iloc[owner._row_order]
    assert tuple(owner.row_names)==tuple(expected.index)
    np.testing.assert_array_equal(owner._matrix_raw_sorted,expected.to_numpy())

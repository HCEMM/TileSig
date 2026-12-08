import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def matrix():
    return pd.DataFrame([[1.,2.,3.],[4.,5.,6.],[7.,8.,9.]],index=list('abc'),columns=list('xyz'))


def heat(**opts):
    return ts.Heatmap(matrix(),row_cluster=False,col_cluster=False,z_score=False,dpi=96,**opts)


@pytest.mark.parametrize('prepared',[False,True])
def test_subset_restores_input_annotations_and_style_ids(prepared,tmp_path):
    a=ts.anno_simple(pd.Series(['A','B','C'],index=list('abc')),which='row',pch=[1,2,3])
    h=heat(right_annotation=ts.rowAnnotation(group=a))
    if prepared:h.save(tmp_path/'before.svg')
    out=h[['c','a'],['z','x']]
    out.save(tmp_path/'subset.svg')
    assert list(out.row_names)==['c','a'] and list(out.col_names)==['z','x']
    np.testing.assert_array_equal(out._matrix_sorted,[[9,7],[3,1]])
    assert list(out.right_annotations[0].df.iloc[:,0])==['C','A']
    assert list(out.right_annotations[0]._graphical_ids)==[2,0]
    out.right_annotations[0].df.iloc[0,0]='changed'
    assert h.all_annotations[0].df.loc['c'].iloc[0]=='C'


@pytest.mark.parametrize('selector',[[0,0],[],[True,False],[-1],['missing']])
def test_invalid_subsets_fail_before_render(selector):
    with pytest.raises((ValueError,IndexError,KeyError)):heat()[selector,:]


@pytest.mark.parametrize('axis',['rows','columns'])
def test_duplicate_string_ids_fail(axis):
    df=matrix();setattr(df,'index' if axis=='rows' else 'columns',[1,'1',2])
    with pytest.raises(ValueError,match='unique'):ts.Heatmap(df)


def test_subset_explicit_tree_retains_surviving_identity_and_heights(tmp_path):
    z=np.array([[0,1,2,2],[2,3,5,3]],float)
    h=ts.Heatmap(matrix(),cluster_rows=z,col_cluster=False,z_score=False,dpi=96)
    h.save(tmp_path/'original.svg')
    out=h[['c','a'],:];out.save(tmp_path/'pruned.svg')
    tree=ts.make_row_cluster(out)
    assert set(tree.labels)=={'c','a'} and tree.height==5
    assert tree.leaf_labels==('c','a')
    assert list(h.row_names)==['c','a','b']


def test_split_subset_before_after_drawing_has_same_groups(tmp_path):
    h=heat(row_split=['A','B','A'],column_split=['L','R','L'])
    a=h[[2,0],:];h.save(tmp_path/'full.svg');b=h[[2,0],:]
    for i,out in enumerate((a,b)):
        out.save(tmp_path/f'{i}.svg');assert list(out.row_names)==['c','a'];assert len(out.row_breaks)==0
    np.testing.assert_array_equal(a._matrix_sorted,b._matrix_sorted)


def test_named_list_selection_and_rename_are_independent(tmp_path):
    h=heat(name='A')+heat(name='B')
    out=h['B'];assert out.heatmap_name=='B'
    out.df.iloc[0,0]=123
    assert h.heatmaps[1].df.iloc[0,0]==1
    renamed=ts.rename_heatmap_list(h,['First','Second'])
    assert ts.heatmap_names(renamed)==['First','Second']
    assert ts.heatmap_names(h)==['A','B']
    renamed.save(tmp_path/'renamed.svg')
    assert 'Second' in (tmp_path/'renamed.svg').read_text()


@pytest.mark.parametrize('vertical',[False,True])
def test_list_subset_applies_shared_axis_and_component_selection(vertical,tmp_path):
    h=ts.HeatmapList(heat(name='A'),heat(name='B'),direction='vertical' if vertical else 'horizontal')
    out=h[['B'],['z','x']] if vertical else h[['c','a'],['B']]
    assert len(out)==1 and ts.heatmap_names(out)==['B']
    assert list(out.heatmaps[0].df.columns if vertical else out.heatmaps[0].df.index)==(['z','x'] if vertical else ['c','a'])
    out.save(tmp_path/'subset.svg');assert len(h)==2


def test_ambiguous_list_names_and_mixed_nested_directions_fail():
    h=heat()+heat()
    with pytest.raises(ValueError,match='ambiguous'):h['matrix']
    with pytest.raises(ValueError,match='direction'):ts.HeatmapList(heat()|heat(),heat())


def test_rename_ids_rebinds_annotations_labels_and_tree(tmp_path):
    h=ts.Heatmap(matrix(),cluster_rows=np.array([[0,1,2,2],[2,3,5,3]]),col_cluster=False,z_score=False,dpi=96,right_annotation=ts.rowAnnotation(df=pd.DataFrame({'G':['A','B','C']},index=list('abc'))),row_labels=['Alpha','Beta','Gamma'])
    h.save(tmp_path/'old.svg')
    out=ts.rename_heatmap(h,name='New',rows={'a':'ra','b':'rb','c':'rc'},columns=['cx','cy','cz'])
    out.save(tmp_path/'new.svg')
    assert ts.make_row_cluster(out).labels==('ra','rb','rc')
    assert out.right_annotations[0].df.loc['rc','G']=='C'
    assert 'Gamma' in (tmp_path/'new.svg').read_text()
    assert h.heatmap_name=='matrix' and list(h.df.index)==list('abc')


def test_copy_summary_and_prepare_do_not_recalculate_original_subset(tmp_path):
    h=heat(name='One');assert ts.prepare(h) is h
    clone=ts.copy_all(h);clone.df.iloc[0,0]=400
    assert h.df.iloc[0,0]==1
    s=ts.heatmap_summary(h)
    assert s['shape']==(3,3) and s['name']=='One'
    assert ts.heatmap_summary(h+h)['components'][0]['shape']==(3,3)


def test_sparse_named_marks_can_follow_subset_and_rename(tmp_path):
    mark=ts.anno_mark(['a'],['Alpha'],side='right')
    h=heat(right_annotation=ts.rowAnnotation(mark=mark))
    out=ts.rename_heatmap(h[['c','a'],:],rows=['C','A'])
    out.save(tmp_path/'mark.svg')
    assert 'Alpha' in (tmp_path/'mark.svg').read_text()
    assert pd.isna(out.right_annotations[0].df.loc['C'].iloc[0])


def test_categorical_mapping_concatenation_keeps_first_duplicate_color():
    a=ts.ColorMapping(colors={'a':'red','b':'blue'},na_col='green')
    b=ts.ColorMapping(colors={'a':'black','c':'white'})
    out=ts.concat_color_mappings(a,b,name='Combined')
    assert list(out.levels)==['a','b','c']
    np.testing.assert_array_equal(out(['a','c',None],bytes=True),[[255,0,0],[255,255,255],[0,128,0]])
    assert out.name=='Combined'
    with pytest.raises(ValueError):ts.concat_color_mappings(a,ts.colorRamp2([0,1],['white','red']))


def test_set_rename_preserves_counts_membership_and_original():
    m=ts.make_comb_mat({'A':['x','y'],'B':['y','z']})
    out=ts.rename_sets(m,['First','Second'])
    assert ts.set_name(out)==['First','Second'] and ts.set_name(m)==['A','B']
    np.testing.assert_array_equal(ts.comb_size(out),ts.comb_size(m))
    assert ts.extract_comb(out,'11')==['y']


def test_textbox_subset_preserves_segment_styles_and_no_subset_identity(tmp_path):
    text=ts.gt_render(['first','second'],gp={'col':['red','blue'],'fontface':['plain','bold']})
    sub=ts.subset_textbox(text,[1]);sub.save(tmp_path/'text.svg',dpi=96)
    s=(tmp_path/'text.svg').read_text()
    assert 'second' in s and 'first' not in s and '#0000ff' in s
    assert ts.subset_no(text,[0]) is text


def test_shared_axis_list_annotations_are_subset_with_matrix(tmp_path):
    h=heat(name='H')+ts.rowAnnotation(df=pd.DataFrame({'G':['A','B','C']},index=list('abc')))
    out=ts.subset_heatmap_list(h,rows=['c','a'])
    out.save(tmp_path/'annotation-list.svg')
    assert list(out.heatmaps[1][0].df.index)==['c','a']


def test_duplicate_annotation_ids_are_rejected_by_subset():
    h=heat(right_annotation=ts.rowAnnotation(df=pd.DataFrame({'G':['A','B','C']},index=['a','a','c'])))
    with pytest.raises(ValueError,match='unique'):h[[0,2],:]


@pytest.mark.parametrize('prepared',[False,True])
def test_subset_explicit_permutations_boolean_masks_and_repeated_exports(prepared,tmp_path):
    h=ts.Heatmap(matrix(),row_order=[2,0,1],column_order=[1,2,0],z_score=False,dpi=96,right_annotation=ts.rowAnnotation(G=['A','B','C']))
    if prepared:h.save(tmp_path/'first.svg')
    out=h[[True,True,False],::-1]
    for fmt in ('svg','png','pdf','svg'):out.save(tmp_path/f'out.{fmt}')
    assert list(out.row_names)==['c','a'] and list(out.col_names)==['x','z','y']
    np.testing.assert_array_equal(out._matrix_sorted,[[7,9,8],[1,3,2]])
    assert list(out.right_annotations[0].df.iloc[:,0])==['C','A']


def test_subset_from_compressed_owner_uses_original_matrix(tmp_path):
    h=ts.Heatmap(pd.DataFrame(np.arange(48).reshape(12,4),index=[f'g{i}' for i in range(12)]),row_cluster=False,col_cluster=False,z_score=False,row_compression=3,dpi=96)
    h.save(tmp_path/'compressed.svg')
    out=h[['g11','g0'],:];out.save(tmp_path/'subset.svg')
    assert list(out.df.index)==['g11','g0']
    np.testing.assert_array_equal(out.df,[[44,45,46,47],[0,1,2,3]])
    # The explicitly configured compression remains active on the new subset.
    np.testing.assert_array_equal(out._matrix_sorted,[[22,23,24,25]])


def test_rename_filtered_owner_rebinds_filter_ids(tmp_path):
    h=heat(df_filter=['a','c']);out=ts.rename_heatmap(h,rows=['A','B','C'])
    out.save(tmp_path/'renamed-filter.svg')
    assert set(out.row_names)=={'A','C'}


def test_stored_r_subset_colors_and_set_fixture_matches():
    from pathlib import Path
    base=Path(__file__).resolve().parents[1]/'validation/p05'
    fixture=pd.read_csv(base/'r-subset.tsv',sep='\t')
    out=heat()[['c','a'],['z','x']]
    assert list(zip(fixture.row,fixture.column,fixture.value))==[('c','z',9),('c','x',7),('a','z',3),('a','x',1)]
    np.testing.assert_array_equal(out.df.to_numpy().ravel(),fixture.value)
    cm=ts.concat_color_mappings(ts.ColorMapping(colors={'a':'red','b':'blue'}),ts.ColorMapping(colors={'a':'black','c':'white'}))
    colors=pd.read_csv(base/'r-colors.tsv',sep='\t')
    np.testing.assert_array_equal(cm(colors.level,bytes=True),[[255,0,0],[0,0,255],[255,255,255]])
    m=ts.rename_sets(ts.make_comb_mat({'A':['x','y'],'B':['y','z']}),['First','Second'])
    expected=pd.read_csv(base/'r-sets.tsv',sep='\t',dtype={'code':str})
    assert dict(zip(ts.comb_name(m),ts.comb_size(m)))==dict(zip(expected.code,expected['size']))


@pytest.mark.parametrize('vertical',[False,True])
@pytest.mark.parametrize('prepared',[False,True])
@pytest.mark.parametrize('by_name',[False,True])
def test_list_shared_subset_binds_positional_annotation_to_reference_ids(vertical,prepared,by_name,tmp_path):
    if vertical:
        ref=ts.Heatmap(matrix(),column_order=[2,0,1],row_cluster=False,z_score=False,dpi=96)
        h=ref|ts.columnAnnotation(G=['X','Y','Z'])
        chosen=['z','x'] if by_name else [0,1]
    else:
        ref=ts.Heatmap(matrix(),row_order=[2,0,1],col_cluster=False,z_score=False,dpi=96)
        h=ref+ts.rowAnnotation(G=['A','B','C'])
        chosen=['c','a'] if by_name else [0,1]
    if prepared:ts.prepare(h)
    out=h[:,chosen] if vertical else h[chosen,:]
    ts.prepare(out)
    track=out._composed_views[1].all_annotations[0].df.iloc[:,0]
    assert track.to_dict()==({'z':'Z','x':'X'} if vertical else {'c':'C','a':'A'})
    out.save(tmp_path/'aligned-subset.svg')


@pytest.mark.parametrize('vertical',[False,True])
def test_list_positional_subset_uses_same_ids_in_differently_ordered_heatmaps(vertical,tmp_path):
    a=heat(name='A');b=ts.Heatmap(matrix().iloc[::-1,::-1],name='B',row_cluster=False,col_cluster=False,z_score=False,dpi=96)
    h=a|b if vertical else a+b
    out=h[:,[0,2]] if vertical else h[[0,2],:]
    ts.prepare(out)
    for view in out._composed_views:
        assert list(view.col_names if vertical else view.row_names)==(['x','z'] if vertical else ['a','c'])
    np.testing.assert_array_equal(out.heatmaps[1].df.values,[[7,9],[4,6],[1,3]] if vertical else [[3,2,1],[9,8,7]])


@pytest.mark.parametrize('prepared',[False,True])
@pytest.mark.parametrize('case',['filter','na_row','na_column'])
def test_subset_explicit_tree_uses_cleaned_source_ids_before_and_after_prepare(prepared,case,tmp_path):
    m=matrix();options={};z=np.array([[0,1,3.,2.]])
    if case=='filter':options=dict(cluster_rows=z,col_cluster=False,df_filter=['a','c'])
    elif case=='na_row':m.loc['b']=np.nan;options=dict(cluster_rows=z,col_cluster=False)
    else:m['y']=np.nan;options=dict(cluster_columns=z,row_cluster=False)
    h=ts.Heatmap(m,z_score=False,dpi=96,**options)
    if prepared:ts.prepare(h)
    out=h[:,['z','x']] if case=='na_column' else h[['c','a'],:]
    out.save(tmp_path/'clean-subset.svg')
    tree=ts.make_column_cluster(out) if case=='na_column' else ts.make_row_cluster(out)
    assert tree.labels==('z','x') if case=='na_column' else tree.labels==('c','a')
    assert tree.height==3


@pytest.mark.parametrize('kind',['dict','series','frame'])
@pytest.mark.parametrize('operation',['rename','subset'])
def test_rename_dictionary_split_map_keeps_group_identity(kind,operation,tmp_path):
    mapping={'a':'A','b':'B','c':'A'}
    if kind=='series':mapping=pd.Series(mapping)
    elif kind=='frame':mapping=pd.DataFrame({'ID':list('abc'),'Group':['A','B','A']})
    h=ts.Heatmap(matrix(),row_cluster=True,col_cluster=False,row_split=2,row_cluster_map=mapping,z_score=False,dpi=96,use_gpu=False)
    out=ts.rename_heatmap(h,rows=['ra','rb','rc']) if operation=='rename' else h[['c','a'],:]
    out.save(tmp_path/'dict-map.svg')
    assert dict(zip(out.row_names,out._row_cluster_labels))==({'ra':'A','rb':'B','rc':'A'} if operation=='rename' else {'c':'A','a':'A'})

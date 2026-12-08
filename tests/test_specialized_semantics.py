import io
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def events():
    return pd.DataFrame([['M;A','','M'],['','A','']],index=['g1','g2'],columns=['a','b','c'])


def test_vectorized_single_callback_has_full_ordered_geometry_and_indices(tmp_path):
    calls=[]
    def callback(f,x,y,w,h,active,j,i):
        calls.append((x.copy(),y.copy(),w.copy(),h.copy(),{k:v.copy() for k,v in active.items()},j.copy(),i.copy(),tuple(f.plotter.row_names)))
    h=ts.oncoPrint(events(),alter_fun=callback,alter_fun_is_vectorized=True,alter_fun_with_indices=True,row_order=[1,0],column_order=[2,0,1],dpi=96)
    h.save(tmp_path/'vector.svg')
    assert len(calls)==1
    x,y,w,hh,active,j,i,names=calls[0]
    assert names==('g2','g1')
    np.testing.assert_array_equal(j,[0,1,2,0,1,2]);np.testing.assert_array_equal(i,[0,0,0,1,1,1])
    np.testing.assert_array_equal(active['M'],[False,False,False,True,True,False])
    assert np.all(w==pytest.approx(h._last_layout['cell_w'])) and len(x)==6
    assert y[0]<y[3] and x[0]<x[1]<x[2]


def test_vectorized_mapped_callbacks_include_active_cells_and_all_background(tmp_path):
    calls={}
    def cb(name):return lambda f,x,y,w,h:calls.setdefault(name,[]).append((len(x),tuple(x)))
    h=ts.oncoPrint(events(),alter_fun={'background':cb('bg'),'M':cb('M'),'A':cb('A')},alter_fun_is_vectorized=True,dpi=96)
    h.save(tmp_path/'mapped.svg')
    assert {k:v[0][0] for k,v in calls.items()}=={'bg':6,'M':2,'A':2}


def test_explicit_r_oncoprint_order_retains_default_input_order():
    df=pd.DataFrame([['','M',''],['M;A','','A'],['','','']],index=['one','two','empty'],columns=['x','y','z'])
    h=ts.oncoPrint(df,sort='r',dpi=96)
    assert list(h.df.index)==['two','one','empty']
    assert list(h.df.columns)==['x','z','y']
    assert list(ts.oncoPrint(df,dpi=96).df.index)==['one','two','empty']
    assert list(ts.oncoPrint(df,sort='r',column_order=['z','y','x'],dpi=96).df.columns)==['z','y','x']


def test_oncoprint_metadata_and_graphics_follow_subset_then_rename(tmp_path):
    calls=[]
    h=ts.oncoPrint(events(),alter_fun=lambda f,x,y,w,h,a:calls.append(a),dpi=96)
    out=ts.rename_heatmap(h[['g1'],['c','a']],rows=['Gene'],columns=['C','A'])
    out.save(tmp_path/'rename.svg')
    assert calls==[{'M':True,'A':False},{'M':True,'A':True}]
    assert list(out.alterations.index)==['Gene'] and list(out.alterations.columns)==['C','A']
    assert out.alteration_counts=={'M':2,'A':1}
    assert out.alteration_percentages.to_dict()=={'Gene':pytest.approx(200/3)}


@pytest.mark.parametrize('kind',['oncoPrint','UpSet'])
def test_nonlinear_event_displays_reject_mean_compression(kind):
    data=events() if kind=='oncoPrint' else {'A':['x'],'B':['x','y']}
    with pytest.raises(ValueError,match='compression'):getattr(ts,kind)(data,row_compression=2)


def test_upset_per_combination_colors_and_physical_points_follow_reordering(tmp_path):
    m=ts.make_comb_mat({'A':['x','y'],'B':['y','z']})
    colors={'11':'red','10':'blue','01':'green'}
    h=ts.UpSet(m,comb_col=colors,comb_order=[2,0,1],pt_size=2,lwd=1.5,bg_pt_col='#999999',bg_col=['#eeeeee','white'],dpi=96)
    h.save(tmp_path/'upset.svg');root=ET.parse(tmp_path/'upset.svg').getroot()
    circles=[e for e in root.iter() if e.tag.endswith('circle')]
    assert circles[0].attrib['fill']=='#999999' and circles[1].attrib['fill']=='#008000'
    assert float(circles[0].attrib['r'])==pytest.approx(96/25.4)
    assert h.upset_colors=={'11':'#ff0000','10':'#0000ff','01':'#008000'}


@pytest.mark.parametrize('orientation',[True,False])
def test_upset_queries_and_combination_selection_preserve_fractional_sizes(orientation,tmp_path):
    m=ts.make_comb_mat({'A':['x','y'],'B':['y','z']},value_fun=lambda x:len(x)/2)
    h=ts.UpSet(m,set_on_rows=orientation,comb_select=['11','10'],queries=[{'sets':['A','B'],'exact':True,'color':'red'}],dpi=96)
    h.save(tmp_path/'query.svg')
    assert set(h.combination_sizes)=={.5} and len(h.combination_sizes)==2
    assert h.upset_queries[0]['combinations']==('11',)
    assert '#ff0000' in (tmp_path/'query.svg').read_text()
    assert (h.df.shape[1] if orientation else h.df.shape[0])==2


def test_upset_helper_bar_number_format_and_item_colors(tmp_path):
    m=ts.make_comb_mat({'A':['x','y'],'B':['y','z']},value_fun=lambda x:len(x)/2)
    ann=ts.upset_top_annotation(m,show_values=True,numbers_format=lambda v:f'{v:.1f} units',gp={'fill':['red','blue','green']},axis=False)
    ann.save(tmp_path/'bars.svg',dpi=96)
    assert '.5 units' in (tmp_path/'bars.svg').read_text()
    assert ann[0].item_colors.to_dict()=={'11':'#ff0000','10':'#0000ff','01':'#008000'}


@pytest.mark.parametrize('stat,expected',[('count',[[1,2],[2,1]]),('proportion',[[1/3,2/3],[2/3,1/3]]),('density',[[1/3,2/3],[2/3,1/3]])])
def test_explicit_frequency_breaks_use_r_closed_bins_and_statistics(stat,expected):
    h=ts.frequencyHeatmap({'a':[0,1,2],'b':[0,2,2]},breaks=[0,1,2],stat=stat)
    np.testing.assert_allclose(h.df,expected)
    np.testing.assert_array_equal(h.distribution_edges,[0,1,2])


def test_density_bandwidth_quantiles_follow_reordered_source_ids(tmp_path):
    h=ts.densityHeatmap({'a':[0.,1.,2.],'b':[2.,3.,4.]},density_param={'bw':.5,'adjust':2,'n':24},show_quantiles=True,quantile_gp={'col':'#123456','lwd':2},column_order=['b','a'],dpi=96)
    assert h.df.shape==(24,2)
    np.testing.assert_allclose(h.distribution_quantiles['a'],[0,.5,1,1.5,2])
    h.save(tmp_path/'density.svg')
    assert '#123456' in (tmp_path/'density.svg').read_text()
    assert list(h.col_names)==['b','a']


def test_distribution_precision_and_native_title_palette_aliases():
    h=ts.frequencyHeatmap({'A':[100000,100000.1]},bins=100,title='Frequency',ylab='Value',col=['white','blue'])
    assert h.df.index.is_unique and h.column_title=='Frequency' and h.row_title=='Value'
    assert np.isfinite(h.df.to_numpy()).all()


@pytest.mark.parametrize('kind',['densityHeatmap','frequencyHeatmap'])
@pytest.mark.parametrize('options',[{'bins':0},{'range':[2,1]},{'bins':2.5}])
def test_distribution_invalid_geometry_fails_clearly(kind,options):
    with pytest.raises(ValueError):getattr(ts,kind)({'A':[0.,1.]},**options)


def test_frequency_3d_uses_same_histogram_statistics(tmp_path):
    h=ts.frequencyHeatmap({'A':[0,1,2]},breaks=[0,1,2],stat='proportion',use_3d=True,dpi=96)
    h.save(tmp_path/'frequency3d.svg')
    np.testing.assert_allclose(h.df.to_numpy().ravel(),[1/3,2/3])
    assert '<polygon' in (tmp_path/'frequency3d.svg').read_text()


def test_bar3d_vector_geometry_and_angle_are_explicit():
    from tilesig.pdf_renderer import PdfSink
    sink=PdfSink();ts.bar3D(sink,[0,20],30,10,[10,20],depth=4,theta=0,fill=['red','blue'],col='black')
    assert len(sink._ops)==6
    polys=[op for op in sink._ops if op[0]=='polygon']
    assert all(np.isfinite(np.asarray(op[1])).all() for op in polys)


def test_heatmap3d_r_aliases_physical_projection_and_budget(tmp_path):
    h=ts.Heatmap3D([[0.,2.],[3.,4.]],bar_rel_width=.5,bar_rel_height=.6,bar_angle=45,bar_max_length=3,row_cluster=False,col_cluster=False,dpi=96)
    h.save(tmp_path/'3d.svg')
    assert '<polygon' in (tmp_path/'3d.svg').read_text()
    with pytest.raises(ValueError,match='prism'):ts.Heatmap3D(np.ones((3,3)),max_prisms=4)


def test_vectorized_generated_graphics_and_scalar_indices_are_compatible(tmp_path):
    h=ts.oncoPrint(events(),alter_fun={'M':ts.alter_graphic(fill='red'),'A':ts.alter_graphic('point',fill='blue')},alter_fun_is_vectorized=True,dpi=96)
    h.save(tmp_path/'generated.svg')
    assert '#ff0000' in (tmp_path/'generated.svg').read_text()
    calls=[]
    h=ts.oncoPrint(events(),alter_fun=lambda f,x,y,w,h,a,j,i:calls.append((j,i)),alter_fun_with_indices=True,dpi=96)
    h.save(tmp_path/'scalar-indices.svg')
    assert calls==[(0,0),(1,0),(2,0),(0,1),(1,1),(2,1)]


def test_empty_removal_rebinds_input_orders_labels_and_positional_annotations(tmp_path):
    df=pd.DataFrame([['M','','A'],['','',''],['','M','']],index=list('abc'),columns=list('xyz'))
    ann=ts.rowAnnotation(G=['A','B','C'])
    h=ts.oncoPrint(df,remove_empty_rows=True,row_order=[2,1,0],row_labels=['Alpha','Beta','Gamma'],right_annotation=ann,dpi=96)
    h.save(tmp_path/'empty.svg')
    assert list(h.row_names)==['c','a'] and list(h.right_annotations[0].df.iloc[:,0])==['C','A']
    text=(tmp_path/'empty.svg').read_text();assert 'Gamma' in text and 'Alpha' in text and 'Beta' not in text


def test_explicit_none_orders_do_not_disable_requested_r_sort():
    df=pd.DataFrame([['','M',''],['M;A','','A']],index=['one','two'])
    h=ts.oncoPrint(df,sort='r',row_order=None,column_order=None,dpi=96)
    assert list(h.df.index)==['two','one']
    assert list(h.df.columns.map(str))==['0','2','1']


def test_upset_rgb_color_tuple_and_left_annotation_replace_default_side(tmp_path):
    m=ts.make_comb_mat({'A':['x','y'],'B':['y','z']})
    h=ts.UpSet(m,comb_col=(1.,0.,0.),left_annotation=ts.upset_left_annotation(m),dpi=96)
    h.save(tmp_path/'left.svg')
    assert not h.right_annotations and h.row_names_side=='right'
    assert set(h.upset_colors.values())=={'#ff0000'}


@pytest.mark.parametrize('orientation',[True,False])
def test_upset_subset_rename_preserves_query_colors_bars_and_values(orientation,tmp_path):
    m=ts.make_comb_mat({'A':['x','y'],'B':['y','z']})
    h=ts.UpSet(m,set_on_rows=orientation,bg_col=['white','#eeeeee'],queries=[{'sets':['A','B'],'color':'red'}],dpi=96)
    out=h[:,['11','10']] if orientation else h[['11','10'],:]
    out=ts.rename_heatmap(out,rows=['Set A','Set B'] if orientation else ['Both','A only'],columns=['Both','A only'] if orientation else ['Set A','Set B'])
    out.save(tmp_path/'renamed-upset.svg')
    assert len(out.combination_sizes)==2 and set(out.upset_colors.values())=={'#ff0000','#000000'}
    assert '#ff0000' in (tmp_path/'renamed-upset.svg').read_text()


@pytest.mark.parametrize('kind',['densityHeatmap','frequencyHeatmap'])
def test_distribution_budget_and_invalid_bandwidth_fail_before_allocation(kind):
    with pytest.raises(ValueError,match='budget'):getattr(ts,kind)({'A':[0,1]},bins=100,max_distribution_cells=4)
    if kind=='densityHeatmap':
        with pytest.raises(ValueError):ts.densityHeatmap({'A':[0,1]},density_param={'bw':0})


def test_nonuniform_frequency_density_integrates_to_one_with_dropped_values():
    h=ts.frequencyHeatmap({'A':[-5,0,1,2,5]},breaks=[0,1,3],stat='density')
    np.testing.assert_allclose(h.df.to_numpy().ravel(),[1/6,2/3])
    assert np.dot(h.df.to_numpy().ravel(),[2,1])==pytest.approx(1)


def test_density_numeric_rows_and_quantiles_follow_subset_then_rename(tmp_path):
    h=ts.densityHeatmap({'A':[0,1,2],'B':[2,3,4]},bins=16,show_quantiles=True,dpi=96)
    out=ts.rename_heatmap(h[:,['B']],columns=['Renamed'])
    out.save(tmp_path/'renamed-density.svg')
    assert list(out.distribution_quantiles)==['Renamed']


def test_density_mean_marker_follows_column_identity_and_uses_raw_mean(tmp_path):
    data = {'A': [0., 0., 3.], 'B': [2., 2., 5.]}
    options = dict(bins=11, range=(0, 5), show_quantiles=True, dpi=96)
    baseline = ts.densityHeatmap(data, **options)
    plot = ts.densityHeatmap(data, **options, show_mean=True, mean_gp={'col': '#123456', 'lwd': 2})
    pd.testing.assert_frame_equal(plot.df, baseline.df)
    assert plot.distribution_means == {'A': 1., 'B': 3.}
    selected = ts.rename_heatmap(plot[:, ['B']], columns=['Renamed'])
    assert selected.distribution_means == {'Renamed': 3.}
    path = tmp_path / 'mean.svg'
    selected.save(path)
    markers = [line for line in ET.parse(path).findall('.//{*}line') if line.get('stroke') == '#123456']
    assert len(markers) == 1
    body = ts.get_component(selected, 'heatmap_body')
    line = markers[0]
    cell_height = body['height_px'] / 11
    assert float(line.get('y1')) == pytest.approx(body['y_px'] + 4.5 * cell_height)
    assert float(line.get('x2')) - float(line.get('x1')) == pytest.approx(0.6 * body['width_px'])
    assert float(line.get('stroke-width')) == pytest.approx(2 * 96 / 72)
    assert '#123456' not in ts.draw(baseline)


@pytest.mark.parametrize('options',[{'depth':.4,'bar_width':1,'bar_height':1},{'bar_angle':90,'bar_rel_width':1,'bar_rel_height':1}])
def test_projected_faces_fit_body_at_extreme_supported_geometry(options,tmp_path):
    h=ts.Heatmap3D([[1.]],row_cluster=False,col_cluster=False,dpi=96,**options)
    h.save(tmp_path/'bounds.svg');l=h._last_layout
    for node in ET.parse(tmp_path/'bounds.svg').getroot().iter():
        if not node.tag.endswith('polygon'):continue
        points=np.array([[float(v) for v in pair.split(',')] for pair in node.attrib['points'].split()])
        assert points[:,0].min()>=l['heatmap_x']-1e-7 and points[:,0].max()<=l['heatmap_x']+l['heatmap_w']+1e-7
        assert points[:,1].min()>=l['heatmap_y']-1e-7 and points[:,1].max()<=l['heatmap_y']+l['heatmap_h']+1e-7


def test_histogram_budget_precedes_support_allocation(monkeypatch):
    import tilesig.distribution_heatmaps as module
    def unexpected(*args,**kwargs):raise RuntimeError('support allocated before budget')
    monkeypatch.setattr(module.np,'linspace',unexpected)
    with pytest.raises(ValueError,match='budget'):ts.frequencyHeatmap({'A':[0.,1.]},bins=10**10,max_distribution_cells=10)


@pytest.mark.parametrize('split', [{}, {'column_split': 1}])
def test_density_explicit_ks_clustering_uses_raw_distributions_and_budget(split):
    data={'a':[0.,0.,0.],'b':[0.,0.,1.],'c':[3.,3.,3.]}
    h=ts.densityHeatmap(data,bins=16,cluster_columns=True,clustering_distance_columns='ks',clustering_method_columns='complete',dpi=96,**split)
    tree=ts.make_column_cluster(h)
    assert tree.height==pytest.approx(1)
    np.testing.assert_allclose(sorted(tree.linkage[:,2]),[1/3,1])
    np.testing.assert_array_equal(ts.row_order(h), np.arange(16))
    with pytest.raises(ValueError,match='budget'):ts.densityHeatmap(data,bins=16,cluster_columns=True,clustering_distance_columns='ks',max_clustering_bytes=1)


def test_stored_r_orders_histograms_and_quantiles_agree():
    from pathlib import Path
    base=Path(__file__).resolve().parents[1]/'validation/p06'
    order=pd.read_csv(base/'r-onco-order.tsv',sep='\t').set_index('axis')['order']
    assert order.to_dict()=={'row':'1,0,2','column':'0,2,1'}
    h=ts.frequencyHeatmap({'a':[0,1,2],'b':[0,2,2]},breaks=[0,1,2],stat='density')
    np.testing.assert_allclose(h.df,pd.read_csv(base/'r-frequency.tsv',sep='\t',header=None))
    q=pd.read_csv(base/'r-quantiles.tsv',sep='\t').set_index('name')
    h=ts.densityHeatmap({'a':[0,1,2],'b':[2,3,4]},bins=16)
    for name in ('a','b'):np.testing.assert_allclose(h.distribution_quantiles[name],q.loc[name])


def test_saved_specialized_packet_has_consistent_native_physical_geometry():
    import json,re
    from pathlib import Path
    from PIL import Image
    base=Path(__file__).resolve().parents[1]/'validation/p06'
    cases=json.loads((base/'cases.json').read_text());assert len(cases)==18
    for case in cases:
        stem=base/f"python-{case['case']}-{case['dpi']}"
        w=case['size']['width_mm'];h=case['size']['height_mm'];dpi=case['dpi']
        assert case['body_width_mm']==pytest.approx(80) and case['body_height_mm']==pytest.approx(60)
        svg=ET.parse(str(stem)+'.svg').getroot()
        assert float(svg.attrib['width'][:-2])==pytest.approx(w)
        assert Image.open(str(stem)+'.png').size==tuple(round(v/25.4*dpi) for v in (w,h))
        box=re.search(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]',Path(str(stem)+'.pdf').read_bytes())
        assert box and float(box[1])==pytest.approx(w/25.4*72,abs=.02) and float(box[2])==pytest.approx(h/25.4*72,abs=.02)


@pytest.mark.parametrize('wrapped',[False,True])
def test_positional_item_colors_can_be_reused_by_independent_owners(wrapped,tmp_path):
    bar=ts.StackedBarAnnotation([1,2],item_colors=['red','blue'],axis=False)
    annotation=ts.HeatmapAnnotation(Count=bar) if wrapped else bar
    opts=dict(top_annotation=annotation,z_score=False,row_cluster=False,col_cluster=False,dpi=96)
    a=ts.Heatmap(pd.DataFrame([[1,2]],columns=['a','b']),**opts)
    b=ts.Heatmap(pd.DataFrame([[3,4]],columns=['x','y']),**opts)
    a.save(tmp_path/'a.svg');b.save(tmp_path/'b.svg');a.save(tmp_path/'a-again.svg')
    assert list(bar.item_colors.index)==['0','1']
    assert list(a.top_annotations[0].item_colors.index)==['a','b']
    assert list(b.top_annotations[0].item_colors.index)==['x','y']


@pytest.mark.parametrize('vectorized',[False,True])
def test_generated_and_custom_indexed_alterations_compose(vectorized,tmp_path):
    calls=[]
    def custom(f,x,y,w,h,j,i):calls.append((tuple(np.atleast_1d(j)),tuple(np.atleast_1d(i))))
    h=ts.oncoPrint(pd.DataFrame([['M;A']]),alter_fun={'M':ts.alter_graphic(fill='red'),'A':custom},alter_fun_with_indices=True,alter_fun_is_vectorized=vectorized,dpi=96)
    h.save(tmp_path/'mixed.svg')
    assert calls==[((0,),(0,))] and '#ff0000' in (tmp_path/'mixed.svg').read_text()


@pytest.mark.parametrize('data,expected',[([0.,1.,2.],.2493425105905702),([1.,1.],.48394144903828673)])
def test_one_point_density_support_is_retained_with_quantile_rendering(data,expected,tmp_path):
    h=ts.densityHeatmap({'A':data},bins=1,show_quantiles=True,dpi=96,rasterized=True)
    assert h.df.shape==(1,1) and h.df.iat[0,0]==pytest.approx(expected)
    h.save(tmp_path/'one-point.svg')
    assert '<image' in (tmp_path/'one-point.svg').read_text()


def test_upset_source_provenance_is_a_copy_separate_from_renamed_display():
    m=ts.make_comb_mat({'A':['x','y'],'B':['y','z']})
    h=ts.UpSet(m);m.membership.columns=['Changed','Other']
    out=ts.rename_heatmap(h[:,['11','10']],columns=['Both','A only'])
    source=ts.upset_source_matrix(out)
    assert ts.comb_name(source)==['11','10','01'] and ts.set_name(source)==['A','B']
    assert list(out.df.columns)==['Both','A only'] and list(out.combination_sizes)==[1,1]
    source.membership.columns=['Local','Copy']
    assert ts.set_name(ts.upset_source_matrix(out))==['A','B']

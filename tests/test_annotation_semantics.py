"""P03: preserve the native engine while extending explicit annotation contracts."""
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def plot(track,path,*,row=False,dpi=96,order=None,split=None):
    n=len(track.df) if track.df is not None else 4
    options={'right_annotation' if row else 'top_annotation':track,'row_order' if row else 'column_order':order}
    if split is not None:options.update({'row_split' if row else 'column_split':split,'cluster_rows' if row else 'cluster_columns':False})
    ht=ts.Heatmap(pd.DataFrame(np.arange(n*2).reshape(n,2) if row else np.arange(n*2).reshape(2,n)),dpi=dpi,width_mm=70,z_score=False,show_heatmap_legend=False,**options)
    ht.save(path);return ht,ET.parse(path).getroot()


def test_point_physical_size_and_text_gp_follow_export_dpi(tmp_path):
    radii=[];fonts=[]
    for dpi in (96,300):
        _,root=plot(ts.anno_points([0.,1.],size=2,axis=False,border=False),tmp_path/f'p-{dpi}.svg',dpi=dpi)
        radii.append(float(next(e for e in root.iter() if e.tag.endswith('circle')).attrib['r']))
        _,root=plot(ts.anno_text(['ONE','TWO'],gp={'fontsize':12}),tmp_path/f't-{dpi}.svg',dpi=dpi)
        fonts.append(float(next(e for e in root.iter() if e.tag.endswith('text') and e.text=='ONE').attrib['font-size']))
    assert radii[1]/radii[0]==pytest.approx(300/96)
    assert fonts[1]/fonts[0]==pytest.approx(300/96)


def test_simple_symbols_borders_and_missing_follow_original_ids(tmp_path):
    ann=ts.anno_simple(['A',None,'B'],col={'A':'white','B':'white'},gp={'col':'blue','lwd':2},pch=[15,None,16],pt_size=2,pt_gp={'col':['red','green','black']})
    ht,root=plot(ann,tmp_path/'simple.svg',order=[2,1,0])
    symbols=[e for e in root.iter() if e.attrib.get('fill') in ('#ff0000','#000000')
             and e.tag.endswith(('circle','rect'))
             and float(e.get('cy') or e.get('y')) < ht._last_layout['heatmap_y']]
    assert len(symbols)==2
    assert symbols[0].attrib['fill']=='#000000' and symbols[1].attrib['fill']=='#ff0000'
    assert any(e.attrib.get('stroke')=='#0000ff' for e in root.iter())
    with pytest.raises(TypeError,match='unsupported|unknown'):ts.anno_simple(['A'],gp={'bogus':1})


def test_blocks_callback_gets_group_slice_and_source_identities(tmp_path):
    seen=[]
    def panel(ctx):seen.append(ctx);ctx.rect(fill='#123456');ctx.text(str(ctx.group))
    ann=ts.anno_block(['A','A','B','A'],panel_fun=panel,labels=False)
    plot(ann,tmp_path/'block.svg',order=[3,2,1,0],split=['s1','s1','s2','s2'])
    assert len(seen)==3
    assert all(ctx.names and len(ctx.names)==len(ctx.indices)==len(ctx.values) for ctx in seen)
    assert [ctx.group for ctx in seen]==['A','B','A']
    assert seen[0].names==('3',)


def test_block_slice_mode_and_label_graphics(tmp_path):
    ann=ts.anno_block(n=4,labels=['FIRST','SECOND'],gp={'fill':['red','blue']},labels_gp={'col':'#123456','fontface':'italic'},labels_rot=30)
    _,root=plot(ann,tmp_path/'slices.svg',split=['X','X','Y','Y'])
    labels=[e for e in root.iter() if e.tag.endswith('text') and e.text in ('FIRST','SECOND')]
    assert len(labels)==2 and all(e.attrib['fill']=='#123456' and e.attrib.get('font-style')=='italic' for e in labels)
    assert all(e.attrib.get('transform','').startswith('rotate(-30') for e in labels)
    assert {'#ff0000','#0000ff'}<={e.attrib.get('fill') for e in root.iter()}


@pytest.mark.parametrize('row',[False,True])
def test_zoom_explicit_physical_panels_gaps_and_link_styles(tmp_path,row):
    seen=[]
    ann=ts.anno_link({'A':[0,3],'B':[1,2]},n=4,which='row' if row else 'column',size=[10,15],gap=3,link_width=5,link_gp={'col':'#123456','lwd':2},panel_fun=lambda ctx:(seen.append(ctx),ctx.rect(fill='#dddddd')))
    ht,root=plot(ann,tmp_path/f'zoom-{row}.svg',row=row,order=[3,2,1,0])
    sizes=[ctx.height if row else ctx.width for ctx in seen]
    np.testing.assert_allclose(sizes,np.array([10,15])*96/25.4)
    starts=[ctx.y if row else ctx.x for ctx in seen]
    assert starts[1]-starts[0]-sizes[0]==pytest.approx(3*96/25.4)
    assert seen[0].group=='A' and seen[0].names==('3','0')
    assert any(e.attrib.get('stroke')=='#123456' for e in root.iter())
    ht.save(tmp_path/f'zoom-{row}.pdf');ht.save(tmp_path/f'zoom-{row}.png')


def test_zoom_impossible_bounds_fail_before_callback(tmp_path):
    seen=[]
    ann=ts.anno_zoom({'A':[0],'B':[1]},n=2,size=10000,gap=1,panel_fun=lambda c:seen.append(c))
    with pytest.raises(ValueError,match='fit|available|size'):plot(ann,tmp_path/'oversized.svg')
    assert seen==[]


def test_annotation_lookup_subset_rename_and_concat_preserve_source_styles(tmp_path):
    ann=ts.rowAnnotation(Points=ts.anno_points([1.,2.,3.],which='row',gp={'col':['red','green','blue']},axis=False),Class=['A','B','C'])
    assert ts.get_annotation_names(ann)==['Points','Class'] and ts.nobs(ann)==3
    sub=ts.subset_annotation(ann,items=[2,0],tracks=['Points'])
    assert ts.get_annotation_names(sub)==['Points']
    renamed=ts.rename_annotations(sub,{'Points':'Score'})
    assert ts.get_annotation_names(ann)==['Points','Class'] and ts.get_annotation_names(renamed)==['Score']
    renamed.save(tmp_path/'subset.svg',dpi=96)
    fills=[e.attrib.get('fill') for e in ET.parse(tmp_path/'subset.svg').getroot().iter() if e.tag.endswith('circle')]
    assert fills==['#0000ff','#ff0000']
    joined=ts.concat_annotations(renamed,ts.rowAnnotation(Other=['C','A']))
    assert ts.get_annotation_names(joined)==['Score','Other'] and ts.nobs(joined)==2
    with pytest.raises(ValueError,match='duplicate'):ts.concat_annotations(renamed,renamed)
    with pytest.raises(ValueError,match='length|observations'):ts.concat_annotations(renamed,ts.rowAnnotation(Other=['A']))


def test_annotation_attachment_is_copying_and_keeps_axis_identity(tmp_path):
    matrix=pd.DataFrame(np.arange(6).reshape(3,2),index=['a','b','c'])
    ht=ts.Heatmap(matrix,row_order=[2,0,1],dpi=96,z_score=False)
    ann=ts.rowAnnotation(Group=pd.Series(['A','B','C'],index=matrix.index))
    attached=ts.attach_annotation(ht,ann,side='right')
    path=tmp_path/'attached.svg';attached.save(path);first=path.read_text();attached.save(path)
    assert path.read_text()==first and not ht.all_annotations
    assert list(attached.all_annotations[0].df.iloc[:,0])==['C','A','B']
    assert list(ann[0].df.iloc[:,0])==['A','B','C']
    with pytest.raises(ValueError,match='orientation|side'):ts.attach_annotation(ht,ann,side='top')


def test_annotation_accessors_sizes_and_legend_draw(tmp_path):
    ha=ts.HeatmapAnnotation(Group=['A','B'],annotation_legend_param={'Group':{'title':'Classes'}})
    assert len(ts.get_color_mapping_list(ha))==1
    assert ts.get_legend_param_list(ha)=={'Group':{'title':'Classes'}}
    base=ts.annotation_size(ha,dpi=96)
    resized=ts.resize_annotation(ha,size=12)
    assert ts.annotation_size(resized,dpi=96)['height_mm']==pytest.approx(12)
    assert ts.annotation_size(ha,dpi=96)==base
    assert '<svg' in ts.draw_annotation(resized)
    scene=ts.draw_annotation_legend(ha,output_path=tmp_path/'annotation-legends.pdf',dpi=96)
    assert scene is not None and (tmp_path/'annotation-legends.pdf').is_file()


def test_explicit_histogram_breaks_can_match_r_closed_right_intervals():
    ann=ts.anno_histogram([[0.,1.,2.,3.,np.nan],[1.,1.,2.]],breaks=[0,1,2,3],right=True,include_lowest=True,axis=False)
    data=ann.histogram_data()
    np.testing.assert_array_equal(data['counts'],[[2,1,1],[2,1,0]])
    np.testing.assert_array_equal(data['breaks'],[0,1,2,3])
    with pytest.raises(ValueError,match='break'):ts.anno_histogram([[1,2]],breaks=[0,2,1])


def test_grouped_textbox_overcrowding_has_explicit_strict_policy(tmp_path):
    ann=ts.anno_textbox(['A','B','A','B'],{'A':'\n'.join(['A']*4),'B':'\n'.join(['B']*4)},overflow='error',height=130,max_width=10)
    ht=ts.Heatmap(np.arange(8).reshape(4,2),right_annotation=ann,dpi=96,width_mm=15,aspect_ratio=.2,z_score=False,show_rownames=False,show_colnames=False)
    with pytest.raises(ValueError,match='available|taller|overcrowd'):ht.save(tmp_path/'crowded.svg')


def test_copying_operations_isolate_nested_distribution_values():
    ann=ts.anno_boxplot([[1.,2.],[3.,4.]])
    subset=ts.subset_annotation(ann,items=[1])
    subset.df.iloc[0,0][0]=99
    assert ann.df.iloc[1,0][0]==3
    named=ts.HeatmapAnnotation(Box=ann)
    found=ts.get_annotation(named,'Box');found.df.iloc[0,0][0]=99
    assert named[0].df.iloc[0,0][0]==1


@pytest.mark.parametrize('dpi',[96,300])
def test_resize_text_and_multicolumn_tracks_has_physical_total_size(dpi):
    ann=ts.anno_simple(pd.DataFrame({'A':['x','y'],'B':['y','x']}),col={'x':'red','y':'blue'})
    resized=ts.resize_annotation(ann,size=12)
    assert ts.annotation_size(resized,dpi=dpi)['height_mm']==pytest.approx(12)
    text=ts.resize_annotation(ts.anno_text(['LONG LABEL','SECOND']),size=15)
    assert ts.annotation_size(text,dpi=dpi)['height_mm']==pytest.approx(15)


def test_native_text_extent_queries_cover_rotation_and_recycled_fonts():
    gp={'fontsize':[10,20],'fontface':['plain','italic']}
    w=ts.max_text_width(['alpha','LONG TEXT'],gp=gp,dpi=300)
    h=ts.max_text_height(['alpha','LONG TEXT'],gp=gp,dpi=300)
    assert w>h>0
    assert ts.max_text_width(['alpha','LONG TEXT'],gp=gp,rot=90,dpi=300)==pytest.approx(h)
    assert ts.max_text_width([],gp=gp)==0


def test_right_closed_histogram_drives_native_rectangles_with_unequal_bins(tmp_path):
    ann=ts.anno_histogram([[0.,1.,1.5,3.]],breaks=[0,1,3],right=True,height=100,axis=False,border=False,gp={'fill':'#123456'})
    _,root=plot(ann,tmp_path/'unequal.svg')
    bars=[e for e in root.iter() if e.tag.endswith('rect') and e.attrib.get('fill')=='#123456']
    assert len(bars)==2
    depths=[float(e.attrib['height']) for e in bars]
    assert depths[1]/depths[0]==pytest.approx(2)


def test_zoom_link_graphics_apply_without_new_geometry_options(tmp_path):
    ann=ts.anno_zoom({'A':[0,1]},n=2,link_gp={'col':'#123456','lwd':3})
    _,root=plot(ann,tmp_path/'legacy-zoom.svg')
    assert any(e.tag.endswith('line') and e.attrib.get('stroke')=='#123456' for e in root.iter())


@pytest.mark.parametrize('case',['ordinary','outlier','ties','singleton','constant','missing','empty'])
def test_box_statistics_match_stored_r_including_empty(case):
    from pathlib import Path
    from tilesig.annotations_extra import _boxplot_statistics
    cases={'ordinary':[0,1,2,3,4],'outlier':[0,1,1,2,100],'ties':[1,1,1,2,2,2],'singleton':[5],'constant':[2]*4,'missing':[np.nan,0,1,2,np.nan],'empty':[]}
    fixture=pd.read_csv(Path(__file__).resolve().parents[1]/'validation/p03/r-box.tsv',sep='\t')
    part=fixture[fixture['case']==case];stats,outliers=_boxplot_statistics(cases[case])
    np.testing.assert_allclose(stats,part.value.to_numpy(),equal_nan=True)
    if case=='outlier':np.testing.assert_array_equal(outliers,[100])


def test_histogram_and_density_match_stored_r_explicit_parameters():
    from pathlib import Path
    folder=Path(__file__).resolve().parents[1]/'validation/p03'
    hist=pd.read_csv(folder/'r-histogram.tsv',sep='\t')
    ann=ts.anno_histogram([[0,1,2,3,np.nan],[1,1,2]],breaks=[0,1,2,3],right=True)
    np.testing.assert_array_equal(ann.histogram_data()['counts'],hist['count'].to_numpy().reshape(2,3))
    density=pd.read_csv(folder/'r-density.tsv',sep='\t')
    x,d,maximum=ts.anno_density([[0.,1.,2.,4.]],bandwidth=.4)._estimate([[0.,1.,2.,4.]],{0:0})
    np.testing.assert_allclose(x,density.x,atol=1e-12)
    np.testing.assert_allclose(d[0],density.exact_gaussian,atol=1e-12)
    # R density uses an FFT/interpolation approximation; its tested tolerance is explicit.
    np.testing.assert_allclose(d[0],density.r_density,atol=.003)


@pytest.mark.parametrize('values',[[[],[np.nan]],[[2.],[2.,2.]],[[0.,1.,np.nan],[1.,2.]]])
def test_empty_constant_missing_distribution_tracks_export_natively(tmp_path,values):
    tracks=[ts.anno_histogram(values,axis=False),ts.anno_density(values,axis=False),ts.anno_boxplot(values,axis=False)]
    for j,ann in enumerate(tracks):
        ht,_=plot(ann,tmp_path/f'edge-{j}.svg')
        for fmt in ('png','pdf'):ht.save(tmp_path/f'edge-{j}.{fmt}')


def test_slice_proportions_match_r_without_changing_item_summary_defaults():
    from pathlib import Path
    fixture=pd.read_csv(Path(__file__).resolve().parents[1]/'validation/p03/r-summary.tsv',sep='\t')
    ht=ts.Heatmap(pd.DataFrame({'class':['A','A','B','B','B','A']}),row_split=['X']*3+['Y']*3,cluster_rows=False,cluster_columns=False)
    summary=ts.anno_summary(mode='slice')
    np.testing.assert_allclose(summary.summary_data(ht)[['A','B']],fixture[['A','B']])
    assert isinstance(ts.anno_summary([1.,2.]),ts.SummaryAnnotation)


def test_wrapped_simple_factory_uses_collection_track_name_and_mapping(tmp_path):
    ha=ts.HeatmapAnnotation(Symbols=ts.anno_simple(['A','B'],col={'A':'red','B':'blue'}),Signal=ts.anno_simple([0.,1.],col=ts.colorRamp2([0,1],['white','red'])))
    path=tmp_path/'wrapped.svg';ha.save(path,dpi=96)
    labels={e.text for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')}
    assert {'Symbols','Signal'}<=labels and '0' not in set(ts.get_legend_param_list(ha))
    assert list(ha[1].color_mappings)==['Signal']


def test_annotation_legend_draw_accepts_owning_heatmap(tmp_path):
    ht=ts.Heatmap([[1.,2.]],top_annotation=ts.HeatmapAnnotation(Group=['A','B']),dpi=96)
    scene=ts.draw_annotation_legend(ht,output_path=tmp_path/'owned.pdf',dpi=96)
    assert scene is not None and (tmp_path/'owned.pdf').is_file()


@pytest.mark.parametrize('side',['left','bottom'])
def test_sized_zoom_mirrored_sides_keep_panels_in_canvas(tmp_path,side):
    seen=[];row=side=='left'
    ann=ts.anno_zoom({'A':[0,3],'B':[1,2]},n=4,side=side,size=[10,15],gap=2,link_width=3,panel_fun=lambda c:(seen.append(c),c.rect(fill='#123456')))
    ht,root=plot(ann,tmp_path/f'mirror-{side}.svg',row=row)
    l=ht._last_layout
    assert len(seen)==2
    assert all(c.x>=0 and c.y>=0 and c.x+c.width<=l['full_w'] and c.y+c.height<=l['full_h'] for c in seen)


def test_retained_native_packet_dimensions_and_orders_match_reference_contract():
    import json,re
    from pathlib import Path
    from PIL import Image
    folder=Path(__file__).resolve().parents[1]/'validation/p03'
    cases=json.loads((folder/'cases.json').read_text());reference=pd.read_csv(folder/'r-measurements.tsv',sep='\t')
    assert len(cases)==15 and len(reference)==18
    for case in cases:
        stem=folder/f"{case['case']}-{case['dpi']}";w,h=case['width_px'],case['height_px'];dpi=case['dpi']
        svg=ET.parse(stem.with_suffix('.svg')).getroot()
        np.testing.assert_allclose(list(map(float,svg.attrib['viewBox'].split())),[0,0,w,h])
        with Image.open(stem.with_suffix('.png')) as image:assert image.size==(w,h) and image.info['dpi'][0]==pytest.approx(dpi,abs=.1)
        box=re.search(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]',stem.with_suffix('.pdf').read_bytes())
        assert box
        np.testing.assert_allclose([float(box[1]),float(box[2])],[w*72/dpi,h*72/dpi],atol=.001)
        if case['case']=='zoom':assert case['row_ids']==list('dcba')
        if case['case'] in ('symbols','zoom'):
            ref=reference[(reference['case']==case['case'])&(reference['dpi']==dpi)]
            np.testing.assert_allclose(ref.body_width_mm,case['body_width_mm'])
            np.testing.assert_allclose(ref.body_height_mm,case['body_height_mm'])


def test_explicit_histogram_axis_uses_rendered_break_domain(tmp_path):
    ann=ts.anno_histogram([[5.,15.],[6.,14.]],breaks=[0,10,20],axis_param={'at':[0,10,20],'labels':['LOW','MID','HIGH']})
    _,root=plot(ann,tmp_path/'hist-axis.svg')
    assert {'LOW','MID','HIGH'}<={e.text for e in root.iter() if e.tag.endswith('text')}


def test_attachment_after_render_keeps_existing_distribution_snapshots_independent(tmp_path):
    distributions = np.array([[1.,2.],[3.,4.]])
    ann=ts.anno_boxplot(distributions,which='row',axis=False)
    ht=ts.Heatmap([[1.,2.],[3.,4.]],right_annotation=ann,dpi=96,z_score=False)
    ht.save(tmp_path/'before.svg')
    displayed = distributions[ts.row_order(ht)]
    attached=ts.attach_annotation(ht,ts.rowAnnotation(Group=['A','B']))
    attached.all_annotations[0].df.iloc[0,0][0]=99
    np.testing.assert_array_equal(np.stack(ht.all_annotations[0].df.iloc[:,0]), displayed)
    np.testing.assert_array_equal(np.stack(ht._annotation_sources[0].iloc[:,0]), distributions)
    ht.save(tmp_path/'after.svg')
    np.testing.assert_array_equal(np.stack(ht.all_annotations[0].df.iloc[:,0]), displayed)


@pytest.mark.parametrize('prepared',[False,True])
def test_positional_attachment_matches_constructor_with_explicit_permutation(tmp_path,prepared):
    matrix=pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b'])
    owner=ts.Heatmap(matrix,row_order=[1,0],dpi=96,z_score=False)
    if prepared:owner.save(tmp_path/'owner.svg')
    attached=ts.attach_annotation(owner,ts.rowAnnotation(Group=['A','B']))
    expected=ts.Heatmap(matrix,row_order=[1,0],right_annotation=ts.rowAnnotation(Group=['A','B']),dpi=96,z_score=False)
    attached._compute_layout();expected._compute_layout()
    pd.testing.assert_frame_equal(attached.all_annotations[0].df,expected.all_annotations[0].df)


def test_subset_already_rendered_track_keeps_styles_by_source_id(tmp_path):
    ann=ts.anno_points(pd.Series([0.,1.],index=['a','b']),gp={'col':['red','blue']},axis=False)
    ht=ts.Heatmap(pd.DataFrame([[1.,2.]],columns=['a','b']),column_order=[1,0],top_annotation=ann,dpi=96,z_score=False)
    ht.save(tmp_path/'prepared.svg')
    sub=ts.subset_annotation(ht.all_annotations[0],items=[0])
    ts.draw_annotation(sub,output_path=tmp_path/'sub.svg',dpi=96)
    circles=[e for e in ET.parse(tmp_path/'sub.svg').getroot().iter() if e.tag.endswith('circle')]
    assert len(circles)==1 and circles[0].attrib['fill']=='#0000ff'


@pytest.mark.parametrize('wrapped',[False,True])
def test_simple_numeric_missing_color_is_copied_and_drawn(tmp_path,wrapped):
    mapping=ts.colorRamp2([0,1],['white','red']);original=mapping.na_color.copy()
    ann=ts.anno_simple([0.,np.nan,1.],col=mapping,na_col='#123456')
    if wrapped:
        ha=ts.HeatmapAnnotation(Signal=ann)
        ht=ts.Heatmap([[1.,2.,3.]],top_annotation=ha,dpi=96,z_score=False,show_heatmap_legend=False)
        ht.save(tmp_path/'numeric.png')
    else:
        ht,_=plot(ann,tmp_path/'numeric.svg');ht.save(tmp_path/'numeric.png')
    from PIL import Image
    image=np.asarray(Image.open(tmp_path/'numeric.png').convert('RGB'))
    assert np.any(np.all(image==[18,52,86],axis=2))
    np.testing.assert_array_equal(mapping.na_color,original)
    np.testing.assert_array_equal(ann.color_mappings[0].na_color,[18,52,86])


def test_wrapped_simple_categorical_missing_keeps_factory_override(tmp_path):
    ha=ts.HeatmapAnnotation(Group=ts.anno_simple(['A',None],col={'A':'red'},na_col='#123456'))
    ha.save(tmp_path/'categorical-na.png',dpi=96)
    from PIL import Image
    image=np.asarray(Image.open(tmp_path/'categorical-na.png').convert('RGB'))
    assert np.any(np.all(image==[18,52,86],axis=2))

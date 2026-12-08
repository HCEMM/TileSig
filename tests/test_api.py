import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
from PIL import Image
import tilesig as ts


def test_r_named_heatmap_arguments_and_annotation_collection(tmp_path):
    df=pd.DataFrame([[1.,2.],[3.,4.]],index=['g1','g2'],columns=['s1','s2'])
    assert hasattr(ts,'Heatmap')
    ann=ts.HeatmapAnnotation(df=pd.DataFrame({'group':['A','B']},index=df.columns),col={'group':{'A':'red','B':'blue'}})
    ht=ts.Heatmap(df,name='Expression',top_annotation=ann,cluster_rows=False,cluster_columns=False,z_score=False,dpi=96)
    ht.save(tmp_path/'heat.svg')
    assert 'Expression' in (tmp_path/'heat.svg').read_text()
    np.testing.assert_array_equal(ts.row_order(ht),[0,1])
    assert ht.z_score is False


@pytest.mark.parametrize('backend', ['cpu', 'cpu_tiled'])
def test_explicit_order_queries_return_original_positions_after_filtering(backend):
    data = pd.DataFrame([[1., np.nan, 7.], [np.nan]*3, [8., np.nan, 3.], [6., 4., 2.]],
                        index=['a', 'b', 'c', 'd'], columns=['x', 'y', 'z'])
    plot = ts.Heatmap(data, row_order=['c', 'd', 'b', 'a'], column_order=['z', 'y', 'x'],
                      df_filter=['a', 'b', 'c'], z_score=False, render_backend=backend)
    np.testing.assert_array_equal(ts.row_order(plot), [2, 0])
    np.testing.assert_array_equal(ts.column_order(plot), [2, 0])
    np.testing.assert_array_equal(data.index[ts.row_order(plot)], plot.row_names)
    np.testing.assert_array_equal(data.columns[ts.column_order(plot)], plot.col_names)


def test_source_order_queries_return_original_positions_after_cleaning_and_reversing():
    data = pd.DataFrame([[1., np.nan, 7.], [np.nan]*3, [8., np.nan, 3.]],
                        index=['a', 'b', 'c'], columns=['x', 'y', 'z'])
    plot = ts.SourceHeatmap(ts.as_matrix_source(data), row_order=[2, 1, 0],
                           column_order=[2, 1, 0], reverse_columns=True, z_score=False)
    np.testing.assert_array_equal(ts.row_order(plot), [2, 0])
    np.testing.assert_array_equal(ts.column_order(plot), [0, 2])
    np.testing.assert_array_equal(data.index[ts.row_order(plot)], plot.row_names)
    np.testing.assert_array_equal(data.columns[ts.column_order(plot)], plot.col_names)


def test_categorical_matrix_and_explicit_orders(tmp_path):
    assert hasattr(ts,'Heatmap')
    ht=ts.Heatmap(pd.DataFrame([['A','B'],['B','A']],index=['x','y'],columns=['a','b']), col={'A':'#ff0000','B':'#0000ff'},row_order=[1,0],column_order=[1,0],dpi=96)
    ht.save(tmp_path/'cats.svg')
    assert list(ht.row_names)==['y','x']
    assert list(ht.col_names)==['b','a']
    assert '#ff0000' in (tmp_path/'cats.svg').read_text()
    assert '#0000ff' in (tmp_path/'cats.svg').read_text()


def test_horizontal_list_aligns_rows_and_preserves_children(tmp_path):
    assert hasattr(ts,'Heatmap')
    a=ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]],index=['b','a']),cluster_rows=False,cluster_columns=False,z_score=False,dpi=96,output_width=220,name='A')
    b=ts.Heatmap(pd.DataFrame([[5.,6.],[7.,8.]],index=['a','b']),cluster_rows=False,cluster_columns=False,z_score=False,dpi=96,output_width=220,name='B')
    combined=a+b
    combined.save(tmp_path/'list.png')
    assert Image.open(tmp_path/'list.png').width>440
    assert list(b.df.index)==['a','b']
    assert combined.aligned_names==['b','a']
    combined.save(tmp_path/'list.svg')
    ET.parse(tmp_path/'list.svg')


def test_list_rejects_unmatched_row_identifiers(tmp_path):
    assert hasattr(ts,'Heatmap')
    a=ts.Heatmap(pd.DataFrame([[1]],index=['a']),cluster_rows=False,cluster_columns=False,dpi=96)
    b=ts.Heatmap(pd.DataFrame([[1]],index=['b']),cluster_rows=False,cluster_columns=False,dpi=96)
    with pytest.raises(ValueError,match='identif'):(a+b).save(tmp_path/'bad.svg')


def test_custom_cell_and_layer_callbacks_receive_real_geometry(tmp_path):
    assert hasattr(ts,'Heatmap')
    calls=[]
    def cell(j,i,x,y,w,h,f):
        calls.append((j,i,w,h));f.write(f'<circle cx="{x}" cy="{y}" r="2" fill="black"/>')
    ht=ts.Heatmap(pd.DataFrame([[1.,2.]]),cluster_rows=False,cluster_columns=False,z_score=False,cell_fun=cell,dpi=96)
    ht.save(tmp_path/'cells.svg')
    assert len(calls)==2 and calls[0][2]>0
    assert '<circle' in (tmp_path/'cells.svg').read_text()


def test_independent_legend_rendering(tmp_path):
    assert hasattr(ts,'Legend')
    lg=ts.Legend(labels=['A','B'],colors=['red','blue'],title='Type')
    ts.packLegend(lg,ts.Legend(col_fun=ts.colorRamp2([0,1],['white','red']),title='Value')).save(tmp_path/'legend.png',dpi=96)
    im=Image.open(tmp_path/'legend.png')
    assert np.asarray(im.convert('RGB')).std()>0


def test_unknown_r_keyword_is_not_silently_ignored():
    assert hasattr(ts,'Heatmap')
    with pytest.raises(TypeError,match='not_a_real_option'):
        ts.Heatmap([[1.,2.]],not_a_real_option=1)


def test_numeric_simple_annotation_is_a_continuous_color_track(tmp_path):
    ann=ts.HeatmapAnnotation(df=pd.DataFrame({'Age':[20.,40.,60.]},index=['a','b','c']),col={'Age':ts.colorRamp2([20,60],['white','red'])})
    ht=ts.Heatmap(pd.DataFrame([[1.,2.,3.]],columns=['a','b','c']),top_annotation=ann,cluster_rows=False,cluster_columns=False,z_score=False,dpi=96)
    ht.save(tmp_path/'numeric.svg')
    assert hasattr(ht.top_annotations[0],'color_mappings')
    assert 'Age' in (tmp_path/'numeric.svg').read_text()
    ht.save(tmp_path/'numeric.png')
    l=ht._last_layout
    img=np.asarray(Image.open(tmp_path/'numeric.png').convert('RGB'))
    x=int(l['heatmap_x']+l['cell_w']*2.5)
    y=int(l['heatmap_y']-ht.row_gap_pixels-ht._annot_height(ht.top_annotations[0])/2)
    np.testing.assert_allclose(img[y,x],[255,0,0],atol=2)


def test_explicit_order_preserves_positional_metadata_identity(tmp_path):
    ann=ts.rowAnnotation(group=['A','B'])
    ht=ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b']),row_order=[1,0],right_annotation=ann,col_cluster=False,z_score=False,dpi=96)
    ht.save(tmp_path/'ordered.svg')
    assert list(ht.right_annotations[0].df.iloc[:,0])==['B','A']
    np.testing.assert_array_equal(ts.row_order(ht),[1,0])


def test_scalar_subsetting_preserves_matrix_axes():
    ht=ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b'],columns=['x','y']),row_cluster=False,col_cluster=False)
    assert ht[0,:].df.shape==(1,2)
    assert list(ht[0,:].df.index)==['a']
    assert ht[:,0].df.shape==(2,1)


def test_shared_rows_align_at_different_body_widths(tmp_path):
    a=ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b']),row_cluster=False,col_cluster=False,z_score=False,dpi=96,output_width=200,rasterized=True)
    b=ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]],index=['b','a']),row_cluster=False,col_cluster=False,z_score=False,dpi=96,output_width=400,rasterized=True)
    (a+b).save(tmp_path/'aligned.svg')
    root=ET.parse(tmp_path/'aligned.svg').getroot()
    images=root.findall('{http://www.w3.org/2000/svg}image')
    assert len(images)==2
    assert float(images[0].attrib['height'])==pytest.approx(float(images[1].attrib['height']))
    assert float(images[0].attrib['y'])==pytest.approx(float(images[1].attrib['y']))


def test_categorical_heatmap_with_continuous_annotation_has_valid_legend(tmp_path):
    ann=ts.HeatmapAnnotation(df=pd.DataFrame({'Age':[20.,60.]},index=['s1','s2']))
    ht=ts.Heatmap(pd.DataFrame([['A','B']],columns=['s1','s2']),col={'A':'red','B':'blue'},top_annotation=ann,dpi=96)
    ht.save(tmp_path/'mixed.svg')
    root=ET.parse(tmp_path/'mixed.svg').getroot()
    assert all('ColorMapping' not in e.attrib.get('fill','') for e in root.iter())


@pytest.mark.parametrize('rasterized',[False,True])
def test_more_than_254_categories_preserve_explicit_colors(tmp_path,rasterized):
    names=[f'C{i}' for i in range(300)]
    ht=ts.Heatmap(pd.DataFrame([names]),col={v:'red' if v=='C0' else 'blue' for v in names},rasterized=rasterized,dpi=96,output_width=600,show_rownames=False,show_colnames=False)
    if rasterized:
        ht.save(tmp_path/'many.png');l=ht._last_layout
        img=np.asarray(Image.open(tmp_path/'many.png').convert('RGB'))
        np.testing.assert_allclose(img[int(l['heatmap_y']+l['cell_h']/2),int(l['heatmap_x']+l['cell_w']/2)],[255,0,0],atol=1)
    else:
        ht.save(tmp_path/'many.svg')
        root=ET.parse(tmp_path/'many.svg').getroot()
        fills=[e.attrib['fill'] for e in root.iter() if e.tag.endswith('rect') and e.attrib.get('width')==str(ht._last_layout['cell_w'])]
        assert fills[0]=='#ff0000'


def test_primary_categorical_legend_fits_measured_canvas(tmp_path):
    ht=ts.Heatmap(pd.DataFrame([[f'C{i}' for i in range(30)]]),dpi=96,output_width=200,show_rownames=False,show_colnames=False)
    ht.save(tmp_path/'legend-bounds.svg')
    root=ET.parse(tmp_path/'legend-bounds.svg').getroot()
    _,_,width,height=map(float,root.attrib['viewBox'].split())
    labels=[e for e in root.iter() if e.tag.endswith('text') and e.text and e.text.startswith('C')]
    assert len(labels)==30
    assert all(float(e.attrib['y'])<height for e in labels)


def test_label_sides_and_display_labels_do_not_change_identifiers(tmp_path):
    ht=ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]],index=['a','b'],columns=['x','y']),row_order=[1,0],row_labels=['Alpha','Beta'],column_labels=['X label','Y label'],row_names_side='left',column_names_side='top',cluster_columns=False,z_score=False,dpi=96)
    ht.save(tmp_path/'label-sides.svg')
    root=ET.parse(tmp_path/'label-sides.svg').getroot();l=ht._last_layout
    text={e.text:e for e in root.iter() if e.tag.endswith('text')}
    assert float(text['Beta'].attrib['x'])<l['heatmap_x']
    assert float(text['X label'].attrib['y'])<l['heatmap_y']
    assert list(ht.row_names)==['b','a']


def test_horizontal_continuous_legend_is_a_gradient_with_horizontal_ticks(tmp_path):
    lg=ts.Legend(col_fun=ts.colorRamp2([0,1],['white','red']),at=[0,.5,1],labels=['low','mid','high'],title='Value',direction='horizontal')
    lg.save(tmp_path/'horizontal.svg',dpi=96)
    root=ET.parse(tmp_path/'horizontal.svg').getroot()
    rects=[e for e in root.iter() if e.tag.endswith('rect')]
    assert len(rects)>=256
    labels={e.text:e for e in root.iter() if e.tag.endswith('text')}
    assert float(labels['low'].attrib['x'])<float(labels['high'].attrib['x'])
    assert float(labels['low'].attrib['y'])==float(labels['high'].attrib['y'])

@pytest.mark.parametrize('direction',['horizontal','vertical'])
@pytest.mark.parametrize('autoscale',[False,True])
def test_shared_axis_uses_one_dpi_and_gap_geometry(monkeypatch,direction,autoscale):
    from tilesig import appearance
    layouts=[]
    original=appearance.draw_body
    def capture(p,sink,layout):
        layouts.append((dict(layout),p.row_gap_pixels,p.col_gap_pixels))
        return original(p,sink,layout)
    monkeypatch.setattr(appearance,'draw_body',capture)
    df=pd.DataFrame(np.arange(16).reshape(4,4),index=list('abcd'),columns=list('wxyz'))
    opts=dict(row_cluster=False,col_cluster=False,z_score=False,row_split=['a','a','b','b'],column_split=['a','a','b','b'],autoscale=autoscale)
    a=ts.Heatmap(df,dpi=96,row_split_gap=.5,col_split_gap=.5,**opts)
    b=ts.Heatmap(df,dpi=192,row_split_gap=3,col_split_gap=3,**opts)
    ts.HeatmapList(a,b,direction=direction)._scene()
    axis='h' if direction=='horizontal' else 'w'
    gap_index=1 if direction=='horizontal' else 2
    assert layouts[0][0]['heatmap_'+axis]==pytest.approx(layouts[1][0]['heatmap_'+axis])
    assert layouts[0][0]['cell_'+axis]==pytest.approx(layouts[1][0]['cell_'+axis])
    assert layouts[0][gap_index]==pytest.approx(layouts[1][gap_index])


def test_named_numeric_tracks_and_simple_factory_use_continuous_colors(tmp_path):
    ha=ts.HeatmapAnnotation(Age=[20.,40.,60.],col={'Age':ts.colorRamp2([20,60],['white','red'])})
    ht=ts.Heatmap(pd.DataFrame([[1.,2.,3.]],columns=['a','b','c']),top_annotation=ha,dpi=96,z_score=False)
    ht.save(tmp_path/'numeric-keyword.svg')
    assert hasattr(ht.top_annotations[0],'color_mappings')
    simple=ts.anno_simple([0.,.5,1.],col=ts.colorRamp2([0,1],['white','blue']))
    assert hasattr(simple,'color_mappings')
    rows=ts.row_anno_barplot(pd.DataFrame([[1.,2.],[3.,4.]]))
    assert rows.side=='left'
    assert ts.row_anno_boxplot([[1.,2.],[3.,4.]]).side=='left'


def test_composed_rasters_receive_same_translation_as_vector_elements(tmp_path):
    df=pd.DataFrame([[0.,1.],[1.,0.]])
    opts=dict(dpi=96,z_score=False,row_cluster=False,col_cluster=False,output_width=150,show_rownames=False,show_colnames=False,rasterized=True)
    (ts.Heatmap(df,**opts)+ts.Heatmap(df,**opts)).save(tmp_path/'translated.svg')
    root=ET.parse(tmp_path/'translated.svg').getroot()
    images=root.findall('.//{http://www.w3.org/2000/svg}image')
    assert len(images)==2
    first,second=images
    assert float(second.attrib['x'])>=float(first.attrib['x'])+float(first.attrib['width'])


@pytest.mark.parametrize('transform',['rotate(-90 5 7)','rotate(-90,5,7)','rotate(-9e1,5e0,7e0)'])
def test_composed_rotated_text_preserves_rotation_and_translates_origin(tmp_path,transform):
    from tilesig.pdf_renderer import PdfSink
    sink=PdfSink()
    sink.write(f'<g transform="translate(20,30)"><text x="5" y="7" transform="{transform}">label</text></g>')
    op=next(op for op in sink._ops if op[0]=='text')
    assert op[1:3]==(25.,37.)
    assert op[-1]==(-90.,25.,37.)


def test_explicit_split_vectors_work_without_clustering_and_bind_numeric_ids():
    ht=ts.Heatmap(pd.DataFrame(np.arange(12).reshape(6,2)),row_split=['A','B','A','B','A','B'],
                  cluster_rows=False,cluster_columns=False,z_score=False)
    ht._compute_clustering()
    assert list(ht.row_names)==['0','2','4','1','3','5']
    assert list(ht.row_breaks)==[3] and ht.row_linkage is None

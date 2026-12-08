"""Two aligned numeric channels on the existing native heatmap geometry."""
import io
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
from PIL import Image
import tilesig as ts


def matrices():
    colors=pd.DataFrame([[1,2],[3,4]],index=['g1','g2'],columns=['A','B'])
    sizes=pd.DataFrame([[0,.25],[.5,1]],index=colors.index,columns=colors.columns)
    return colors,sizes


def body_circles(plot):
    plot._compute_layout();out=io.StringIO()
    from tilesig.appearance import write_blocks
    write_blocks(plot,out,0,0,20,20)
    return list(ET.fromstring('<g>'+out.getvalue()+'</g>').iter('circle'))


def test_area_proportional_to_size_and_zero_absent():
    colors,sizes=matrices()
    plot=ts.DotHeatmap(colors,sizes)
    circles=body_circles(plot)
    assert len(circles)==3
    radii=np.array([float(e.get('r')) for e in circles])
    np.testing.assert_allclose(radii**2/radii[-1]**2,[.25,.5,1])
    assert float(circles[0].get('cx'))==30 and float(circles[0].get('cy'))==10
    assert plot.row_linkage is None and plot.col_linkage is None


def test_size_ids_follow_explicit_and_cluster_order():
    colors,sizes=matrices()
    plot=ts.DotHeatmap(colors,sizes.iloc[::-1,::-1],row_order=['g2','g1'],column_order=['B','A'])
    circles=body_circles(plot)
    np.testing.assert_allclose([float(e.get('r'))**2/81 for e in circles],[1,.5,.25])
    plot=ts.DotHeatmap(colors,sizes,row_cluster=True,col_cluster=True,row_split=1,col_split=1,cluster_method='ward')
    plot._compute_clustering()
    np.testing.assert_array_equal(plot._dot_sizes(),sizes.loc[plot.row_names,plot.col_names])


@pytest.mark.parametrize('kwargs',[{'size_max':0},{'dot_max_fraction':1.1},{'dot_edge_width':-1},
                                  {'row_compression':2},{'style':'legacy'},{'interactive':True}])
def test_unsupported_or_invalid_dot_options(kwargs):
    colors,sizes=matrices()
    with pytest.raises((ValueError,TypeError)):ts.DotHeatmap(colors,sizes,**kwargs)


def test_size_matrix_validation_and_color_alignment():
    colors,sizes=matrices()
    for bad in [sizes.rename(index={'g1':'absent'}),sizes.iloc[:1],sizes*2,sizes.mask(sizes==0,np.nan),sizes-1]:
        with pytest.raises(ValueError):ts.DotHeatmap(colors,bad)
    with pytest.raises(ValueError,match='numeric'):ts.DotHeatmap(colors.astype(str).replace('1','category'),sizes)


def test_real_native_exports_legends_outlines_annotations_and_pixels(tmp_path):
    colors,sizes=matrices()
    plot=ts.DotHeatmap(colors,sizes,col=ts.colorRamp2([1,4],['#EEEEEE','#1F6F5F']),
        dot_edge_color='black',size_legend_title='Fraction detected',name='Mean expression',
        top_annotation=ts.anno_simple(pd.Series(['x','y'],index=['A','B'])),
        width=45,height=35,dpi=120,row_names_gp={'fontsize':9},column_names_gp={'fontsize':9})
    for fmt in ('svg','png','pdf'):plot.save(tmp_path/f'dot.{fmt}')
    svg=(tmp_path/'dot.svg').read_text()
    assert 'Fraction detected' in svg and 'Mean expression' in svg
    assert 'stroke="#000000"' in svg
    assert (tmp_path/'dot.pdf').read_bytes().startswith(b'%PDF')
    root=ET.fromstring(svg)
    assert len([e for e in root.iter() if e.tag.endswith('circle')])>=3
    l=plot._last_layout
    x=round(l['heatmap_x']+1.5*l['cell_w']);y=round(l['heatmap_y']+1.5*l['cell_h'])
    pixels=np.asarray(Image.open(tmp_path/'dot.png').convert('RGB'))
    np.testing.assert_array_equal(pixels[y,x],[31,111,95])
    x=round(l['heatmap_x']+.5*l['cell_w']);y=round(l['heatmap_y']+.5*l['cell_h'])
    np.testing.assert_array_equal(pixels[y,x],[255,255,255])


def test_composition_subset_and_rename_keep_size_identity(tmp_path):
    colors,sizes=matrices();plot=ts.DotHeatmap(colors,sizes,show_size_legend=False)
    small=ts.subset_heatmap(plot,rows=['g2'],columns=['B','A'])
    np.testing.assert_array_equal(small._dot_sizes(),sizes.loc[['g2'],['B','A']])
    renamed=ts.rename_heatmap(plot,rows=['x','y'],columns=['one','two'])
    np.testing.assert_array_equal(renamed._dot_sizes(),sizes)
    plain=ts.Heatmap(colors,z_score=False)
    combined=plot+plain
    for fmt in ('svg','png','pdf'):combined.save(tmp_path/f'combined.{fmt}')
    assert 'size' not in {kind for kind,_,_ in plot._last_layout['legend_objects']}


def test_existing_clustering_aliases_and_external_tree():
    colors,sizes=matrices()
    tree=np.array([[0,1,1,2]],dtype=float)
    for options in [dict(cluster_rows=True),dict(cluster_columns=False),dict(cluster_rows=tree)]:
        plot=ts.DotHeatmap(colors,sizes,**options)
        plot._compute_clustering()
        assert plot._matrix_sorted.shape==(2,2)


@pytest.mark.parametrize('options',[dict(raster_resize_mat=True),dict(raster_quality=2)])
def test_unsupported_active_raster_controls_are_explicit(options):
    colors,sizes=matrices()
    with pytest.raises(ValueError,match='raster'):ts.DotHeatmap(colors,sizes,**options)


def test_size_legend_and_body_use_identical_physical_area_scale():
    colors,sizes=matrices();plot=ts.DotHeatmap(colors,sizes,width=80,height=60,dpi=100)
    layout=plot._compute_layout()
    from tilesig.appearance import write_blocks
    body=io.StringIO();write_blocks(plot,body,0,0,layout['cell_w'],layout['cell_h'])
    body_radius=max(float(e.get('r')) for e in ET.fromstring('<g>'+body.getvalue()+'</g>').iter('circle'))
    legend=plot._extra_native_legends()[0];out=io.StringIO()
    legend._draw(out,0,0,plot._appearance,legend._layout(plot._appearance))
    legend_radius=max(float(e.get('r')) for e in ET.fromstring('<g>'+out.getvalue()+'</g>').iter('circle'))
    assert body_radius==pytest.approx(legend_radius)
    assert 2*body_radius<=plot._appearance.mm(4.)


def categorical_dot_table():
    return pd.DataFrame({
        'sensor': ['B', 'A', 'A'], 'cycle': ['Warm', 'Cool', 'Warm'],
        'reading': [12, 18, 20], 'count': [10, 10, 5],
        'source': ['Field', 'Bench', 'Field'],
    })


def dot_from_table(data, **kwargs):
    return ts.DotHeatmap.from_table(
        data, row='sensor', column='cycle', color='reading', size='count',
        category='source', markers={'Field': 'triangle', 'Bench': 'square'},
        size_max=20, marker_legend_title='Source', dpi=96, **kwargs,
    )


def test_table_dots_keep_shape_by_id_and_equal_area_for_equal_counts():
    plot = dot_from_table(categorical_dot_table(), row_order=['A', 'B'], column_order=['Cool', 'Warm'])
    svg = ts.draw(plot)
    assert {'Source', 'Field', 'Bench', 'Size'} <= set(ET.fromstring(svg).itertext())
    assert ts.get_component(plot, 'marker_legend') != ts.get_component(plot, 'size_legend')
    from tilesig.appearance import write_blocks
    body = io.StringIO()
    write_blocks(plot, body, 0, 0, 20, 20)
    square, small, large = ET.fromstring('<g>' + body.getvalue() + '</g>')
    assert [element.tag for element in (square, small, large)] == ['rect', 'polygon', 'polygon']
    assert float(square.get('x')) + float(square.get('width')) / 2 == pytest.approx(10)
    areas = []
    for triangle, center in ((small, (30, 10)), (large, (30, 30))):
        vertices = np.array([s.split(',') for s in triangle.get('points').split()], dtype=float)
        np.testing.assert_allclose((vertices.max(axis=0) + vertices.min(axis=0)) / 2, center)
        areas.append(np.ptp(vertices[:, 0]) * np.ptp(vertices[:, 1]) / 2)
    width = float(square.get('width'))
    np.testing.assert_allclose(areas, [width**2 / 2, width**2])
    assert (plot.vmin, plot.vmax) == (12, 20)


def test_table_dots_keep_their_category_after_selection_and_rename():
    plot = dot_from_table(categorical_dot_table(), show_size_legend=False)
    selected = ts.subset_heatmap(plot, rows=['A'], columns=['Cool'])
    renamed = ts.rename_heatmap(selected, rows=['New row'], columns=['New column'])
    svg = ts.draw(renamed)
    labels = set(ET.fromstring(svg).itertext())
    assert {'Source', 'Bench', 'New row', 'New column'} <= labels
    assert {'Field', 'Size'}.isdisjoint(labels)


def test_table_dots_validate_duplicate_cells_and_dense_size_budget():
    data = categorical_dot_table()
    with pytest.raises(ValueError, match='one record per'):
        dot_from_table(pd.concat([data, data.iloc[:1]], ignore_index=True))
    with pytest.raises(MemoryError, match='max_dot_cells'):
        dot_from_table(data, max_dot_cells=3)

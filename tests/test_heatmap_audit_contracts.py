"""Fresh Heatmap audit probes; native semantics, never blanket R equivalence."""
import numpy as np
import pandas as pd
import pytest
import tilesig as ts

@pytest.mark.parametrize('name,value',[('raster_device','png'),('raster_device_param',{}),
    ('raster_by_magick',False),('raster_magick_filter','Lanczos')])
def test_r_device_controls_are_rejected_instead_of_ignored(name,value):
    with pytest.raises(TypeError,match=name):ts.Heatmap([[1.,2.],[3.,4.]],**{name:value})

@pytest.mark.parametrize('old,new,value',[('cluster_rows','row_cluster',False),
 ('cluster_columns','col_cluster',False),('width','width_mm',80),('height','height_mm',60),
 ('row_gap','row_gap_mm',2),('column_gap','column_gap_mm',2),('row_dend_width','row_dend_width_mm',8)])
def test_alias_conflicts_cannot_silently_override_native_setting(old,new,value):
    with pytest.raises(TypeError,match='both supplied'):
        ts.Heatmap([[1.,2.],[3.,4.]],**{old:value,new:value})

def test_heatmap_explicit_orders_labels_callbacks_and_raw_values_survive_export(tmp_path):
    data=pd.DataFrame([[1.,3.],[7.,8.]],index=['r1','r2'],columns=['c1','c2']);before=data.copy()
    seen=[]
    h=ts.Heatmap(data,row_order=['r2','r1'],column_order=['c2','c1'],
        row_labels=['Row one','Row two'],column_labels=['Col one','Col two'],
        post_fun=lambda plot,sink,layout:seen.append(tuple(plot.row_names)),
        z_score=False,dpi=96,show_heatmap_legend=False)
    for fmt in ['svg','png','pdf']:h.save(tmp_path/('ordered.'+fmt))
    np.testing.assert_array_equal(h._matrix_sorted,np.array([[8.,7.],[3.,1.]],np.float32))
    pd.testing.assert_frame_equal(data,before)
    assert seen and all(names==('r2','r1') for names in seen)
    svg=(tmp_path/'ordered.svg').read_text();assert 'Row one' in svg and 'Col two' in svg

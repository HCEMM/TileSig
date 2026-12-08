"""Explicit native boundaries discovered in the 24+59 formal source audit."""
import pytest
import tilesig as ts

@pytest.mark.parametrize('key,value',[('name','Collection'),('simple_anno_size_adjust',False)])
def test_reserved_r_collection_dispatch_cannot_be_mistaken_for_data(key,value):
    with pytest.raises(TypeError,match=key):ts.HeatmapAnnotation(A=['x','y'],**{key:value})

@pytest.mark.parametrize('value',[False,True])
def test_r_silent_device_lifecycle_is_not_silently_accepted(value):
    with pytest.raises(TypeError,match='silent'):ts.pheatmap([[1.,2.],[3.,4.]],silent=value)


def test_pheatmap_width_height_keep_native_body_mm_not_r_page_inches():
    p=ts.pheatmap([[1.,2.],[3.,4.]],width=60,height=40,dpi=96,scale='none',cluster_rows=False,cluster_cols=False)
    layout=p._compute_layout()
    assert layout['heatmap_w']==pytest.approx(p._appearance.mm(60))
    assert layout['heatmap_h']==pytest.approx(p._appearance.mm(40))

"""Compact physical defaults must preserve clustering and linear height geometry."""
import numpy as np
import pytest
from tilesig import Heatmap,HeatmapConfig


@pytest.mark.parametrize('dpi',[96,160])
@pytest.mark.parametrize('sides',[('left','top'),('right','bottom')])
def test_compact_default_preserves_tree_body_and_order(dpi,sides):
    rng=np.random.default_rng(19)
    matrix=rng.normal(size=(12,10))
    matrix[:6,:5]+=5
    options=dict(row_split=1,column_split=1,z_score=False,use_gpu=False,dpi=dpi,
                 width_mm=70,height_mm=55,row_dend_side=sides[0],column_dend_side=sides[1])
    compact=Heatmap(matrix,**options)
    previous=Heatmap(matrix,row_dend_width=10,column_dend_height=10,**options)
    layout=compact._compute_layout();old=previous._compute_layout()
    assert layout['row_dendro_w']==pytest.approx(6*dpi/25.4)
    assert layout['col_dendro_h']==pytest.approx(6*dpi/25.4)
    assert layout['heatmap_w']==old['heatmap_w']
    assert layout['heatmap_h']==old['heatmap_h']
    assert compact.dendro_power==previous.dendro_power==1
    for axis in ['row','col']:
        np.testing.assert_array_equal(getattr(compact,axis+'_linkage'),getattr(previous,axis+'_linkage'))
        np.testing.assert_array_equal(getattr(compact,'_'+axis+'_order'),getattr(previous,'_'+axis+'_order'))
    assert old['full_w']-layout['full_w']==pytest.approx(4*dpi/25.4,abs=1)
    assert old['full_h']-layout['full_h']==pytest.approx(4*dpi/25.4,abs=1)


def test_config_and_none_fallback_match_compact_default():
    assert HeatmapConfig().row_dend_width_mm==6
    assert HeatmapConfig().column_dend_height_mm==6
    plot=Heatmap(np.arange(25).reshape(5,5),row_split=1,column_split=1,
                 row_dend_width_mm=None,column_dend_height_mm=None,dpi=127,use_gpu=False)
    layout=plot._compute_layout()
    assert layout['row_dendro_w']==pytest.approx(30)
    assert layout['col_dendro_h']==pytest.approx(30)

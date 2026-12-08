"""Real density amplitude scaling and declarative category-native callbacks."""
import io
import xml.etree.ElementTree as ET
from types import SimpleNamespace
import pandas as pd
import numpy as np
import pytest
import tilesig as ts
from tilesig.annotations_extra import AnnotationPanel
from tilesig.style import Appearance

class Sink(io.StringIO):
    def __init__(self):super().__init__();self.plotter=SimpleNamespace(_appearance=Appearance(96))

def density_scene(scale):
    ann=ts.anno_density([[0,1,2],[1,2,3],[2,3,4]],joyplot_scale=scale,axis=False)
    f=Sink();values=list(ann.df.iloc[:,0]);pos={0:20,1:40,2:60}
    panels=[AnnotationPanel(f,10,100,60,40,(0,1,2),('a','b','c'),tuple(values),'down',10)]
    ann._render(f,values,panels,pos,100,40,20,'down',10)
    return list(ET.fromstring('<svg>'+f.getvalue()+'</svg>')),ann

def test_density_scale_changes_real_amplitude_but_not_estimator_and_clips_slice_edge():
    a,one=density_scene(1);b,two=density_scene(2)
    def xs(node):return np.array([float(v.split(',')[0]) for v in node.get('points').split()])
    np.testing.assert_allclose(xs(b[1])-40,2*(xs(a[1])-40))
    assert xs(b[-1]).max()<=70
    assert one._estimate([[0,1,2]],{0:20})[2]==two._estimate([[0,1,2]],{0:20})[2]
    with pytest.raises(ValueError,match='lines'):ts.anno_density([[1,2]],type='violin',joyplot_scale=2)
    for invalid in [0,-1,np.inf,True]:
        with pytest.raises((ValueError,TypeError)):ts.anno_density([[1,2]],joyplot_scale=invalid)

def test_custom_graphics_mapping_dispatches_final_order_ids_and_skips_unmapped(tmp_path):
    seen=[]
    graphics={'A':lambda ctx:(seen.append((ctx.names,ctx.values)),ctx.rect(fill='red')),
              'B':lambda ctx:ctx.text('B')}
    ann=ts.anno_customize(pd.Series(['A','B','missing'],index=['a','b','c']),graphics=graphics)
    graphics.clear() # Mapping is privately captured; callbacks remain ordinary Python callables.
    h=ts.Heatmap(pd.DataFrame([[1.,2.,3.]],columns=['a','b','c']),column_order=[2,0,1],top_annotation=ann,z_score=False,show_heatmap_legend=False)
    for fmt in ('svg','png','pdf'):h.save(tmp_path/('custom.'+fmt))
    assert seen and all(s==( ('a',),('A',)) for s in seen)
    assert '>B<' in (tmp_path/'custom.svg').read_text()
    with pytest.raises(TypeError,match='graphics|panel_fun'):ts.anno_customize(['A'],graphics={'A':lambda c:None},panel_fun=lambda c:None)
    with pytest.raises(TypeError,match='callable'):ts.anno_customize(['A'],graphics={'A':12})

def test_density_specific_scaling_cannot_be_ignored_by_specialized_joyplot():
    with pytest.raises(TypeError,match='joyplot_scale|scale'):
        ts.anno_joyplot([[1,2]],joyplot_scale=2)

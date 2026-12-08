"""Native zoom link depth, proportional span extension and open connectors."""
import io
import copy
from types import SimpleNamespace
import xml.etree.ElementTree as ET
import numpy as np
import pytest
import tilesig as ts
from tilesig.style import Appearance

class Sink(io.StringIO):
    def __init__(self,dpi):super().__init__();self.plotter=SimpleNamespace(_appearance=Appearance(dpi))

def render(track,direction='down',dpi=96):
    f=Sink(dpi);seen=[];track.panel_fun=lambda ctx:seen.append(ctx)
    values=list(track.df.iloc[:,0]);positions={i:50+20*i for i in range(len(values))}
    from tilesig.annotations_extra import AnnotationPanel
    panels=[AnnotationPanel(f,40,100,80,60,tuple(range(len(values))),tuple(map(str,range(len(values)))),tuple(values),direction,12)]
    track._render(f,values,panels,positions,100,60,20,direction,12)
    return seen,list(ET.fromstring('<svg>'+f.getvalue()+'</svg>'))


@pytest.mark.parametrize('direction',['down','up'])
@pytest.mark.parametrize('dpi',[96,192])
def test_column_link_height_is_physical_and_independent_of_width(direction,dpi):
    ann=ts.anno_zoom({'A':[0,1]},n=2,link_width=1,link_height=3)
    panels,lines=render(ann,direction,dpi)
    edge=100+(-1 if direction=='up' else 1)*Appearance(dpi).mm(3)
    assert all(float(line.get('y2'))==pytest.approx(edge) for line in lines)
    assert panels[0].height==pytest.approx(60-Appearance(dpi).mm(3))


def test_extend_uses_independent_fractions_of_original_along_span():
    plain,_=render(ts.anno_zoom({'A':[0,1,2,3]},n=4,link_width=3,gap=0))
    expanded,_=render(ts.anno_zoom({'A':[0,1,2,3]},n=4,link_width=3,gap=0,extend=[.1,.25]))
    assert expanded[0].x==pytest.approx(plain[0].x-8)
    assert expanded[0].width==pytest.approx(plain[0].width+28)


def test_internal_line_controls_panel_edge_of_actual_group_connector():
    opts=dict(n=4,link_width=3,gap=0)
    _,closed=render(ts.anno_zoom({'A':[0,1,3]},internal_line=True,**opts))
    _,opened=render(ts.anno_zoom({'A':[0,1,3]},internal_line=False,**opts))
    assert len(closed)==len(opened)==2 # contiguous runs, never across unselected2
    assert all(e.tag=='polyline' for e in closed+opened)
    assert all(len(e.get('points').split())==5 for e in closed)
    assert all(len(e.get('points').split())==4 for e in opened)
    assert all(e.get('points').split()[0]==e.get('points').split()[-1] for e in closed)


def test_omitted_zoom_controls_preserve_legacy_geometry():
    a=ts.anno_zoom({'A':[0,1]},n=2)
    b=copy.deepcopy(a)
    panels,nodes=render(a);other,other_nodes=render(b)
    assert [e.attrib for e in nodes]==[e.attrib for e in other_nodes]
    assert all(e.tag=='line' for e in nodes)
    assert panels[0].width==other[0].width


@pytest.mark.parametrize('kwargs',[{'extend':[-1,0]},{'extend':[0,0,0]},{'extend':np.inf},{'internal_line':'yes'},{'link_height':-1},{'which':'row','link_height':3}])
def test_new_controls_validate(kwargs):
    with pytest.raises((TypeError,ValueError)):ts.anno_zoom({'A':[0]},n=1,**kwargs)


def test_extension_reserved_in_exported_canvas(tmp_path):
    seen=[]
    ann=ts.anno_zoom({'A':[0,1,2,3]},n=4,extend=[.2,.3],internal_line=False,link_height=3,panel_fun=lambda ctx:(seen.append(ctx),ctx.rect()))
    h=ts.Heatmap([[1.,2.,3.,4.]],top_annotation=ann,cluster_rows=False,cluster_columns=False,z_score=False,dpi=96)
    for fmt in ('svg','pdf','png'):h.save(tmp_path/('zoom.'+fmt))
    layout=h._last_layout
    assert all(c.x>=0 and c.y>=0 and c.x+c.width<=layout['full_w'] and c.y+c.height<=layout['full_h'] for c in seen)

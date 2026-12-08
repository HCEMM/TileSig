"""Named modern tracks expose the same component names users attach."""
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


@pytest.mark.parametrize('kind',['empty','points','text','custom'])
def test_collection_name_addresses_a_single_modern_annotation_component(kind,tmp_path):
    x=pd.Series([.1,.4,.7,.9],index=list('abcd'))
    track={'empty':lambda:ts.anno_empty(x,which='row'),
           'points':lambda:ts.anno_points(x,which='row'),
           'text':lambda:ts.anno_text(x.astype(str),which='row'),
           'custom':lambda:ts.anno_customize(x,panel_fun=lambda ctx:ctx.rect(),which='row')}[kind]()
    h=ts.Heatmap(pd.DataFrame(np.arange(12.).reshape(4,3),index=x.index),
        left_annotation=ts.rowAnnotation(Inspection=track,annotation_width=15),
        z_score=False,row_cluster=False,col_cluster=False,use_gpu=False,dpi=96)
    visited=[]
    def draw(ctx):
        visited.append(ctx.width)
        ctx.text('NAMED REGION',fontsize=10)
    ts.decorate_annotation(h,'Inspection',draw)
    h.save(tmp_path/'named.svg')
    assert visited and visited[0]==pytest.approx(15*96/25.4)
    assert ts.component_width(h,'left_annotation:Inspection')==pytest.approx(15)
    assert 'Inspection' in ts.list_components(h)
    assert any(n.text=='NAMED REGION' for n in ET.parse(tmp_path/'named.svg').getroot().iter())

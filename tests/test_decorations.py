import xml.etree.ElementTree as ET
import pandas as pd
import tilesig as ts


def test_body_decoration_uses_final_physical_viewport(tmp_path):
    assert hasattr(ts,'decorate_heatmap_body')
    ht=ts.Heatmap(pd.DataFrame([[1.,2.],[3.,4.]]),cluster_rows=False,cluster_columns=False,z_score=False,dpi=96)
    seen=[]
    def highlight(ctx):
        seen.append((ctx.width,ctx.height));ctx.rect(fill='none',stroke='#123456',stroke_width=2)
        ctx.text('őű',x=.5,y=.5)
    ts.decorate_heatmap_body(ht,highlight)
    ht.save(tmp_path/'decorated.svg')
    root=ET.parse(tmp_path/'decorated.svg').getroot()
    assert any(e.attrib.get('stroke')=='#123456' for e in root.iter())
    assert any(e.text=='őű' for e in root.iter())
    assert seen==[(ht._last_layout['heatmap_w'],ht._last_layout['heatmap_h'])]
    ht.save(tmp_path/'decorated.pdf')
    assert (tmp_path/'decorated.pdf').read_bytes().startswith(b'%PDF')


def test_named_annotation_decoration_and_component_queries(tmp_path):
    assert hasattr(ts,'decorate_annotation')
    ann=ts.HeatmapAnnotation(df=pd.DataFrame({'group':['A','B']},index=['x','y']))
    ht=ts.Heatmap(pd.DataFrame([[1.,2.]],columns=['x','y']),top_annotation=ann,cluster_rows=False,cluster_columns=False,z_score=False,dpi=96)
    ts.decorate_annotation(ht,'group',lambda ctx:ctx.rect(fill='none',stroke='red'))
    ht.save(tmp_path/'annotated.svg')
    assert 'group' in ts.list_components(ht)
    assert ts.component_width(ht,'heatmap_body')>0


def test_visual_global_options_are_resettable_and_explicit_wins():
    assert hasattr(ts,'ht_opt')
    try:
        ts.ht_opt(row_fontsize=20,show_colnames=False)
        a=ts.Heatmap([[1.,2.]],row_cluster=False,col_cluster=False,dpi=96)
        a._compute_layout()
        assert a.row_fontsize==20 and a.show_colnames is False
        b=ts.Heatmap([[1.,2.]],row_cluster=False,col_cluster=False,row_fontsize=11,dpi=96)
        b._compute_layout();assert b.row_fontsize==11
        assert b.z_score is True
    finally:ts.ht_opt(RESET=True)

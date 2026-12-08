import numpy as np
import pandas as pd
import pytest
import xml.etree.ElementTree as ET
import tilesig as ts


def test_smart_alignment_keeps_widths_and_separates_boxes_in_range():
    assert hasattr(ts,'smartAlign2')
    boxes=ts.smartAlign2([0.,1.,2.],[4.,5.,6.],range=[0,20])
    np.testing.assert_allclose(boxes['end']-boxes['start'],4)
    assert boxes['start'].min()>=0 and boxes['end'].max()<=20
    assert np.all(boxes['start'].to_numpy()[1:]>=boxes['end'].to_numpy()[:-1])
    unchanged=ts.smartAlign2([[14.,18.],[0.,4.],[7.,11.]],range=[0,20])
    np.testing.assert_allclose(unchanged.to_numpy(),[[14.,18.],[0.,4.],[7.,11.]])


@pytest.mark.parametrize('side',['left','right','top','bottom'])
def test_dense_mark_labels_repel_and_keep_original_connectors(tmp_path,side):
    ann=ts.anno_mark([0,1,2],['GENE_A','GENE_B','GENE_C'],n=40,side=side,
                      labels_gp={'fontsize':12,'col':'#123456'},padding=1)
    df=pd.DataFrame(np.arange(1600).reshape(40,40))
    ht=ts.Heatmap(df,annotations=[ann],output_width=300,dpi=96,z_score=False,
                  cluster_rows=False,cluster_columns=False,show_rownames=False,show_colnames=False)
    path=tmp_path/f'marks-{side}.svg';ht.save(path)
    root=ET.parse(path).getroot()
    labels=[e for e in root.iter() if e.tag.endswith('text') and e.text in ('GENE_A','GENE_B','GENE_C')]
    assert len(labels)==3 and all(e.attrib['fill']=='#123456' for e in labels)
    coordinate='y' if side in ('left','right') else 'x'
    centers=sorted(float(e.attrib[coordinate]) for e in labels)
    assert np.min(np.diff(centers))>=16
    assert len([e for e in root.iter() if e.tag.endswith('line')])>=6
    ht.save(tmp_path/f'marks-{side}.png');ht.save(tmp_path/f'marks-{side}.pdf')


def test_mark_graphical_labels_bind_selected_items_through_reordering(tmp_path):
    ann=ts.anno_mark([0,3],['FIRST','FOURTH'],n=4,which='row',labels_gp={'col':['#123456','#654321']})
    ht=ts.Heatmap(pd.DataFrame([[1.],[2.],[3.],[4.]],index=list('abcd')),row_order=[3,2,1,0],left_annotation=ann,dpi=96,z_score=False)
    path=tmp_path/'identity.svg';ht.save(path)
    text={e.text:e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')}
    assert text['FIRST'].attrib['fill']=='#123456' and text['FOURTH'].attrib['fill']=='#654321'
    assert float(text['FOURTH'].attrib['y'])<float(text['FIRST'].attrib['y'])


def test_mark_label_fonts_follow_selected_identity_and_recycle_sizes(tmp_path):
    ann=ts.anno_mark([0,3],['FIRST','FOURTH'],n=4,which='row',labels_gp={'fontsize':[8,16]})
    ht=ts.Heatmap(pd.DataFrame([[1.],[2.],[3.],[4.]],index=list('abcd')),row_order=[3,2,1,0],left_annotation=ann,dpi=96,z_score=False)
    path=tmp_path/'font-identity.svg';ht.save(path)
    text={e.text:e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')}
    assert float(text['FIRST'].attrib['font-size'])==pytest.approx(8/72*96)
    assert float(text['FOURTH'].attrib['font-size'])==pytest.approx(16/72*96)


@pytest.mark.parametrize('side',['left','right'])
@pytest.mark.parametrize('points',[None,16])
def test_fixed_mark_band_reserves_label_overflow_before_legend(tmp_path,side,points):
    from tilesig.name_layout import envelope
    labels=['Marker alpha','Marker beta','Long marker gamma']
    ann=ts.anno_mark([1,8,16],labels,n=18,side=side,width=12,
                     **({'labels_gp':{'fontsize':points}} if points else {}))
    plot=ts.Heatmap(np.arange(324).reshape(18,18),annotations=[ann],
                    width=80,height=65,dpi=160,z_score=False,
                    row_cluster=False,col_cluster=False,show_rownames=False,
                    heatmap_legend_side=side)
    path=tmp_path/f'{side}-{points}.svg';plot.save(path)
    nodes=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text') and e.text in labels]
    assert len(nodes)==3
    for e in nodes:
        assert float(e.get('font-size'))==pytest.approx((points or 9)*160/72)
        box=envelope(dict(text=e.text,x=float(e.get('x')),y=float(e.get('y')),
                     size=float(e.get('font-size')),anchor=e.get('text-anchor'),rotation=0),plot._appearance.font_family)
        for scene in plot._last_layout['legend_scenes']:
            x,y,w,h=scene['box']
            assert min(box[2],x+w)<=max(box[0],x) or min(box[3],y+h)<=max(box[1],y)

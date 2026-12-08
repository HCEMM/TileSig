"""Row annotation titles and numeric labels remain upright and separated."""
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import tilesig as ts
from tilesig.name_layout import envelope


def test_row_defaults_place_upright_titles_and_axis_above(tmp_path):
    data=pd.DataFrame(np.arange(36).reshape(6,6),index=[f'g{i}' for i in range(6)])
    plot=ts.Heatmap(data,z_score=False,row_cluster=False,col_cluster=False,dpi=160,
        width=70,height=55,
        top_annotation=ts.HeatmapAnnotation(Group=list('aaabbb'),Score=np.linspace(0,1,6),annotation_name_side='left'),
        left_annotation=ts.rowAnnotation(Module=list('aaabbb'),simple_anno_size=4),
        right_annotation=ts.rowAnnotation(Mean=ts.anno_barplot(data.mean(axis=1),which='row',axis=True)))
    path=tmp_path/'labels.svg';plot.save(path);root=ET.parse(path).getroot()
    texts=[e for e in root.iter() if e.tag.endswith('text')]
    module=next(e for e in texts if e.text=='Module' and e.get('font-weight')!='bold')
    mean=next(e for e in texts if e.text=='Mean')
    layout=plot._last_layout
    assert module.get('transform').startswith('rotate(-90')
    assert abs(float(module.get('y'))-(layout['heatmap_y']+layout['heatmap_h']/2))<1e-6
    assert not mean.get('transform') and mean.get('text-anchor')=='middle'
    assert float(mean.get('y'))<layout['heatmap_y']
    defaults=ts.default_axis_param('row');assert defaults['side']=='top' and defaults['labels_rot']==0
    assert float(module.get('x'))<layout['heatmap_x']
    assert float(mean.get('x'))>layout['heatmap_x']+layout['heatmap_w']


def test_explicit_old_row_style_remains_available():
    ann=ts.rowAnnotation(Module=['a','b'],annotation_name_side='bottom',annotation_name_rot=-90)
    plot=ts.Heatmap([[1,2],[3,4]],left_annotation=ann,z_score=False,row_cluster=False,col_cluster=False)
    from tilesig.annotation_names import name_geometry
    plot._compute_layout();geometry=name_geometry(plot.left_annotations[0],plot,0,100,-20,10,True)
    assert geometry[1]>100 and geometry[6]==-90


def test_adjacent_plot_titles_and_automatic_ticks_do_not_touch(tmp_path):
    annotation=ts.rowAnnotation(
        Control=ts.anno_barplot([1.,2.,3.,4.],which='row'),
        Treatment=ts.anno_barplot([2.,3.,4.,5.],which='row'))
    plot=ts.Heatmap(np.arange(16).reshape(4,4),left_annotation=annotation,
                    row_cluster=False,col_cluster=False,z_score=False,dpi=160)
    path=tmp_path/'adjacent.svg';plot.save(path)
    boxes=[]
    for e in ET.parse(path).getroot().iter():
        if e.tag.endswith('text') and e.text in ('Control','Treatment'):
            boxes.append(envelope(dict(text=e.text,x=float(e.get('x')),y=float(e.get('y')),
                         size=float(e.get('font-size')),anchor=e.get('text-anchor'),rotation=0),plot._appearance.font_family))
    assert len(boxes)==2
    a,b=boxes
    assert min(a[2],b[2])<=max(a[0],b[0]) or min(a[3],b[3])<=max(a[1],b[1])


def test_row_block_labels_follow_attached_orientation(tmp_path):
    annotation=ts.rowAnnotation(Block=ts.anno_block(['a','a','b','b'],labels={'a':'Module I','b':'Module II'}))
    plot=ts.Heatmap(np.arange(16).reshape(4,4),left_annotation=annotation,
                    row_cluster=False,col_cluster=False,z_score=False,dpi=160)
    path=tmp_path/'blocks.svg';plot.save(path)
    labels=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text') and e.text in ('Module I','Module II')]
    assert len(labels)==2 and all(e.get('transform').startswith('rotate(-90') for e in labels)

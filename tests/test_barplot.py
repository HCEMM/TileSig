import numpy as np
import pandas as pd
from PIL import Image
import tilesig as ts


def test_stacked_barplot_uses_all_series_in_one_track(tmp_path):
    assert hasattr(ts,'StackedBarAnnotation')
    values=pd.DataFrame({'MUT':[1.,0.],'AMP':[1.,2.]},index=['a','b'])
    ann=ts.anno_barplot(values,colors={'MUT':'red','AMP':'blue'},show_values=False)
    assert isinstance(ann,ts.StackedBarAnnotation)
    ht=ts.Heatmap(pd.DataFrame([[1.,2.]],columns=['a','b']),top_annotation=ann,cluster_rows=False,cluster_columns=False,z_score=False,dpi=96)
    ht.save(tmp_path/'stacked.png')
    l=ht._last_layout;im=np.asarray(Image.open(tmp_path/'stacked.png').convert('RGB'))
    assert l['top_h']<ht._annot_height(ht.top_annotations[0])*1.5
    x=int(l['heatmap_x']+l['cell_w']/2)
    top=l['heatmap_y']-ht.row_gap_pixels-ht._annot_height(ht.top_annotations[0])
    height=ht._annot_height(ht.top_annotations[0])
    np.testing.assert_allclose(im[int(top+height*.75),x],[255,0,0],atol=1)
    np.testing.assert_allclose(im[int(top+height*.25),x],[0,0,255],atol=1)


def test_oncoprint_has_event_legends_and_default_count_annotations(tmp_path):
    ht=ts.oncoPrint(pd.DataFrame([['MUT;AMP','MUT'],['DEL','']],columns=['a','b']),dpi=96,col={'MUT':'red','AMP':'blue','DEL':'green'})
    ht.save(tmp_path/'onco.svg')
    assert ht.top_annotations and ht.right_annotations
    import xml.etree.ElementTree as ET
    root=ET.parse(tmp_path/'onco.svg').getroot()
    text={e.text for e in root.iter() if e.tag.endswith('text')}
    assert {'MUT','AMP','DEL'}<=text


def test_stacked_bar_values_are_rendered_only_when_requested(tmp_path):
    import xml.etree.ElementTree as ET
    data=pd.DataFrame({'A':[1.25,3.5],'B':[2.75,-4.5]},index=['x','y'])
    for enabled in (False,True):
        ann=ts.StackedBarAnnotation(data,show_values=enabled,height=100,fontsize=8)
        ht=ts.Heatmap(pd.DataFrame([[0.,1.]],columns=['x','y']),top_annotation=ann,dpi=96,z_score=False,show_colnames=False,show_rownames=False)
        path=tmp_path/f'values-{enabled}.svg';ht.save(path)
        labels={e.text for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')}
        if enabled:assert {'1.25','2.75','3.5','-4.5'}<=labels
        else:assert not {'1.25','2.75','3.5','-4.5'} & labels

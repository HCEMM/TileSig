import numpy as np
import pandas as pd
import pytest
from PIL import Image
import tilesig as ts


def test_oncoprint_multiple_events_are_drawn_and_counted(tmp_path):
    assert hasattr(ts,'oncoPrint')
    mat=pd.DataFrame([['MUT;AMP',''],['DEL','MUT']],index=['TP53','RB1'],columns=['s1','s2'])
    ht=ts.oncoPrint(mat,col={'MUT':'red','AMP':'blue','DEL':'green'},dpi=96)
    ht.save(tmp_path/'onco.svg')
    svg=(tmp_path/'onco.svg').read_text()
    assert '#ff0000' in svg and '#0000ff' in svg and '#008000' in svg
    assert ht.alteration_counts['MUT']==2
    assert ht.z_score is False
    assert mat.iloc[0,0]=='MUT;AMP'


def test_upset_uses_real_combination_sizes_and_connectors(tmp_path):
    assert hasattr(ts,'UpSet')
    m=ts.make_comb_mat({'A':['a','b'],'B':['b','c']})
    ht=ts.UpSet(m,dpi=96)
    ht.save(tmp_path/'upset.svg')
    assert '<circle' in (tmp_path/'upset.svg').read_text()
    assert list(sorted(ht.combination_sizes))==[1,1,1]
    assert len(ht.top_annotations)>0
    ht.save(tmp_path/'upset.png')
    assert np.asarray(Image.open(tmp_path/'upset.png')).std()>0


@pytest.mark.parametrize('kind',['densityHeatmap','frequencyHeatmap'])
def test_distribution_heatmaps_have_finite_data_and_real_export(tmp_path,kind):
    assert hasattr(ts,kind)
    ht=getattr(ts,kind)({'a':[0.,1.,2.],'b':[1.,1.,1.]},dpi=96,bins=16)
    ht.save(tmp_path/f'{kind}.svg')
    assert ht.df.shape==(16,2)
    assert np.isfinite(ht.df.to_numpy()).all()


def test_oncoprint_binary_type_matrices(tmp_path):
    assert hasattr(ts,'oncoPrint')
    ht=ts.oncoPrint({'MUT':pd.DataFrame([[1,0],[0,1]]),'AMP':pd.DataFrame([[1,0],[0,0]])},dpi=96)
    ht.save(tmp_path/'binary.pdf')
    assert (tmp_path/'binary.pdf').read_bytes().startswith(b'%PDF')
    assert ht.alteration_counts['MUT']==2


def test_upset_membership_follows_explicit_order_and_slice_gaps(tmp_path):
    import xml.etree.ElementTree as ET
    m=ts.make_comb_mat({'A':['a','b'],'B':['b','c']})
    ht=ts.UpSet(m,row_order=[1,0],col_split_gap=1,row_split_gap=1,dpi=96)
    ht.save(tmp_path/'ordered.svg')
    l=ht._last_layout
    circles=ET.parse(tmp_path/'ordered.svg').getroot().findall('.//{http://www.w3.org/2000/svg}circle')
    assert len(circles)==ht.df.size
    for circle in circles:
        x=float(circle.attrib['cx']);y=float(circle.attrib['cy'])
        j=int((x-l['heatmap_x'])/l['cell_w'])
        i=0 if y<l['heatmap_y']+l['cell_h'] else 1
        assert circle.attrib['fill']==('#000000' if ht._matrix_sorted[i,j] else '#cccccc')
        expected=l['heatmap_y']+(i+.5)*l['cell_h']+sum(b<=i for b in ht.row_breaks)*ht.row_gap_pixels
        assert y==pytest.approx(expected)


def test_oncoprint_custom_graphics_receive_full_cell_geometry(tmp_path):
    calls=[]
    def graphic(f,x,y,w,h):calls.append((w,h))
    ht=ts.oncoPrint(pd.DataFrame([['MUT;AMP']]),alter_fun={'MUT':graphic,'AMP':graphic},dpi=96)
    ht.save(tmp_path/'callbacks.svg')
    assert len(calls)==2
    assert all(w==pytest.approx(ht._last_layout['cell_w']) and h==pytest.approx(ht._last_layout['cell_h']) for w,h in calls)


def test_alter_graphic_and_preview_render_real_shapes(tmp_path):
    assert hasattr(ts,'alter_graphic') and hasattr(ts,'test_alter_fun')
    graphics={'MUT':ts.alter_graphic('rect',height=.4,fill='red'), 'AMP':ts.alter_graphic('point',fill='blue')}
    ht=ts.test_alter_fun(graphics,dpi=96)
    ht.save(tmp_path/'graphics.svg')
    text=(tmp_path/'graphics.svg').read_text()
    assert '#ff0000' in text and '<circle' in text and '#0000ff' in text


def test_oncoprint_fraction_bar_uses_selected_types(tmp_path):
    assert hasattr(ts,'anno_oncoprint_barplot')
    ann=ts.anno_oncoprint_barplot(type=['MUT'],show_fraction=True,show_values=True,height=80)
    ht=ts.oncoPrint(pd.DataFrame([['MUT;AMP','MUT'],['AMP','']],columns=['a','b']),top_annotation=ann,dpi=96)
    ht.save(tmp_path/'fractions.svg')
    import xml.etree.ElementTree as ET
    labels={e.text for e in ET.parse(tmp_path/'fractions.svg').getroot().iter() if e.tag.endswith('text')}
    assert '0.5' in labels


def test_deferred_oncoprint_bar_preserves_wrapper_name_style_and_axis_space(tmp_path):
    import xml.etree.ElementTree as ET
    ann=ts.HeatmapAnnotation(Fraction=ts.anno_oncoprint_barplot(type=['MUT'],show_fraction=True,
                            axis_param={'at':[0,.5],'labels':['very long zero axis label','maximum']}),
                            annotation_name_gp={'col':'#123456','fontsize':12},show_legend=False)
    ht=ts.oncoPrint(pd.DataFrame([['MUT',''],['','MUT']],columns=['a','b']),top_annotation=ann,dpi=96)
    path=tmp_path/'deferred.svg';ht.save(path)
    text={e.text:e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')}
    assert 'Fraction' in text and text['Fraction'].attrib['fill']=='#123456'
    assert float(text['very long zero axis label'].attrib['x'])>0


def test_deferred_row_oncoprint_bar_validates_actual_axis_orientation(tmp_path):
    ann=ts.anno_oncoprint_barplot(which='row',axis_param={'side':'bottom'})
    ht=ts.oncoPrint(pd.DataFrame([['M',''],['','M']]),right_annotation=ann,dpi=96)
    ht.save(tmp_path/'row-axis.svg')

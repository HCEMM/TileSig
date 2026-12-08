"""Native chapter-two style controls preserve geometry and export identity."""
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts
from tilesig.name_layout import envelope


def heat(**kwargs):
    frame=pd.DataFrame(np.arange(36.).reshape(6,6),index=list('abcdef'),columns=list('uvwxyz'))
    if 'cluster_rows' in kwargs:row=kwargs.pop('cluster_rows')
    else:row=False
    column=kwargs.pop('cluster_columns',False)
    return ts.Heatmap(frame,z_score=False,cluster_rows=row,cluster_columns=column,
        use_gpu=False,width=60,height=45,dpi=96,**kwargs)


def test_title_background_and_individual_slice_styles_are_measured(tmp_path):
    h=heat(row_split=['A']*2+['B']*2+['C']*2,row_title=['North','Centre','South'],
        row_title_gp={'fill':['#edf2f7','#fff1dc','#e7f4ea'],'border':'#40566a',
                      'col':['navy','brown','green'],'fontsize':[9,11,10],'lwd':1})
    h.save(tmp_path/'titles.svg')
    nodes=h._last_layout['title_nodes'];assert len(nodes)==3
    assert [n['color'] for n in nodes]==['#000080','#a52a2a','#008000']
    assert len({n['size'] for n in nodes})==3
    for n in nodes:
        x,y,right,bottom=envelope(n,h._appearance.font_family)
        assert 0<=x<right<=h._last_layout['full_w'] and 0<=y<bottom<=h._last_layout['full_h']
    svg=(tmp_path/'titles.svg').read_text()
    assert all(v in svg for v in ['#edf2f7','#fff1dc','#e7f4ea'])


def test_rich_title_uses_existing_native_textbox_in_all_formats(tmp_path):
    title=ts.gt_render(['TileSig',' · sensor response'],gp={'col':['navy','brown'],
        'fontface':['bold','italic'],'fontsize':[12,10]},background_gp={'fill':'#edf2f7','col':None},
        padding=3,text_space=0)
    h=heat(column_title=title)
    for fmt in ('svg','png','pdf'):
        path=tmp_path/('rich.'+fmt);h.save(path);assert path.stat().st_size>100
    texts=[n.text for n in ET.parse(tmp_path/'rich.svg').getroot().iter() if n.tag.endswith('text')]
    assert 'TileSig' in texts and ' · sensor response' in texts
    n=h._last_layout['title_nodes'][0]
    x,y,r,b=envelope(n,h._appearance.font_family)
    assert 0<=x<r<=h._last_layout['full_w'] and 0<=y<b<=h._last_layout['full_h']


def test_embedded_tree_branch_styles_and_merge_symbols_have_real_geometry(tmp_path):
    from scipy.cluster.hierarchy import linkage
    z=linkage(np.arange(12.).reshape(6,2),method='complete')
    h=heat(cluster_rows=z,row_dend_gp={'col':['#224466','#aa5500'],'lwd':[.5,1]},
        row_dend_node_gp={'pch':['circle','square'],'col':'#663399','fill':'white','size':2})
    h.save(tmp_path/'nodes.svg')
    root=ET.parse(tmp_path/'nodes.svg').getroot()
    branches=[n for n in root.iter() if n.tag.endswith('polyline') and n.attrib.get('data-merge')]
    assert len(branches)==5
    assert {n.attrib.get('stroke') for n in branches}=={'#224466','#aa5500'}
    markers=[n for n in root.iter() if n.attrib.get('data-dend-node')]
    assert len(markers)==5


def test_unequal_gaps_align_body_names_titles_annotations_and_slice_context(tmp_path):
    seen=[]
    points=ts.anno_points(np.arange(6),gp={'col':'#ab12cd'})
    h=heat(row_split=['A']*2+['B']*2+['C']*2,
        column_split=['X']*2+['Y']*2+['Z']*2,row_gap=[1,4],column_gap=[3,0],
        slice_fun=lambda ctx:seen.append((ctx.row_slice,ctx.column_slice,ctx.x,ctx.y,ctx.width,ctx.height)),
        left_annotation=ts.rowAnnotation(P=points),
        top_annotation=ts.HeatmapAnnotation(B=list('aabbcc')))
    for fmt in ('svg','png','pdf'):h.save(tmp_path/('unequal.'+fmt))
    l=h._last_layout;k=h.dpi/25.4
    for row in (0,1,2):
        contexts=[v for v in seen[:9] if v[0]==row]
        assert len(contexts)==3
        expected=l['heatmap_y']+row*2*l['cell_h']+sum([1,4][:row])*k
        assert contexts[0][3]==pytest.approx(expected)
    a,b,c=[v for v in seen[:9] if v[1]==0]
    assert b[3]-a[3]-a[5]==pytest.approx(k)
    assert c[3]-b[3]-b[5]==pytest.approx(4*k)
    names=l['row_name_nodes'];assert names[2]['y']-names[1]['y']==pytest.approx(l['cell_h']+k)
    assert names[4]['y']-names[3]['y']==pytest.approx(l['cell_h']+4*k)
    source=np.arange(36.).reshape(6,6)
    np.testing.assert_array_equal(h._matrix_sorted,source[np.ix_(ts.row_order(h),ts.column_order(h))])


@pytest.mark.parametrize('gap',[[1],[-1,2],[1,np.nan],[1,2,3]])
def test_gap_vectors_require_one_nonnegative_finite_value_per_boundary(gap):
    with pytest.raises(ValueError,match='gap'):
        heat(row_split=['A']*2+['B']*2+['C']*2,row_gap=gap)._compute_layout()


def test_subset_preserves_surviving_slice_styles_and_intervening_gap_distances():
    h=heat(row_split=['A']*2+['B']*2+['C']*2,row_title=['North','Centre','South'],
        row_title_gp={'col':['red','green','blue']},row_gap=[1,4])
    # Subsetting before the first export must bind the original groups too.
    sub=ts.subset_heatmap(h,rows=list('cdef'));sub._render_svg()
    assert [(n['text'],n['color']) for n in sub._last_layout['title_nodes']]==[('Centre','#008000'),('South','#0000ff')]
    assert sub._visual_options['row_gap_mm']==[4.]
    skip=ts.subset_heatmap(h,rows=list('abef'));skip._render_svg()
    assert skip._visual_options['row_gap_mm']==[5.]
    assert h._visual_options['row_gap_mm']==[1,4]


@pytest.mark.parametrize('axis,side',[('row','left'),('row','right'),('column','top'),('column','bottom')])
def test_large_tree_markers_are_in_canvas_and_standalone_component(axis,side,tmp_path):
    from scipy.cluster.hierarchy import linkage
    z=linkage(np.arange(12.).reshape(6,2))
    options={('cluster_rows' if axis=='row' else 'cluster_columns'):z,
        axis+'_dend_side':side,axis+'_dend_node_gp':{'size':10,'lwd':2}}
    h=heat(**options);h.save(tmp_path/'large.svg')
    l=h._last_layout
    nodes=[n for n in ET.parse(tmp_path/'large.svg').getroot().iter() if n.tag.endswith('circle')]
    assert len(nodes)==5
    for n in nodes:
        x,y,r=map(float,[n.attrib['cx'],n.attrib['cy'],n.attrib['r']])
        assert x-r>=0 and y-r>=0 and x+r<=l['full_w'] and y+r<=l['full_h']
    ts.draw_component(h,axis+'_dend',tmp_path/'component.svg')

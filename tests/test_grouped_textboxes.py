import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


@pytest.mark.parametrize('side',['left','right'])
def test_grouped_textbox_tracks_follow_ids_and_wrap_native_exports(tmp_path,side):
    groups=pd.Series(['A']*4+['B']*4,index=list('abcdefgh'))
    texts={'A':'ALPHA pathway with several words to wrap','B':pd.DataFrame({'text':['BETA','response'], 'col':['#123456','#654321'],'fontface':['bold','italic']})}
    ann=ts.anno_textbox(groups,texts,side=side,max_width=24,word_wrap=True,background_gp={'fill':'#eeeeee','col':'#888888'})
    matrix=pd.DataFrame(np.arange(24).reshape(8,3),index=groups.index)
    ht=ts.Heatmap(matrix,annotations=[ann],row_order=list(range(7,-1,-1)),output_width=250,aspect_ratio=1.7,dpi=96,z_score=False,show_rownames=False)
    path=tmp_path/f'grouped-{side}.svg';ht.save(path)
    root=ET.parse(path).getroot();nodes=[e for e in root.iter() if e.tag.endswith('text')]
    alpha=next(e for e in nodes if e.text=='ALPHA');beta=next(e for e in nodes if e.text=='BETA')
    assert float(beta.attrib['y'])<float(alpha.attrib['y'])
    assert beta.attrib['fill']=='#123456' and beta.attrib['font-weight']=='bold'
    assert any(e.text=='response' and e.attrib.get('font-style')=='italic' for e in nodes)
    assert sum(e.tag.endswith('polygon') for e in root.iter())>=2
    ht.save(tmp_path/f'grouped-{side}.png');ht.save(tmp_path/f'grouped-{side}.pdf')
    pd.testing.assert_series_equal(groups,pd.Series(['A']*4+['B']*4,index=list('abcdefgh')))


def test_grouped_textboxes_split_disjoint_runs_and_support_zero_based_index_groups(tmp_path):
    ann=ts.anno_textbox({'A':[0,1,4,5],'B':[2,3]}, {'A':'ALPHA','B':'BETA'},n=6,by='anno_block',max_width=30)
    ht=ts.Heatmap(np.arange(18).reshape(6,3),right_annotation=ann,output_width=200,dpi=96,z_score=False,show_rownames=False)
    path=tmp_path/'runs.svg';ht.save(path)
    text=[e.text for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')]
    assert text.count('ALPHA')==2 and text.count('BETA')==1
    with pytest.raises(ValueError,match='overlap'):ts.anno_textbox({'A':[0,1],'B':[1,2]}, {'A':'A','B':'B'},n=3)
    with pytest.raises(ValueError,match='row'):ts.anno_textbox(['A'],{'A':'A'},which='column')


def test_original_single_argument_textbox_annotation_is_retained():
    ann=ts.anno_textbox(['one\ntwo','three'],side='left')
    assert isinstance(ann,ts.TextboxAnnotation)


def test_grouped_textboxes_respect_slice_gaps_and_limit_fragmentation(tmp_path):
    ann=ts.anno_textbox(['A']*6,{'A':'ONE'},max_width=20)
    ht=ts.Heatmap(np.arange(18).reshape(6,3),row_split=['first']*3+['second']*3,
                  cluster_rows=False,right_annotation=ann,dpi=96,output_width=240,z_score=False)
    path=tmp_path/'slices.svg';ht.save(path)
    root=ET.parse(path).getroot();polygons=[e for e in root.iter() if e.tag.endswith('polygon')]
    assert len(polygons)==2
    ranges=[]
    for node in polygons:
        pts=np.array([[float(v) for v in pair.split(',')] for pair in node.attrib['points'].split()])
        ranges.append(sorted([pts[0,1],pts[-1,1]]))
    assert ranges[1][0]-ranges[0][1]>=ht.row_gap_pixels-.01
    repeated=ts.anno_textbox(['A','B']*3,{'A':'A','B':'B'},max_groups=2)
    failing=ts.Heatmap(np.arange(18).reshape(6,3),right_annotation=repeated,dpi=96,z_score=False)
    with pytest.raises(ValueError,match='displayed text runs'):failing.save(tmp_path/'budget.svg')


def test_grouped_textboxes_use_owner_font_without_mutating_caller(tmp_path):
    ann=ts.anno_textbox(['A']*3,{'A':'SERIF'},max_width=20)
    ht=ts.Heatmap(np.arange(9).reshape(3,3),right_annotation=ann,dpi=96,z_score=False,font_family='DejaVu Serif')
    ht.save(tmp_path/'serif.pdf');ht.save(tmp_path/'serif.png')
    assert ann.boxes['A'].font_family=='DejaVu Sans'
    mismatch=ts.anno_textbox(['A']*3,{'A':'SANS'},gp={'fontfamily':'DejaVu Sans'})
    with pytest.raises(ValueError,match='must match'):
        ts.Heatmap(np.arange(9).reshape(3,3),right_annotation=mismatch,font_family='DejaVu Serif').save(tmp_path/'mismatch.svg')


def test_block_textbox_at_slice_edge_stays_inside_canvas_with_explicit_warning(tmp_path):
    ann=ts.anno_textbox(['A']+['B']*19,{'A':'\n'.join(['ALPHA']*8),'B':'BETA'},by='anno_block',max_width=20)
    ht=ts.Heatmap(np.arange(40).reshape(20,2),right_annotation=ann,row_cluster=False,col_cluster=False,
                  output_width=400,aspect_ratio=1.5,dpi=96,z_score=False,show_rownames=False,show_colnames=False)
    path=tmp_path/'block-edge.svg'
    with pytest.warns(UserWarning,match='group height'):ht.save(path)
    text=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text') and e.text=='ALPHA']
    assert len(text)==8 and min(float(e.attrib['y']) for e in text)>0
    assert max(float(e.attrib['y']) for e in text)<ht._last_layout['full_h']


def test_individual_group_box_taller_than_slice_fails_before_clipping(tmp_path):
    ann=ts.anno_textbox(['A']*4,{'A':'\n'.join(['TOO TALL']*30)},max_width=20)
    ht=ts.Heatmap(np.arange(8).reshape(4,2),right_annotation=ann,output_width=200,aspect_ratio=.5,dpi=96,z_score=False)
    with pytest.raises(ValueError,match='taller than.*slice'):ht.save(tmp_path/'oversized.svg')

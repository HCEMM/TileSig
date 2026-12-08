"""Visible geometry for signed value labels and physically sized slice summaries."""
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts
from tilesig.decorations import components
from tilesig.name_layout import envelope


@pytest.mark.parametrize('side', ['top', 'bottom', 'left', 'right'])
@pytest.mark.parametrize('reverse', [False, True])
def test_automatic_signed_bar_numbers_stay_inside_their_band(tmp_path, side, reverse):
    row = side in ('left', 'right')
    track = ts.anno_barplot([-.8, -.1, .1, .8], side=side, ylim=(-1, 1),
        add_numbers=True, numbers_format='.1f', numbers_gp={'fontsize': 9, 'col': '#6a1b9a'},
        numbers_rot=30, axis=False, axis_param={'direction': 'reverse' if reverse else 'normal'})
    collection = ts.rowAnnotation(Offset=track, annotation_width=22) if row else ts.columnAnnotation(Offset=track, annotation_height=22)
    h = ts.Heatmap(np.arange(16.).reshape(4, 4), **{side+'_annotation': collection},
        z_score=False, row_cluster=False, col_cluster=False, use_gpu=False, dpi=150,
        show_heatmap_legend=False)
    path=tmp_path/'signed.svg';h.save(path)
    x,y,w,height=components(h)[side+'_annotation:Offset'];seen=[]
    for e in ET.parse(path).getroot().iter():
        if not e.tag.endswith('text') or e.get('fill')!='#6a1b9a':continue
        node=dict(text=e.text,x=float(e.get('x')),y=float(e.get('y')),size=float(e.get('font-size')),
            anchor=e.get('text-anchor'),rotation=-30,family=e.get('font-family',h._appearance.font_family))
        a,b,c,d=envelope(node,h._appearance.font_family)
        assert x-1<=a and c<=x+w+1 if row else y-1<=b and d<=y+height+1
        # Raster bar depth rounds to whole pixels; component sizes remain physical.
        seen.append(e.text)
    assert seen==['-0.8','-0.1','0.1','0.8']


@pytest.mark.parametrize('side', ['top', 'bottom', 'left', 'right'])
@pytest.mark.parametrize('categorical', [False, True])
def test_slice_summary_has_one_frame_matching_its_collection_size(tmp_path, side, categorical):
    row=side in ('left','right')
    values=['A','A','B','A','B','B'] if categorical else [0.,1.,2.,4.,5.,6.]
    frame=pd.DataFrame([values]) if row else pd.DataFrame({'value':values})
    summary=ts.anno_summary(mode='slice',which='row' if row else 'column',axis=False,border=True)
    collection=ts.rowAnnotation(Summary=summary,annotation_width=12,show_annotation_name=False) if row else ts.columnAnnotation(Summary=summary,annotation_height=12,show_annotation_name=False)
    h=ts.Heatmap(frame,**{side+'_annotation':collection},
        **{'column_split' if row else 'row_split':['a']*3+['b']*3},
        col={'A':'#245a81','B':'#b87932'} if categorical else None,
        z_score=False,row_cluster=False,col_cluster=False,use_gpu=False,dpi=150,
        show_heatmap_legend=False,cluster_border_width=0,show_rownames=False,show_colnames=False)
    path=tmp_path/'summary.svg';h.save(path)
    x,y,w,height=components(h)[side+'_annotation:Summary'];frames=[]
    for e in ET.parse(path).getroot().iter():
        if not e.tag.endswith('rect') or e.get('fill')!='none' or e.get('stroke','none')=='none':continue
        bx,by,bw,bh=[float(e.get(k)) for k in ['x','y','width','height']]
        if bx<=x+w/2<=bx+bw and by<=y+height/2<=by+bh:frames.append((bx,by,bw,bh))
    assert len(frames)==1,frames
    assert frames[0]==pytest.approx((x,y,w,height),abs=1)


def test_automatic_number_too_wide_for_band_requires_more_space(tmp_path):
    track=ts.anno_barplot([.8],add_numbers=True,numbers_gp={'fontsize':14},numbers_format=lambda v:'long value label')
    h=ts.Heatmap([[1.]],right_annotation=ts.rowAnnotation(Offset=track,annotation_width=3),
        row_cluster=False,col_cluster=False,z_score=False,use_gpu=False)
    with pytest.raises(ValueError,match='number.*fit|number.*band'):
        h.save(tmp_path/'too-narrow.svg')

"""Opt-in collection name alignment, measured on native exported geometry."""
import copy
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts
from tilesig.annotation_names import name_extent, name_geometry, name_style
from tilesig.style import text_width


def collection(side, name_side, align=None, **options):
    row=side in ('left','right')
    args=dict(which='row' if row else 'column',side=side,show_legend=False,
              annotation_name_side=name_side,annotation_name_rot=0,
              First=ts.anno_points([0.,1.],side=side,axis=False),
              Second=ts.anno_points([0.,1.],side=side,axis=True,
                  axis_param={'side':name_side['Second'] if isinstance(name_side,dict) else name_side,'at':[0,1],
                              'labels':['WIDE AXIS LABEL','MAX']}))
    if align is not None:args['annotation_name_align']=align
    return ts.HeatmapAnnotation(**args,**options)


def render(tmp_path, ann, side, suffix=''):
    ht=ts.Heatmap(pd.DataFrame(np.arange(4.).reshape(2,2)),
                  **{side+'_annotation':ann},dpi=96,z_score=False,
                  row_cluster=False,col_cluster=False,show_rownames=False,
                  show_colnames=False,show_heatmap_legend=False)
    path=tmp_path/f'names-{side}-{suffix}.svg';ht.save(path)
    root=ET.parse(path).getroot()
    texts={e.text:e for e in root.iter() if e.tag.endswith('text')}
    return ht,texts,root


@pytest.mark.parametrize('side,name_side',[(s,n) for s in ('top','bottom') for n in ('left','right')]+[(s,n) for s in ('left','right') for n in ('top','bottom')])
def test_collection_alignment_moves_names_to_shared_axis_safe_offset(tmp_path,side,name_side):
    ht,texts,root=render(tmp_path,collection(side,name_side,True),side)
    coord='y' if side in ('left','right') else 'x'
    assert float(texts['First'].attrib[coord])==pytest.approx(float(texts['Second'].attrib[coord]))
    # The same effective distance must be used in layout reservation.
    a,b=ht.all_annotations
    expected=ht._appearance.mm(1)+b.axis_padding(ht)[name_side]
    for track in (a,b):
        size,_,bold=name_style(track,ht)
        projection=size if coord=='y' else text_width(track.label,size,bold,family=ht._appearance.font_family)
        assert name_extent(track,ht)==pytest.approx(expected+projection+size*.5)
    w,h=map(float,root.attrib['viewBox'].split()[2:])
    for text in (texts['First'],texts['Second']):
        assert 0<float(text.attrib['x'])<w and 0<float(text.attrib['y'])<h


@pytest.mark.parametrize('side,name_side',[('top','right'),('left','bottom')])
def test_omitted_and_false_retain_existing_individual_offsets(tmp_path,side,name_side):
    _,old,_=render(tmp_path,collection(side,name_side),side,'old')
    _,false,_=render(tmp_path,collection(side,name_side,False),side,'false')
    coord='y' if side=='left' else 'x'
    assert old['First'].attrib[coord]==false['First'].attrib[coord]
    assert old['Second'].attrib[coord]==false['Second'].attrib[coord]
    assert old['First'].attrib[coord]!=old['Second'].attrib[coord]


def test_hidden_and_simple_tracks_do_not_participate(tmp_path):
    ann=collection('top','right',True,show_annotation_name={'Second':False})
    # A simple multi-band annotation is outside R's non-anno_simple group.
    simple=ts.HeatmapAnnotation(df=pd.DataFrame({'A':['x','y'],'B':['z','w']}),annotation_name_align=True)
    ann.extend(simple)
    ht,texts,_=render(tmp_path,ann,'top')
    assert 'Second' not in texts
    first=ht.all_annotations[0]
    assert name_geometry(first,ht,0,100,0,10,False)[0]==pytest.approx(100+ht._appearance.mm(1))


@pytest.mark.parametrize('side,name_side',[('top','right'),('left','bottom')])
def test_nested_simple_bands_keep_individual_offsets_in_aligned_collection(tmp_path,side,name_side):
    nested=ts.SimpleAnnotation(df=pd.DataFrame({'BandA':['x','y'],'BandB':['z','w']}))
    ann=collection(side,name_side,True,Nested=nested,gap=3)
    ht,texts,_=render(tmp_path,ann,side,'nested')
    coord='y' if side=='left' else 'x'
    assert texts['First'].attrib[coord]==texts['Second'].attrib[coord]
    assert texts['BandA'].attrib[coord]==texts['BandB'].attrib[coord]
    assert float(texts['BandA'].attrib[coord])<float(texts['First'].attrib[coord])
    for fmt in ('png','pdf'):
        path=tmp_path/f'nested-{side}.{fmt}';ht.save(path)
        assert path.stat().st_size>100


def test_empty_label_does_not_contribute_axis_padding(tmp_path):
    ann=collection('top','right',True,annotation_label={'Second':''})
    ht,_,_=render(tmp_path,ann,'top','empty')
    assert name_geometry(ht.all_annotations[0],ht,0,100,0,10,False)[0]==pytest.approx(100+ht._appearance.mm(1))


def test_copies_subsets_and_composed_exports_keep_alignment(tmp_path):
    ann=collection('top','right',True)
    for i,obj in enumerate((copy.deepcopy(ann),ts.subset_annotation(ann,items=[1,0]))):
        ht,texts,_=render(tmp_path,obj,'top',str(i))
        assert texts['First'].attrib['x']==texts['Second'].attrib['x']
        (ht+ht).save(tmp_path/f'composed-{i}.pdf')
        assert (tmp_path/f'composed-{i}.pdf').stat().st_size>100
    # A subset recomputes from its retained members instead of stale references.
    only=ts.subset_annotation(ann,tracks=['First'])
    ht,_,_=render(tmp_path,only,'top','one')
    assert name_geometry(ht.all_annotations[0],ht,0,100,0,10,False)[0]==pytest.approx(100+ht._appearance.mm(1))


def test_alignment_collection_scope_and_side_groups(tmp_path):
    first=collection('top','right',True)
    independent=ts.HeatmapAnnotation(Third=ts.anno_points([0.,1.]),annotation_name_align=True)
    first.extend(independent)
    ht,texts,_=render(tmp_path,first,'top')
    assert texts['First'].attrib['x']==texts['Second'].attrib['x']
    assert float(texts['Third'].attrib['x'])<float(texts['First'].attrib['x'])
    mixed=collection('top',{'First':'left','Second':'right'},True)
    ht,_,_=render(tmp_path,mixed,'top','mixed')
    assert name_geometry(ht.all_annotations[0],ht,0,100,0,10,False)[0]==pytest.approx(-ht._appearance.mm(1))


@pytest.mark.parametrize('invalid',[1,'yes',[],None])
def test_alignment_requires_boolean(invalid):
    with pytest.raises(TypeError,match='annotation_name_align'):
        ts.HeatmapAnnotation(A=[1,2],annotation_name_align=invalid)

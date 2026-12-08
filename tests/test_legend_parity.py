import xml.etree.ElementTree as ET
import numpy as np
import pytest
import tilesig as ts


def texts(path):return [e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')]


def test_legend_graphical_parameters_are_drawn_and_recycled(tmp_path):
    lg=ts.Legend(labels=['Árvíz','Tűrő'],colors=['red','blue'],title='Gének',
                 labels_gp={'col':['#123456','#654321'],'fontsize':[8,14],'fontface':['italic','plain']},
                 title_gp={'col':'#228833','fontsize':16,'fontface':'plain'},title_position='topcenter')
    p=tmp_path/'style.svg';lg.save(p,dpi=96);t={e.text:e for e in texts(p)}
    assert t['Árvíz'].attrib['fill']=='#123456' and t['Tűrő'].attrib['fill']=='#654321'
    assert t['Árvíz'].attrib.get('font-style')=='italic'
    assert float(t['Tűrő'].attrib['font-size'])>float(t['Árvíz'].attrib['font-size'])
    assert t['Gének'].attrib['fill']=='#228833' and t['Gének'].attrib['font-weight']=='normal'


@pytest.mark.parametrize('direction',['horizontal','vertical'])
def test_continuous_labels_ticks_and_title_are_inside_measured_scene(tmp_path,direction):
    lg=ts.Legend(col_fun=ts.colorRamp2([-2,0,8],['blue','white','red']),at=[-2,0,.1,8],
                 labels=['LOW őű','zero','near zero','HIGH'],direction=direction,title='Measured',labels_rot=30)
    p=tmp_path/f'{direction}.svg';lg.save(p,dpi=96)
    assert {'LOW őű','zero','near zero','HIGH','Measured'}<={e.text for e in texts(p)}
    assert lg.measure(dpi=96,unit='mm')[0]>0
    root=ET.parse(p).getroot();marks=[e for e in root.iter() if e.tag.endswith('rect') and e.get('fill')=='#e6e6e6']
    assert len(marks)==4
    for fmt in ('png','pdf'):lg.save(tmp_path/f'{direction}.{fmt}',dpi=96)


def test_packed_legends_wrap_to_bounds_and_do_not_drop_categories(tmp_path):
    legends=[ts.Legend(labels=[f'category {i}'],colors=['red'],title=f'Legend {i}') for i in range(8)]
    packed=ts.packLegend(*legends,max_height=45,max_width=150,gap=3)
    p=tmp_path/'wrapped.svg';packed.save(p,dpi=96)
    assert {f'category {i}' for i in range(8)}<={e.text for e in texts(p)}
    w,h=packed.measure(dpi=96)
    assert w<=150 and h<=45
    with pytest.raises(ValueError,match='fit|size|bound'):ts.packLegend(*legends,max_width=5,max_height=5).save(tmp_path/'too-small.png',dpi=96)


def test_categorical_mapping_and_mapping_legend_preserve_levels_missing_and_units(tmp_path):
    mapping=ts.ColorMapping(colors={'B':'blue','A':'red'},name='Class',na_col='#bebebe')
    np.testing.assert_array_equal(mapping(['A',None,'B'],bytes=True),[[255,0,0],[190,190,190],[0,0,255]])
    assert list(mapping.levels)==['B','A']
    lg=ts.color_mapping_legend(mapping,at=['A','B'],labels=['First','Second'])
    lg.save(tmp_path/'mapping.svg',dpi=96)
    assert {'Class','First','Second'}<={e.text for e in texts(tmp_path/'mapping.svg')}
    with pytest.raises(ValueError,match='level'):mapping(['unknown'])


def test_invalid_legend_geometry_rejected_before_drawing(tmp_path):
    for kwargs in ({'legend_height':float('nan')},{'ncol':1.5},{'labels_gp':{'unknown':2}}):
        with pytest.raises((ValueError,TypeError)):ts.Legend(labels=['A'],colors=['red'],**kwargs).save(tmp_path/'bad.svg')
    with pytest.raises(ValueError,match='break|range|scale'):
        ts.Legend(col_fun=ts.colorRamp2([0,1],['white','red']),at=[0,2]).save(tmp_path/'outside.svg')


@pytest.mark.parametrize('side',['left','right','top','bottom'])
def test_heatmap_legend_sides_parameters_and_custom_annotation_legends(tmp_path,side):
    import pandas as pd
    ha=ts.HeatmapAnnotation(Group=['A','B','A'],col={'Group':{'A':'red','B':'blue'}},
                            annotation_legend_param={'Group':{'title':'Classes','labels':['First','Second'],'ncol':2}})
    ht=ts.Heatmap(pd.DataFrame(np.arange(9).reshape(3,3)),top_annotation=ha,dpi=96,z_score=False,
                  heatmap_legend_side=side,annotation_legend_side=side,
                  heatmap_legend_param={'at':[0,4,8],'labels':['low','middle','high'],'title':'Custom scale','title_position':'topcenter'})
    p=tmp_path/f'{side}.svg';ht.save(p)
    assert {'Custom scale','low','middle','high','Classes','First','Second'}<={e.text for e in texts(p)}
    l=ht._last_layout;scenes=l['legend_scenes'];assert len(scenes)==1
    scene=scenes[0];x,y,w,h=scene['box']
    if side=='right':assert x>=l['heatmap_x']+l['heatmap_w']
    if side=='left':assert x+w<=l['heatmap_x']
    if side=='top':assert y+h<=l['heatmap_y']
    if side=='bottom':assert y>=l['heatmap_y']+l['heatmap_h']
    assert ts.heatmap_legend_size(ht)['width_mm']>0
    for fmt in ('png','pdf'):ht.save(tmp_path/f'{side}.{fmt}')


def test_large_categorical_heatmap_legends_wrap_and_hiding_is_independent(tmp_path):
    import pandas as pd
    values=[f'Category {i}' for i in range(120)]
    ht=ts.Heatmap(pd.DataFrame(np.array(values).reshape(12,10)),dpi=96,legend_max_height_mm=70,
                  show_rownames=False,show_colnames=False)
    p=tmp_path/'many.svg';ht.save(p)
    assert set(values)<={e.text for e in texts(p)}
    assert ht._last_layout['legend_scenes'][0]['box'][3]/96*25.4<=70
    with pytest.raises(ValueError,match='fit|bound|size'):
        ts.Heatmap(pd.DataFrame(np.array(values).reshape(12,10)),dpi=96,legend_max_height_mm=5,legend_max_width_mm=5).save(tmp_path/'tiny.svg')


def test_heatmap_and_annotation_visibility_and_sizes_are_independent(tmp_path):
    ha=ts.HeatmapAnnotation(Visible=['A','B'],Hidden=['C','D'],show_legend={'Visible':True,'Hidden':False},
                            annotation_legend_param={'Visible':{'title':'VISIBLE'},'Hidden':{'title':'HIDDEN'}})
    ht=ts.Heatmap([[1.,2.]],top_annotation=ha,show_heatmap_legend=False,dpi=96,z_score=False)
    path=tmp_path/'hidden.svg';ht.save(path);strings={e.text for e in texts(path)}
    assert 'VISIBLE' in strings and 'HIDDEN' not in strings and 'matrix' not in strings
    assert ts.heatmap_legend_size(ht)=={'width_mm':0.,'height_mm':0.}
    assert ts.annotation_legend_size(ht)['height_mm']>0


def test_legend_body_size_and_reordered_mapping_do_not_change_scale():
    mapping=ts.colorRamp2([0,2,10],['blue','white','red'])
    before=mapping(np.array([0,1,2,7,10]),bytes=True).copy()
    lg=ts.color_mapping_legend(mapping,at=[0,2,10],labels=['low','middle','high'],title='Title',break_dist=[1,1])
    assert ts.legend_body_size(lg)[1]<lg.measure()[1]
    np.testing.assert_array_equal(before,mapping([0,1,2,7,10],bytes=True))
    assert isinstance(ts.draw(lg),str)


def test_continuous_mapping_copies_do_not_share_mutable_arrays():
    original=ts.colorRamp2([0,1],['white','red'])
    copied=ts.ColorMapping(col_fun=original,name='Copy')
    copied.breaks[0]=-1
    assert original.breaks[0]==0


def test_marker_background_false_border_and_large_symbols_are_measured(tmp_path):
    lg=ts.Legend(labels=['POINT'],colors=['red'],type='points',pch=21,size=12,border=False,background='#123456')
    p=tmp_path/'point.svg';lg.save(p,dpi=96)
    nodes=ET.parse(p).getroot()
    assert any(e.tag.endswith('rect') and e.attrib.get('fill')=='#123456' for e in nodes.iter())
    assert lg.measure(dpi=96)[1]>=12


def test_mapping_wrapper_na_override_and_categorical_default():
    original=ts.colorRamp2([0,1],['white','red'])
    copied=ts.ColorMapping(col_fun=original,na_col='#123456')
    np.testing.assert_array_equal(copied([np.nan],bytes=True),[[18,52,86]])
    np.testing.assert_array_equal(ts.ColorMapping(colors={'A':'red'})([None],bytes=True),[[255,255,255]])


@pytest.mark.parametrize('categorical',[True,False])
def test_explicit_missing_key_is_rendered_for_both_mapping_types(tmp_path,categorical):
    mapping=ts.ColorMapping(colors={'A':'red','B':'blue'},na_col='#123456') if categorical else ts.ColorMapping([0,1],['white','red'],na_col='#123456')
    lg=ts.color_mapping_legend(mapping,show_na=True,na_label='Missing őű')
    p=tmp_path/f'na-{categorical}.svg';lg.save(p,dpi=96)
    assert 'Missing őű' in {e.text for e in texts(p)}
    assert any(e.attrib.get('fill')=='#123456' for e in ET.parse(p).getroot().iter())


def test_rgb_interpolation_matches_r_linear_light_and_srgb_keeps_channel_mode():
    # Stored direct circlize reference: black->white at0,.25,.5,.75,1.
    ramp=ts.colorRamp2([0,1],['black','white'],space='RGB')
    np.testing.assert_allclose(ramp([0,.25,.5,.75,1],bytes=True)[:,0],[0,137,188,225,255],atol=1)
    np.testing.assert_allclose(ts.colorRamp2([0,1],['black','white'],space='sRGB')([.5],bytes=True),[[128,128,128]],atol=1)


def test_mapping_colors_match_stored_r_fixtures():
    from pathlib import Path
    import pandas as pd
    fixture=pd.read_csv(Path(__file__).resolve().parents[1]/'validation/p02/r-colors.tsv',sep='\t',dtype={'value':str})
    from matplotlib.colors import to_rgb
    for mode in ('LAB','RGB','sRGB','categorical'):
        part=fixture[fixture['case']==mode]
        if mode=='categorical':
            fun=ts.ColorMapping(colors={'B':'blue','A':'red'});values=part.value.where(part.value.notna(),None).tolist()
        else:
            fun=ts.colorRamp2([-2,0,8],['blue','#EEEEEE','red'],space=mode) if mode=='LAB' else ts.colorRamp2([0,1],['black','white'],space=mode)
            values=part.value.astype(float).to_numpy()
        expected=np.rint(np.array([to_rgb(c) for c in part.color])*255)
        np.testing.assert_allclose(fun(values,bytes=True),expected,atol=2 if mode=='LAB' else 1)


def test_rendered_text_envelopes_stay_inside_standalone_canvas(tmp_path):
    import math
    from PIL import ImageFont
    from tilesig.style import font_path
    examples=[ts.Legend(labels=['Long őű category','Short'],colors=['red','blue'],labels_rot=45,title='Wide title '*5,title_position='topcenter'),
              ts.Legend(col_fun=ts.colorRamp2([0,1],['white','red']),at=[0,.001,.5,1],labels=['LOW','close to low','middle','HIGH'],title='Vertical'),
              ts.Legend(labels=['One\ntwo','Three'],colors=['red','blue'],labels_gp={'fontface':'italic'},title='Rotated',title_position='leftcenter-rot')]
    for i,lg in enumerate(examples):
        p=tmp_path/f'fit-{i}.svg';lg.save(p,dpi=96);root=ET.parse(p).getroot();w,h=map(float,root.attrib['viewBox'].split()[2:])
        for e in texts(p):
            a=e.attrib;size=float(a['font-size']);font=ImageFont.truetype(font_path(a.get('font-weight')=='bold',root.attrib['font-family'],a.get('font-style')=='italic'),max(1,round(size)))
            box=font.getbbox(e.text or '',anchor={'start':'l','middle':'m','end':'r'}[a['text-anchor']]+'m')
            theta=math.radians(float(a.get('transform','rotate(0,').split('(')[1].split(',')[0]))
            corners=np.array([[box[0],box[1]],[box[0],box[3]],[box[2],box[1]],[box[2],box[3]]])@np.array([[math.cos(theta),math.sin(theta)],[-math.sin(theta),math.cos(theta)]])
            corners+=[float(a['x']),float(a['y'])]
            assert corners[:,0].min()>=-1 and corners[:,0].max()<=w+1
            assert corners[:,1].min()>=-1 and corners[:,1].max()<=h+1


def test_different_heatmap_legend_sides_have_disjoint_component_boxes(tmp_path):
    ha=ts.HeatmapAnnotation(Group=list('AABB'),Score=[0,1,2,3])
    for side in ('top','bottom'):
        ht=ts.Heatmap(np.arange(16).reshape(4,4),top_annotation=ha,heatmap_legend_side='left',annotation_legend_side=side,dpi=96,z_score=False)
        ht.save(tmp_path/f'mixed-{side}.svg');l=ht._last_layout
        a,b=[s['box'] for s in l['legend_scenes']]
        assert min(a[0]+a[2],b[0]+b[2])<=max(a[0],b[0]) or min(a[1]+a[3],b[1]+b[3])<=max(a[1],b[1])
        assert all(x>=0 and y>=0 and x+w<=l['full_w'] and y+h<=l['full_h'] for x,y,w,h in (a,b))


def test_r_style_mapping_wrapper_default_na_and_legacy_ramp_na_are_separate():
    ramp=ts.colorRamp2([0,1],['white','red'])
    np.testing.assert_array_equal(ts.ColorMapping(col_fun=ramp)([np.nan],bytes=True),[[255,255,255]])
    np.testing.assert_array_equal(ramp([np.nan],bytes=True),[[128,128,128]])


def test_same_named_annotations_keep_their_own_legend_settings():
    top=ts.HeatmapAnnotation(Group=['A','B'],annotation_legend_param={'Group':{'title':'TOP legend'}})
    left=ts.rowAnnotation(Group=['C','D'],annotation_legend_param={'Group':{'title':'ROW legend'}})
    ht=ts.Heatmap([[1.,2.],[3.,4.]],top_annotation=top,left_annotation=left,dpi=96,z_score=False,row_cluster=False,col_cluster=False)
    ht._compute_layout()
    assert [lg.title for kind,lg,_ in ht._last_layout['legend_objects'] if kind=='annotation']==['TOP legend','ROW legend']


@pytest.mark.parametrize('by_row',[False,True])
def test_adaptive_rows_find_feasible_nonmonotone_width(by_row):
    labels=['s']*8;labels[4]=labels[6]='LONG CATEGORY '*4
    lg=ts.Legend(labels=labels,colors=['red']*8,by_row=by_row)
    # Derive tight bounds from an actually feasible layout at this font/DPI.
    fixed=ts.Legend(labels=labels,colors=['red']*8,by_row=by_row,nrow=4)
    w,h=fixed.measure(dpi=96)
    packed=ts.packLegend(lg,max_width=w+.1,max_height=h+4.1)
    pw,ph=packed.measure(dpi=96,padding_mm=0)
    assert pw<=w+.1 and ph<=h+4.1


@pytest.mark.parametrize('kind',['lines','boxplot'])
def test_symbol_strokes_use_legend_col_and_linewidth(tmp_path,kind):
    path=tmp_path/f'{kind}.svg'
    ts.Legend(labels=['A'],type=kind,legend_gp={'fill':'red','col':'blue','lwd':5}).save(path,dpi=96)
    primitives=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('line') or e.attrib.get('stroke')=='#0000ff']
    assert primitives and all(e.attrib.get('stroke')=='#0000ff' for e in primitives)
    assert all(float(e.attrib.get('stroke-width','0'))==pytest.approx(5*96/72) for e in primitives)


@pytest.mark.parametrize('kind',['grid','lines','boxplot'])
def test_thick_key_strokes_fit_measured_canvas(tmp_path,kind):
    path=tmp_path/f'thick-{kind}.svg'
    ts.Legend(labels=['A'],type=kind,legend_gp={'fill':'red','col':'blue','lwd':30}).save(path,dpi=96)
    root=ET.parse(path).getroot();w,h=map(float,root.attrib['viewBox'].split()[2:])
    for e in root.iter():
        a=e.attrib
        if a.get('stroke')!='#0000ff':continue
        half=float(a['stroke-width'])/2
        if e.tag.endswith('rect'):x0,y0=float(a['x']),float(a['y']);x1,y1=x0+float(a['width']),y0+float(a['height'])
        else:x0,x1=sorted([float(a['x1']),float(a['x2'])]);y0,y1=sorted([float(a['y1']),float(a['y2'])])
        assert x0-half>=0 and y0-half>=0 and x1+half<=w and y1+half<=h


def test_p02_reference_packet_has_consistent_native_export_dimensions():
    import json,re
    from pathlib import Path
    from PIL import Image
    import pandas as pd
    folder=Path(__file__).resolve().parents[1]/'validation/p02'
    records=json.loads((folder/'python-measurements.json').read_text())
    reference=pd.read_csv(folder/'r-measurements.tsv',sep='\t')
    assert len(records)==15 and len(reference)==30
    for record in records:
        name=record['case'];dpi=record['dpi'];stem=folder/f'{name}-{dpi}'
        svg=ET.parse(stem.with_suffix('.svg')).getroot()
        width,height=map(float,svg.attrib['viewBox'].split()[2:])
        # Independent save adds 2mm on each side and rounds the pixel canvas up.
        np.testing.assert_allclose([width,height],[(record['width_mm']+4)*dpi/25.4,(record['height_mm']+4)*dpi/25.4],atol=1)
        with Image.open(stem.with_suffix('.png')) as image:
            assert image.size==(width,height) and image.info['dpi'][0]==pytest.approx(dpi,abs=.1)
        assert float(svg.attrib['width'].removesuffix('mm'))==pytest.approx(width*25.4/dpi,abs=.001)
        box=re.search(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]',stem.with_suffix('.pdf').read_bytes())
        assert box
        np.testing.assert_allclose([float(box[1]),float(box[2])],[width*72/dpi,height*72/dpi],atol=.001)
        for fmt in ('png','pdf'):assert (folder/f'r-{name}-{dpi}.{fmt}').is_file()

import numpy as np
import pandas as pd
import pytest
import xml.etree.ElementTree as ET
from PIL import Image
import tilesig as ts


def test_density_heatmap_annotation_is_a_real_bounded_raster(tmp_path):
    ann=ts.anno_density([[-1.,0.,1.],[0.,.1,.2],[2.,3.,4.]],type='heatmap',
                        heatmap_colors=['white','red'],max_density=2,axis=False,border=False,height=70)
    ht=ts.Heatmap(pd.DataFrame([[1.,2.,3.]]),top_annotation=ann,dpi=96,z_score=False)
    for ext in ('svg','png','pdf'):ht.save(tmp_path/f'density.{ext}')
    im=np.asarray(Image.open(tmp_path/'density.png').convert('RGB'));l=ht._last_layout
    panel=im[int(l['heatmap_y']-ht.row_gap_pixels-65):int(l['heatmap_y']-ht.row_gap_pixels-5),int(l['heatmap_x']):int(l['heatmap_x']+l['heatmap_w'])]
    assert panel.size and np.any((panel[:,:,0]>240)&(panel[:,:,1]<240)&(panel[:,:,2]<240))
    root=ET.parse(tmp_path/'density.svg').getroot()
    assert len([e for e in root.iter() if e.tag.endswith('image')]) == 1


def test_joyplot_scale_and_transparency_control_real_polygon_geometry(tmp_path):
    widths=[]
    for scale in (.5,2):
        ann=ts.anno_joyplot([[-1.,0.,1.],[-.5,0.,.5],[2.,3.,4.]],scale=scale,transparency=.3,axis=False,border=False,height=80)
        ht=ts.Heatmap(pd.DataFrame([[1.,2.,3.]]),top_annotation=ann,dpi=96,z_score=False)
        path=tmp_path/f'joy-{scale}.svg';ht.save(path)
        polygons=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('polygon')]
        assert len(polygons)==3
        assert all(float(e.attrib['fill-opacity'])==pytest.approx(.7) for e in polygons)
        points=np.array([list(map(float,p.split(','))) for p in polygons[0].attrib['points'].split()])
        widths.append(np.ptp(points[:,0]))
        ht.save(tmp_path/f'joy-{scale}.png')
    assert widths[1]>widths[0]*2


def test_density_limit_and_joyplot_parameters_are_validated():
    with pytest.raises(ValueError,match='max_density'):ts.anno_density([[0.,1.]],max_density=0)
    with pytest.raises(ValueError,match='transparency'):ts.anno_joyplot([[0.,1.]],transparency=2)

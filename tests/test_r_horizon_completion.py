"""Opt-in folded-amplitude controls preserve the native compact horizon path."""
import io
import xml.etree.ElementTree as ET
from types import SimpleNamespace
import numpy as np
import pytest
import tilesig as ts
from tilesig.style import Appearance

class Sink(io.StringIO):
    def __init__(self,dpi=96):
        super().__init__(); self.plotter=SimpleNamespace(_appearance=Appearance(dpi))

def render(track,values=None,direction='down',dpi=96,pixel=20):
    f=Sink(dpi)
    values=list(track.df.iloc[:,0]) if values is None else values
    track._render(f,values,[],dict(enumerate(20+pixel*np.arange(len(values)))),100,40,pixel,direction,12)
    return list(ET.fromstring('<svg>'+f.getvalue()+'</svg>'))

def test_n_slice_alias_and_conflict():
    assert ts.anno_horizon([[1,2]],n_slice=5).bands==5
    with pytest.raises(ValueError,match='bands|n_slice'):ts.anno_horizon([[1]],bands=2,n_slice=3)
    for bad in [True,0,1.5,np.nan]:
        with pytest.raises((TypeError,ValueError),match='n_slice'):ts.anno_horizon([[1]],n_slice=bad)

def test_per_item_normalization_changes_amplitude_without_mutating_input():
    x=np.array([[1.,2.],[10.,20.]])
    ann=ts.anno_horizon(x,n_slice=2,normalize=True)
    nodes=render(ann)
    first=[float(n.get('height')) for n in nodes if float(n.get('x'))<30]
    second=[float(n.get('height')) for n in nodes if float(n.get('x'))>=30]
    assert first==second
    np.testing.assert_array_equal(x,[[1,2],[10,20]])
    assert [n.attrib for n in render(ts.anno_horizon(x))]!=[n.attrib for n in nodes]

def test_slice_size_sets_absolute_fold_threshold():
    # Height40 has native4px inner padding: half-filled fold =16px.
    nodes=render(ts.anno_horizon([[1,3]],slice_size=2))
    assert [float(n.get('height')) for n in nodes]==[16,32,16]

@pytest.mark.parametrize('direction',['down','up','left','right'])
def test_negative_from_top_mirrors_negative_fold_only(direction):
    plain=render(ts.anno_horizon([[-1,2]],slice_size=2),direction=direction)
    flipped=render(ts.anno_horizon([[-1,2]],slice_size=2,negative_from_top=True),direction=direction)
    assert plain[1].attrib==flipped[1].attrib
    dim='x' if direction in ('left','right') else 'y'
    assert float(plain[0].get(dim))!=float(flipped[0].get(dim))
    assert plain[0].get('width')==flipped[0].get('width')
    assert plain[0].get('height')==flipped[0].get('height')

@pytest.mark.parametrize('dpi',[96,192])
def test_gap_is_physical_item_spacing_and_gp_maps_item_signs(dpi):
    plain=render(ts.anno_horizon([[1,-1]],slice_size=1),dpi=dpi)
    spaced=render(ts.anno_horizon([[1,-1]],slice_size=1,gap=1,gp={'pos_fill':'red','neg_fill':'blue'}),dpi=dpi)
    assert [n.get('fill') for n in spaced]==['red','blue']
    assert sum(float(n.get('width')) for n in spaced)==pytest.approx(20-Appearance(dpi).mm(1))
    assert float(spaced[0].get('x'))-float(plain[0].get('x'))==pytest.approx(Appearance(dpi).mm(1)/2)

@pytest.mark.parametrize('kwargs',[{'slice_size':0},{'slice_size':np.inf},{'normalize':'yes'},{'negative_from_top':1},{'gap':-1},{'gp':{'pos_fill':[]}}])
def test_invalid_opt_in_controls_reject(kwargs):
    with pytest.raises((TypeError,ValueError)):ts.anno_horizon([[1]],**kwargs)

def test_gap_cannot_erase_item_and_fold_count_is_bounded():
    with pytest.raises(ValueError,match='gap'):render(ts.anno_horizon([[1]],gap=10))
    with pytest.raises(ValueError,match='fold|slice'):render(ts.anno_horizon([[1]],slice_size=1e-9))

def test_default_geometry_retained_and_nan_zero_safe():
    assert len(render(ts.anno_horizon([[0,np.nan]])))==0
    omitted=render(ts.anno_horizon([[1,-2]]))
    explicit=render(ts.anno_horizon([[1,-2]],normalize=False,negative_from_top=False,gap=0))
    assert [n.attrib for n in omitted]==[n.attrib for n in explicit]

def test_fill_alias_applies_only_to_single_sign_as_r_and_vector_styles_bind_ids():
    positive=render(ts.anno_horizon([[1,2]],gp={'fill':'purple'}))
    assert {n.get('fill') for n in positive}=={'#800080'}
    mixed=render(ts.anno_horizon([[1,-2]],gp={'fill':'purple'}))
    assert {n.get('fill') for n in mixed}=={'#b2182b','#2166ac'}
    ann=ts.anno_horizon([[1],[2]],gp={'pos_fill':['red','blue']})
    ann._graphical_ids.iloc[:]=[1,0]
    assert [n.get('fill') for n in render(ann) if float(n.get('x'))<30]==['blue','blue']

def test_explicit_slice_size_uses_common_opacity_scale_across_items():
    nodes=render(ts.anno_horizon([[1],[1,4]],slice_size=1))
    assert nodes[0].get('fill-opacity')==nodes[1].get('fill-opacity')

def test_subnormal_slice_size_rejects_before_integer_overflow():
    with pytest.raises(ValueError,match='fold|slice'):
        render(ts.anno_horizon([[1]],slice_size=1e-320))

def test_explicit_horizon_amplitude_axis_matches_rendered_fold_units():
    ann=ts.anno_horizon([[10,20]],normalize=True,n_slice=2,axis=True)
    np.testing.assert_array_equal(ann._axis_model([[10,20]],True).scale,(0,.5))
    ann=ts.anno_horizon([[1,3]],slice_size=2,axis=True)
    np.testing.assert_array_equal(ann._axis_model([[1,3]],True).scale,(0,2))

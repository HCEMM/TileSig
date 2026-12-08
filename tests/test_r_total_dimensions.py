"""Total component controls must resize the body around measured decorations."""
import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def frame():
    return pd.DataFrame(np.arange(24.).reshape(6,4),
                        index=['Long feature '+str(i) for i in range(6)],
                        columns=['Sample '+str(i) for i in range(4)])


def make(**kwargs):
    return ts.Heatmap(frame(), z_score=False, row_cluster=False, col_cluster=False,
                      use_gpu=False, **kwargs)


@pytest.mark.parametrize('dpi',[96,150,300])
def test_total_component_dimensions_include_names_titles_annotations_but_not_legends(dpi,tmp_path):
    top=ts.HeatmapAnnotation(Group=['A','A','B','B'], simple_anno_size=4)
    h=make(heatmap_width=95,heatmap_height=75,dpi=dpi,
           top_annotation=top,column_title='Measured title',label_policy='all')
    layout=h._compute_layout()
    x,y,w,hh=layout['heatmap_component_box']
    assert w*25.4/dpi==pytest.approx(95,abs=.03)
    assert hh*25.4/dpi==pytest.approx(75,abs=.03)
    assert layout['heatmap_w']<w and layout['heatmap_h']<hh
    assert layout['full_w']>w  # outside legend and padding are independent
    before=h._matrix_sorted.copy()
    for ext in ['png','svg','pdf']:h.save(tmp_path/f'total.{ext}')
    np.testing.assert_array_equal(h._matrix_sorted,before)
    np.testing.assert_array_equal(h.row_names,frame().index)


def test_total_size_rejects_conflicting_body_controls_and_infeasible_constraints():
    for options in [dict(width=40),dict(output_width=100),dict(config=ts.HeatmapConfig(width_mm=40))]:
        with pytest.raises((TypeError,ValueError),match='heatmap_width'):
            make(heatmap_width=90,**options)
    with pytest.raises((TypeError,ValueError),match='heatmap_height'):
        make(heatmap_height=70,height=30)
    with pytest.raises((TypeError,ValueError),match='autoscale'):
        make(heatmap_width=90,autoscale=True)
    with pytest.raises(ValueError,match='fit|small|positive'):
        make(heatmap_width=1,dpi=96,label_policy='all')._compute_layout()


@pytest.mark.parametrize('value',[0,-1,np.nan,np.inf,True,'95'])
def test_total_dimension_validates_absolute_numeric_mm(value):
    with pytest.raises((TypeError,ValueError),match='heatmap_width'):
        make(heatmap_width=value)


def test_copy_subset_and_explicit_body_resize_keep_clear_dimension_contract():
    h=make(heatmap_width=100,dpi=96)
    before=h._compute_layout()['heatmap_component_box'][2]
    selected=h[['Long feature 0','Long feature 2'],:]
    assert selected._compute_layout()['heatmap_component_box'][2]*25.4/96==pytest.approx(100,abs=.03)
    resized=ts.re_size(h,width=40)
    assert ts.component_width(resized)==pytest.approx(40)
    assert h._compute_layout()['heatmap_component_box'][2]==pytest.approx(before)


def test_composed_components_honor_total_width_without_breaking_shared_body_height():
    a=make(heatmap_width=100,dpi=96)
    b=make(heatmap_width=75,dpi=150,name='Second')
    composition=a+b
    composition._scene(render=False)
    layouts=composition._last_layout
    assert layouts['full_w']>0
    # The caller-owned component constraints still hold after creating views.
    for h,target in [(a,100),(b,75)]:
        assert h._compute_layout()['heatmap_component_box'][2]*25.4/h.dpi==pytest.approx(target,abs=.03)


def test_automatic_dpi_budget_keeps_total_physical_width_and_free_axis_size():
    baseline=make(heatmap_width=95)
    expected=baseline._compute_layout()['heatmap_h']*25.4/baseline.dpi
    constrained=make(heatmap_width=95,max_canvas_pixels=60000)
    with pytest.warns(UserWarning,match='canvas budget'):
        layout=constrained._compute_layout()
    assert constrained.dpi<300
    assert layout['heatmap_component_box'][2]*25.4/constrained.dpi==pytest.approx(95,abs=.03)
    assert layout['heatmap_h']*25.4/constrained.dpi==pytest.approx(expected,abs=.03)


@pytest.mark.parametrize('setting,value,options,match',[
    ('style','legacy',{'heatmap_width':40},'style'),
    ('autoscale',True,{'heatmap_width':40},'autoscale'),
    ('rasterized',False,{'raster_quality':2},'raster'),
    ('style','legacy',{'show_parent_dend_line':True},'style'),
])
def test_new_controls_validate_effective_global_options(setting,value,options,match):
    previous=ts.ht_opt()
    try:
        ts.ht_opt(**{setting:value})
        with pytest.raises(ValueError,match=match):make(**options)
    finally:
        ts.ht_opt(RESET=True);ts.ht_opt(**previous)


def test_explicit_native_controls_override_incompatible_global_defaults():
    previous=ts.ht_opt()
    try:
        ts.ht_opt(style='legacy',rasterized=False,autoscale=True)
        h=make(heatmap_width=95,raster_quality=2,style='complexheatmap',use_raster=True,autoscale=False)
        assert h._compute_layout()['heatmap_component_box'][2]*25.4/h.dpi==pytest.approx(95,abs=.03)
    finally:
        ts.ht_opt(RESET=True);ts.ht_opt(**previous)

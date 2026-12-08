"""Check GUI option binding without a display/server or Tk root."""
import importlib.util
import pytest
pytest.importorskip("tkinter", reason="Legacy GUI requires optional OS/Python Tk; ordinary library export does not")
from pathlib import Path
from types import SimpleNamespace

SCRIPT=Path(__file__).resolve().parents[1]/'workbench/scripts/heatmap_app.py'
spec=importlib.util.spec_from_file_location('heatmap_gui_test',SCRIPT)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def value(x):return SimpleNamespace(get=lambda:x)


def app(style='ComplexHeatmap',physical=True):
    obj=object.__new__(module.HeatmapApp)
    obj.appearance_var=value(style);obj.physical_size_var=value(physical)
    obj.width_mm_var=value(180.);obj.dpi_var=value(300);obj.width_var=value(3000)
    return obj


def test_gui_default_uses_physical_style_and_readable_font_defaults():
    opts=app()._appearance_options()
    assert opts['style']=='complexheatmap' and opts['width_mm']==180 and opts['dpi']==300
    assert 'output_width' not in opts
    assert 'row_fontsize' not in opts and 'col_fontsize' not in opts


def test_gui_retains_pixel_width_and_original_profile():
    opts=app(physical=False)._appearance_options()
    assert opts['output_width']==3000 and 'width_mm' not in opts
    original=app('Original')._appearance_options()
    assert original['style']=='legacy' and original['output_width']==3000
    assert original['row_fontsize']==10


def configured_app():
    obj=app()
    settings=dict(col_split=2,row_split=3,method='pca_kmeans',zscore=False,clip=0,
        row_comp=1,col_comp=2,rasterized=False,show_dendro=False,dendro_power=0,
        show_rownames=False,show_colnames=True,seed=0,batch='auto',n_init=1)
    for name,v in settings.items():setattr(obj,name+'_var',value(v))
    return obj


def test_gui_uses_shared_config_with_explicit_false_zero_and_auto_batch(tmp_path):
    from tilesig import HeatmapConfig
    obj=configured_app();cfg=obj._plot_config()
    assert isinstance(cfg,HeatmapConfig)
    assert cfg.cluster_method=='pca_kmeans' and cfg.col_split==2 and cfg.row_split==3
    assert cfg.z_score is False and cfg.z_clip_percentile==0
    assert cfg.rasterized is False and cfg.dendro_power==0
    assert cfg.row_dendro is False and cfg.col_dendro is False
    assert cfg.random_state==0 and cfg.kmeans_batch_size is None
    assert cfg.show_rownames is False and cfg.show_colnames is True
    assert cfg.width_mm==180 and cfg.output_width is None
    path=tmp_path/'gui.yaml';cfg.to_yaml(path)
    assert HeatmapConfig.from_yaml(path)==cfg


def test_gui_retains_explicit_batch_and_pixel_legacy_settings():
    obj=configured_app();obj.batch_var=value('128')
    obj.appearance_var=value('Original')
    cfg=obj._plot_config()
    assert cfg.kmeans_batch_size==128
    assert cfg.style=='legacy' and cfg.output_width==3000 and cfg.width_mm is None
    assert cfg.row_fontsize==10 and cfg.col_fontsize==9


def test_gui_and_direct_configuration_produce_identical_native_output(tmp_path):
    import numpy as np
    import pandas as pd
    from tilesig import ClusterMapPlotter,HeatmapConfig
    obj=configured_app()
    obj.col_split_var=value(1);obj.row_split_var=value(1)
    obj.method_var=value('complete');obj.show_colnames_var=value(False)
    # Same native names are consumable without any GUI/Tk root.
    direct=HeatmapConfig(col_split=1,row_split=1,cluster_method='complete',z_score=False,
        z_clip_percentile=0,row_compression=1,col_compression=2,rasterized=False,
        row_dendro=False,col_dendro=False,dendro_power=0,show_rownames=False,
        show_colnames=False,style='complexheatmap',dpi=300,width_mm=180,
        random_state=0,kmeans_batch_size=None,kmeans_n_init=1,use_gpu=False)
    gui=obj._plot_config();gui.use_gpu=False
    frame=pd.DataFrame(np.arange(24,dtype=np.float32).reshape(4,6))
    for name,cfg in [('gui',gui),('direct',direct)]:
        ClusterMapPlotter(df=frame,config=cfg).save(tmp_path/f'{name}.svg')
    assert (tmp_path/'gui.svg').read_bytes()==(tmp_path/'direct.svg').read_bytes()


def test_gui_keeps_unexposed_global_visual_options_and_explicit_widgets():
    from tilesig import ht_opt
    previous=ht_opt()
    try:
        ht_opt(font_family='monospace',show_heatmap_legend=False,row_title='Global title',show_rownames=True)
        cfg=configured_app()._plot_config()
        assert cfg.font_family=='monospace'
        assert cfg.show_heatmap_legend is False and cfg.row_title=='Global title'
        assert cfg.show_rownames is False  # explicit GUI checkbox wins
    finally:
        ht_opt(RESET=True)
        ht_opt(**previous)

"""P09: portable configuration boundaries and effective public options."""
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from tilesig import HeatmapConfig, ClusterMapPlotter, Heatmap, SourceHeatmap, as_matrix_source, colorRamp2


def test_empty_yaml_uses_existing_defaults(tmp_path):
    path=tmp_path/'empty.yaml';path.write_text('# no overrides\n')
    assert HeatmapConfig.from_yaml(path)==HeatmapConfig()


@pytest.mark.parametrize('text',['[]','42','false','"hello"'])
def test_yaml_requires_mapping_with_actionable_error(tmp_path,text):
    path=tmp_path/'wrong.yaml';path.write_text(text)
    with pytest.raises(TypeError,match='mapping'):
        HeatmapConfig.from_yaml(path)


def test_yaml_unknown_fields_explain_native_config_names(tmp_path):
    path=tmp_path/'wrong.yaml';path.write_text('cluster_rows: false\n')
    with pytest.raises(ValueError,match='cluster_rows.*row_cluster'):
        HeatmapConfig.from_yaml(path)


def test_unsupported_yaml_object_does_not_truncate_existing_file(tmp_path):
    path=tmp_path/'config.yaml';path.write_text('existing content\n')
    cfg=HeatmapConfig(cmap=colorRamp2([0,1],['white','red']))
    with pytest.raises(TypeError,match='cmap.*Python'):
        cfg.to_yaml(path)
    assert path.read_text()=='existing content\n'


def test_portable_config_is_safe_loadable_without_python_object_tags(tmp_path):
    import yaml
    cfg=HeatmapConfig(row_cluster=False,col_cluster=False,z_score=False,vmin=0.,vmax=1.,
        row_labels=['a','b'],heatmap_legend_param={'at':[0,1],'labels':['zero','one']})
    path=tmp_path/'portable.yaml';cfg.to_yaml(path)
    assert '!!python' not in path.read_text()
    assert yaml.safe_load(path.read_text())['z_score'] is False
    assert HeatmapConfig.from_yaml(path)==cfg


def test_public_entrypoints_preserve_explicit_false_zero_and_config_geometry():
    cfg=HeatmapConfig(row_cluster=True,col_cluster=True,z_score=True,
        z_clip_percentile=1,png_compression=6,width_mm=80,dpi=96)
    frame=pd.DataFrame(np.arange(12,dtype=np.float32).reshape(3,4))
    opts=dict(config=cfg,row_cluster=False,col_cluster=False,z_score=False,
              z_clip_percentile=0,png_compression=0,show_rownames=False)
    plots=[ClusterMapPlotter(df=frame,**opts),Heatmap(frame,**opts),SourceHeatmap(as_matrix_source(frame),**opts)]
    for p in plots:
        p._compute_clustering()
        assert not p.row_cluster and not p.col_cluster and not p.z_score
        assert p.z_clip_percentile==0
        assert p.png_compression==0 and not p.show_rownames
        assert p._appearance.body_width_mm==80 and p._appearance.dpi==96
    assert cfg.row_cluster and cfg.z_score and cfg.png_compression==6

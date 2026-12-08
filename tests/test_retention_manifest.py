"""Compatibility gates against the immutable pre-change source manifest."""
import ast
import dataclasses
import importlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=json.loads((ROOT/'docs/superpowers/specs/2026-11-06-complexheatmap-parity-inventory.json').read_text())


def test_original_source_scripts_and_configuration_files_are_retained():
    # The manifest records the original namespace before TileSig was named.
    for item in MANIFEST['existing_project_file_baseline']:
        current_path = item['path'].replace('/src/complex_heatmap/', '/src/tilesig/')
        assert (ROOT / current_path).is_file(), current_path


def test_original_config_fields_and_numerical_defaults_are_retained():
    from tilesig import HeatmapConfig
    cfg=HeatmapConfig()
    visual={'output_width','col_split_gap','row_split_gap','show_rownames','show_colnames','cmap','cluster_border_width','rasterized'}
    module=next(m for m in MANIFEST['current_python_modules'] if m['path'].endswith('/config.py'))
    baseline=next(c for c in module['classes'] if c['name']=='HeatmapConfig')
    current={f.name for f in dataclasses.fields(cfg)}
    # Explicit user decision2026-11-18: only these four fields move to TileSig2.
    retired={'interactive','interactive_max_cells','interactive_precision','interactive_fontsize'}
    assert not retired & current
    for field in baseline['fields']:
        if field['name'] in retired:continue
        assert field['name'] in current
        if field['name'] not in visual:assert getattr(cfg,field['name'])==ast.literal_eval(field['default'])


def test_original_public_class_methods_remain_available():
    for record in MANIFEST['current_python_modules']:
        name=Path(record['path']).stem
        if name=='renderer_old':continue
        module=importlib.import_module('tilesig.'+name)
        for cls in record['classes']:
            if cls['name'].startswith('_'):continue
            obj=getattr(module,cls['name'])
            for method in cls['methods']:assert hasattr(obj,method['name'])


def test_core_does_not_import_a_python_plotting_backend():
    forbidden={'matplotlib.pyplot','matplotlib.figure','matplotlib.axes','seaborn','plotly','bokeh','altair'}
    for path in (ROOT/'src/tilesig').glob('*.py'):
        tree=ast.parse(path.read_text())
        for node in ast.walk(tree):
            names=[a.name for a in node.names] if isinstance(node,ast.Import) else [node.module or ''] if isinstance(node,ast.ImportFrom) else []
            assert all(not any(name==f or name.startswith(f+'.') for f in forbidden) for name in names),path

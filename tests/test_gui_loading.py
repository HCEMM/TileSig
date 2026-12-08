"""Legacy GUI disk-loading contracts; no display required for loader tests."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest

pytest.importorskip('tkinter')
SCRIPT = Path(__file__).resolve().parents[1] / 'workbench/scripts/heatmap_app.py'
spec = importlib.util.spec_from_file_location('heatmap_gui_loading_test', SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class Label:
    def __init__(self): self.options = {}
    def config(self, **kwargs): self.options.update(kwargs)

def make_app(root, monkeypatch, dataset='singlecell', full=False):
    monkeypatch.setattr(module, 'current_dir', root / 'scripts')
    errors = []
    monkeypatch.setattr(module.messagebox, 'showerror', lambda title, text: errors.append((title, text)))
    obj = object.__new__(module.HeatmapApp)
    obj.data_var = SimpleNamespace(get=lambda: dataset)
    obj.full_data_var = SimpleNamespace(get=lambda: full)
    obj.data_loaded = False
    obj.loaded_lbl = Label()
    return obj, errors

@pytest.fixture
def disk_data(tmp_path):
    data = tmp_path / 'data'
    data.mkdir()
    frame = pd.DataFrame(np.arange(120, dtype=float).reshape(12, 10),
                         index=[f'g{i}' for i in range(12)], columns=[f'c{i}' for i in range(10)])
    frame.to_parquet(data / 'combined_expr.parquet')
    pd.DataFrame({'histology': ['A', 'B'] * 5, 'cell_type': ['X', 'Y'] * 5},
                 index=pd.Index(frame.columns, name='sample_id')).iloc[::-1].to_csv(data / 'meta.tsv', sep='\t')
    frame.to_csv(data / 'sclc.txt', sep='\t')
    pd.DataFrame({'NAPY': ['ASCL1', 'YAP1'] * 5, 'EMT': ['Epithelial', 'Mesenchymal'] * 5},
                 index=frame.columns).iloc[::-1].to_csv(data / 'annotation.txt', sep='\t')
    pd.DataFrame({'Symbol': ['g1', 'g3', 'g5']}).to_csv(data / 'genes.txt', sep='\t', index=False)
    return tmp_path, frame

def test_failed_reload_clears_success_state_and_blocks_generation(disk_data, monkeypatch):
    root, _ = disk_data
    obj, errors = make_app(root, monkeypatch)
    obj._load_data()
    assert obj.data_loaded
    (root / 'data/meta.tsv').unlink()
    obj._load_data()
    assert errors and not obj.data_loaded
    assert obj.df is obj.meta is obj.annotations is obj.cmap is None
    infos = []
    monkeypatch.setattr(module.messagebox, 'showinfo', lambda *args: infos.append(args))
    obj._generate()  # No plot widgets: must return before touching any of them.
    assert infos[0][0] == 'No data'

@pytest.mark.parametrize('dataset,full,rows', [('singlecell', False, 12), ('sclc', False, 3), ('sclc', True, 12)])
def test_real_disk_loader_preserves_values_and_annotation_alignment(disk_data, monkeypatch, dataset, full, rows):
    root, expected = disk_data
    obj, errors = make_app(root, monkeypatch, dataset, full)
    obj._load_data()
    assert not errors and obj.data_loaded
    assert obj.df.shape == (rows, 10)
    pd.testing.assert_frame_equal(obj.df, expected.loc[obj.df.index], check_names=False)
    assert set(obj.meta.index) == set(obj.df.columns)
    if dataset == 'singlecell': assert obj.meta.index.equals(obj.df.columns)
    assert len(obj.annotations) == 4

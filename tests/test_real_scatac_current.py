"""An export marker must never be visible while its JSON is incomplete."""
import importlib.util,json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def test_export_marker_published_only_after_complete_json_write(tmp_path,monkeypatch):
    spec=importlib.util.spec_from_file_location('current_sampling',ROOT/'validation/real_scatac_repeated_current_2026-11-10/sampling.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    marker=tmp_path/'export.ready';original=Path.write_text;observations=[]
    def slow_write(path,text,*args,**kwargs):
        original(path,text[:5],*args,**kwargs)
        ready,peak=mod.pre_export_peak(marker,None,10,20)
        observations.append((ready,peak))
        return original(path,text,*args,**kwargs)
    monkeypatch.setattr(Path,'write_text',slow_write)
    mod.write_export_marker(marker,{'unix_seconds':123.,'internal_seconds':2.})
    assert observations==[(None,20)]
    ready,peak=mod.pre_export_peak(marker,None,20,9999)
    assert ready=={'unix_seconds':123.,'internal_seconds':2.} and peak==20
    assert not marker.with_suffix('.tmp').exists()

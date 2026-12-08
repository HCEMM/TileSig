"""Colleague kit installation contracts; no dependency downloads or OS emulation."""
import builtins
import importlib.util
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import struct
import subprocess
import sys
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]


def module(name):
    spec = importlib.util.spec_from_file_location('kit_' + name, ROOT / 'release/test_kit' / (name + '.py'))
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def installer(tmp_path, monkeypatch):
    loaded = module('install')
    kit = tmp_path / 'kit with spaces – café'
    (kit / 'packages').mkdir(parents=True)
    (kit / 'packages/tilesig-0.1.0.dev0-py3-none-any.whl').write_bytes(b'fixture')
    monkeypatch.setattr(loaded, 'ROOT', kit)
    monkeypatch.setattr(loaded.venv, 'EnvBuilder', lambda **kw: SimpleNamespace(create=lambda path: None))
    return loaded, kit


@pytest.mark.parametrize('platform_name, interpreter', [
    ('linux', 'bin/python'), ('darwin', 'bin/python'), ('win32', 'Scripts/python.exe'),
])
def test_local_wheel_and_unicode_paths_are_separate_process_arguments(
    tmp_path, monkeypatch, platform_name, interpreter,
):
    loaded, kit = installer(tmp_path, monkeypatch)
    monkeypatch.setattr(loaded.sys, 'platform', platform_name)
    calls = []
    def run(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(loaded.subprocess, 'run', run)
    assert loaded.main(['--skip-pip-upgrade']) == 0
    command = calls[0][0]
    assert command[-1] == str(kit / 'packages/tilesig-0.1.0.dev0-py3-none-any.whl') + '[h5ad]'
    assert command[0] == str(kit / '.venv' / interpreter)
    assert all(options['cwd'] == kit and 'shell' not in options for _, options in calls)
    assert all(options['env']['PYTHONUTF8'] == '1' and
               options['env']['PYTHONIOENCODING'] == 'utf-8' for _, options in calls)
    assert calls[-1][0][-1] == str(kit / 'smoke_test.py')


def test_base_option_omits_h5ad_and_propagates_to_smoke_test(tmp_path, monkeypatch):
    loaded, kit = installer(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(loaded.subprocess, 'run', lambda command, **kw: calls.append(command) or SimpleNamespace(returncode=0))
    assert loaded.main(['--base', '--skip-pip-upgrade']) == 0
    assert calls[0][-1].endswith('.whl')
    assert calls[-1][-1] == '--base'


def test_single_cell_option_installs_graph_extra_and_selects_smoke_profile(tmp_path, monkeypatch):
    loaded, kit = installer(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(loaded.subprocess, 'run', lambda command, **kw: calls.append(command) or SimpleNamespace(returncode=0))
    assert loaded.main(['--single-cell', '--skip-pip-upgrade']) == 0
    assert calls[0][-1].endswith('.whl[single-cell]')
    assert calls[-1][-2:] == [str(kit / 'smoke_test.py'), '--single-cell']


def test_failed_dependency_install_stops_and_returns_nonzero(tmp_path, monkeypatch):
    loaded, kit = installer(tmp_path, monkeypatch)
    calls = []
    monkeypatch.setattr(loaded.subprocess, 'run', lambda command, **kw: calls.append(command) or SimpleNamespace(returncode=7))
    assert loaded.main(['--skip-pip-upgrade']) == 1
    assert len(calls) == 1
    assert (kit / 'test-results/install.log').is_file()


def test_missing_or_ambiguous_local_wheel_rejects_before_environment_mutation(tmp_path, monkeypatch):
    loaded, kit = installer(tmp_path, monkeypatch)
    (kit / 'packages/tilesig-another.whl').write_bytes(b'fixture')
    with pytest.raises(SystemExit) as error:
        loaded.main([])
    assert error.value.code == 2
    assert not (kit / 'test-results').exists()


def test_smoke_import_failure_writes_actionable_report_and_returns_nonzero(tmp_path, monkeypatch):
    loaded = module('smoke_test')
    monkeypatch.setattr(loaded, 'ROOT', tmp_path)
    original = builtins.__import__
    def missing(name, *args, **kwargs):
        if name == 'tilesig':
            raise ImportError('fixture: package missing')
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', missing)
    assert loaded.main([]) == 1
    report = json.loads((tmp_path / 'test-results/report.json').read_text())
    assert report['success'] is False
    assert report['checks']['installed_api_import']['status'] == 'failed'
    assert 'package missing' in report['checks']['installed_api_import']['error']
    assert str(Path.home()) not in json.dumps(report)


def test_windows_error_paths_are_redacted_before_json_escapes_backslashes(tmp_path, monkeypatch):
    loaded = module('smoke_test')
    monkeypatch.setattr(loaded, 'ROOT', tmp_path)
    monkeypatch.setattr(loaded.Path, 'home', lambda: PureWindowsPath(r'C:\Users\Alice'))
    original = builtins.__import__
    def missing(name, *args, **kwargs):
        if name == 'tilesig':
            raise ImportError(r'Failed to open C:\Users\Alice\heatmap kit\file.png')
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', missing)
    assert loaded.main([]) == 1
    report = json.loads((tmp_path / 'test-results/report.json').read_text())
    error = report['checks']['installed_api_import']['error']
    assert 'Alice' not in error
    assert '<home>' in error


@pytest.mark.parametrize('profile, expected_h5ad, expected_graph', [
    ('base', 'skipped', 'skipped'),
    ('h5ad', 'passed', 'skipped'),
    ('single-cell', 'passed', 'passed'),
])
def test_smoke_export_and_selected_profile(tmp_path, profile, expected_h5ad, expected_graph):
    dependencies = [] if profile == 'base' else ['anndata']
    if profile == 'single-cell':
        dependencies.extend(('igraph', 'leidenalg', 'networkx'))
    missing = [name for name in dependencies if importlib.util.find_spec(name) is None]
    if missing:
        pytest.skip('optional dependencies unavailable: ' + ', '.join(missing))

    kit = tmp_path / 'kit with spaces – café'
    kit.mkdir()
    script = kit / 'smoke_test.py'
    shutil.copyfile(ROOT / 'release/test_kit/smoke_test.py', script)
    options = [] if profile == 'h5ad' else ['--' + profile]
    environment = {**os.environ, 'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'}
    run = subprocess.run([sys.executable, str(script), *options], cwd=tmp_path, env=environment,
                         capture_output=True, text=True, encoding='utf-8')
    report_path = kit / 'test-results/report.json'
    assert report_path.is_file(), run.stdout + run.stderr
    report = json.loads(report_path.read_text(encoding='utf-8'))
    assert run.returncode == 0 and report['success'], report['checks']
    assert report['profile'] == profile and report['python_bitness'] == 8 * struct.calcsize('P')
    checks = report['checks']
    assert report['packages']['resvg-py'] and checks['svg_rasterization']['status'] == 'passed'
    assert checks['dense_exports_unicode_paths']['status'] == 'passed'
    assert checks['backed_h5ad']['status'] == expected_h5ad
    assert checks['single_cell_clustering']['status'] == expected_graph

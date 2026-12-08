import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from PIL import Image
import pytest


EXAMPLES = Path(__file__).resolve().parents[1] / "examples/book_gallery/ide_workflows"


@pytest.fixture
def helper(monkeypatch):
    monkeypatch.syspath_prepend(str(EXAMPLES))
    return __import__("ide_common")


def test_fixture_preserves_raw_fortran_order_and_loads_c_contiguous(helper, tmp_path):
    path = tmp_path / "fixture files" / "tiny input.bin"
    expected = np.random.default_rng(1001).normal(0, 0.35, size=(4, 4)).astype("<f4")
    expected += np.array([[2, -1.7, .8, -2], [-1.4, 2.2, -2.1, .6],
                          [.5, -2, 2, -1.2], [-2, .7, -1.3, 2.1]], dtype="<f4")
    expected -= np.float32(0.15)  # The only row in each block starts at local offset -0.15.
    expected -= np.float32(0.15)  # The only column in each block starts at local offset -0.15.
    metadata = helper.generate_input(path, size=4)
    contents = path.read_bytes()
    assert contents == expected.tobytes(order="F")
    assert metadata["sha256"] == hashlib.sha256(contents).hexdigest()
    assert metadata["shape"] == [4, 4]
    assert metadata["bytes"] == 64
    assert metadata["fixture_id"] == "ide-structured-v1"
    assert metadata["noise_sd"] == 0.35
    assert json.loads(path.with_suffix(".json").read_text(encoding="utf-8")) == metadata

    frame = helper.load_dataframe(path, size=4)
    values = frame.to_numpy(copy=False)
    assert values.flags.c_contiguous
    assert values.dtype == np.float32
    np.testing.assert_array_equal(values, expected)
    with pytest.raises(ValueError, match="expected 100 bytes"):
        helper.load_dataframe(path, size=5)


def test_structured_fixture_has_distinct_signed_blocks(helper, tmp_path):
    path = tmp_path / "blocks.bin"
    metadata = helper.ensure_fixture(path, size=120)
    means = helper.load_dataframe(path, size=120).to_numpy().reshape(4, 30, 4, 30).mean(axis=(1, 3))
    assert np.all(np.diag(means) > 1.8)
    assert np.all(means[[0, 1, 2, 3], [1, 2, 3, 0]] < -1.1)
    assert helper.ensure_fixture(path, size=120) == metadata


@pytest.mark.parametrize("with_legacy_sidecar", [False, True])
def test_existing_same_size_old_normal_input_is_rejected_without_overwrite(helper, tmp_path, with_legacy_sidecar):
    path = tmp_path / "ide-input.bin"
    original = np.random.default_rng(1001).normal(size=(6, 6)).astype("<f4").tobytes(order="F")
    path.write_bytes(original)
    sidecar = path.with_suffix(".json")
    if with_legacy_sidecar:
        sidecar.write_text(json.dumps({"shape": [6, 6], "dtype": "<f4", "order": "F", "seed": 1001,
                                      "sha256": hashlib.sha256(original).hexdigest()}), encoding="utf-8")
    with pytest.raises(ValueError, match="ide-structured-v1\\.bin"):
        helper.ensure_fixture(path, size=6)
    assert path.read_bytes() == original
    assert sidecar.exists() == with_legacy_sidecar


def test_fixture_check_detects_byte_change_without_overwriting(helper, tmp_path):
    path = tmp_path / "fixture.bin"
    helper.generate_input(path, size=6)
    original = path.read_bytes()
    changed = bytes([original[0] ^ 1]) + original[1:]
    path.write_bytes(changed)
    with pytest.raises(ValueError, match="SHA256"):
        helper.ensure_fixture(path, size=6)
    assert path.read_bytes() == changed


def test_pycharm_script_saves_png_uses_environment_and_validates_order(helper, tmp_path):
    data = tmp_path / "portable input.bin"
    png = tmp_path / "portable output" / "render.png"
    env = {**os.environ, "TILESIG_DATA_PATH": str(data), "TILESIG_OUTPUT_PNG": str(png),
           "TILESIG_MATRIX_SIZE": "24", "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("TILESIG_MEASURE_DIR", None)
    env.pop("TILESIG_RESULT_PATH", None)
    run = subprocess.run([sys.executable, str(EXAMPLES / "ide_pycharm.py")], cwd=tmp_path,
                         env=env, capture_output=True, text=True, timeout=40)
    assert run.returncode == 0, run.stdout + run.stderr
    assert data.is_file()
    result = json.loads((png.parent / "result.json").read_text(encoding="utf-8"))
    order = hashlib.sha256(np.arange(24, dtype="<i8").tobytes()).hexdigest()
    assert result["row_order_sha256"] == result["column_order_sha256"] == order
    assert result["elapsed_s"] > 0 and result["pid"] > 0
    assert result["render_report"]["requested"] == "cpu_tiled"
    with Image.open(png) as image:
        assert image.format == "PNG"
        assert result["canvas_px"] == list(image.size)
        assert result["png_pixel_sha256"] == hashlib.sha256(image.tobytes()).hexdigest()
        red, _, blue = image.getpixel((250, 250))
        assert red - blue > 55
        red, _, blue = image.getpixel((750, 250))
        assert blue - red > 55


def wait_for_json(path, process):
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
        if process.poll() is not None:
            _, error = process.communicate()
            pytest.fail(f"Worker exited before {path.name}: {error}")
        time.sleep(0.01)
    pytest.fail(f"Worker never published {path.name}")


def test_render_fences_png_save_before_order_validation(helper, tmp_path):
    data = tmp_path / "fixture.bin"
    png = tmp_path / "render.png"
    marker = tmp_path / "order-validation"
    control = tmp_path / "handshake"
    control.mkdir()
    helper.generate_input(data, size=6)
    code = """
import os
from pathlib import Path
import tilesig
from ide_common import load_dataframe, render_loaded_dataframe

original_row_order = tilesig.row_order

def observed_row_order(plot):
    Path(os.environ['TEST_VALIDATION_MARKER']).touch()
    return original_row_order(plot)

tilesig.row_order = observed_row_order
frame = load_dataframe(os.environ['TILESIG_DATA_PATH'], size=6)
render_loaded_dataframe(frame, os.environ['TILESIG_OUTPUT_PNG'])
"""
    env = {**os.environ, "TILESIG_DATA_PATH": str(data), "TILESIG_OUTPUT_PNG": str(png),
           "TILESIG_MEASURE_DIR": str(control), "TEST_VALIDATION_MARKER": str(marker),
           "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONPATH": os.pathsep.join(filter(None, (str(EXAMPLES), os.environ.get("PYTHONPATH"))))}
    with subprocess.Popen([sys.executable, "-c", code], cwd=tmp_path, env=env, text=True,
                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) as child:
        try:
            ready = wait_for_json(control / "ready.json", child)
            assert ready == {"pid": child.pid, "stage": "loaded_dataframe"}
            assert not png.exists()
            (control / "go.json").write_text("{}", encoding="utf-8")
            done = wait_for_json(control / "render_done.json", child)
            assert done["pid"] == child.pid
            assert done["elapsed_s"] > 0 and done["ended_perf_counter_ns"] > 0
            assert isinstance(done["hwm_reset"], bool)
            assert png.is_file() and not marker.exists()
            assert child.poll() is None
            (control / "release.json").write_text("{}", encoding="utf-8")
            _, error = child.communicate(timeout=10)
            assert child.returncode == 0, error
            assert marker.is_file()
        finally:
            if child.poll() is None:
                child.kill()


def test_notebook_is_an_unexecuted_portable_four_stage_example():
    notebook = json.loads((EXAMPLES / "ide_notebook.ipynb").read_text(encoding="utf-8"))
    source = ["".join(cell["source"]) for cell in notebook["cells"] if cell["cell_type"] == "code"]
    assert all(cell["outputs"] == [] and cell["execution_count"] is None
               for cell in notebook["cells"] if cell["cell_type"] == "code")
    assert len(source) == 4
    for code, required in zip(source, ("ensure_fixture", "load_dataframe", "render_loaded_dataframe", "display(Image")):
        assert required in code

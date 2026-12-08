"""The loaded-data memory comparison must keep the baseline and phase separate."""
import json
import pytest

from benchmarks.ide_workflows.run import command_for, summarize_memory, write_kernelspec


def test_post_load_memory_uses_baseline_median_and_render_peak():
    metrics = summarize_memory([100, 102, 104, 100], [110, 180, 130])
    assert metrics["baseline_rss_bytes"] == 101
    assert metrics["peak_rss_bytes"] == 180
    assert metrics["incremental_peak_rss_bytes"] == 79
    assert metrics["render_sample_count"] == 3


def test_missing_render_samples_cannot_be_reported_as_zero_memory():
    with pytest.raises(ValueError, match="both baseline and render"):
        summarize_memory([100], [])


def test_kernel_is_local_and_uses_the_exact_python_executable(tmp_path):
    write_kernelspec(tmp_path, "/some environment/bin/python")
    spec = json.loads((tmp_path / "kernels/tilesig-ide/kernel.json").read_text())
    assert spec["argv"] == ["/some environment/bin/python", "-m", "ipykernel_launcher", "-f", "{connection_file}"]


def test_route_names_do_not_claim_a_gui_execution(tmp_path):
    assert command_for("python", tmp_path / "data.bin", tmp_path / "plot.png", 20, tmp_path)[1].endswith("ide_pycharm.py")
    assert command_for("rstudio", tmp_path / "data.bin", tmp_path / "plot.png", 20, tmp_path)[:2] == ["Rscript", "--vanilla"]
    with pytest.raises(ValueError, match="unknown route"):
        command_for("pycharm-gui", tmp_path, tmp_path, 20, tmp_path)

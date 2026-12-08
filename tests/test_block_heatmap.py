"""The optional fixed-grid views share counts and preserve empty block positions."""

import xml.etree.ElementTree as ET

import numpy as np
import pytest

import tilesig as ts


def test_block_heatmap_displays_aligned_means_hits_and_empty_blocks(tmp_path):
    matrix = np.array([[3., 2., 0., 0.], [4., 1., np.nan, 0.], [np.nan] * 4])
    summary = ts.prepare_block_summary(
        matrix, block_shape=(2, 2), threshold=2.,
        row_groups=["First", "First", "Second"],
        column_groups=["Before", "Before", "After", "After"],
    )
    plot = ts.block_heatmap(
        summary, view="both", show_counts=True, dpi=96,
        mean_options={"cell_labels": True, "vmin": 0, "vmax": 1}, width=40, height=24,
    )
    assert isinstance(plot, ts.HeatmapList)
    svg = ET.fromstring(ts.draw(plot))
    text = set(svg.itertext())
    assert {"2.50", "0.00", "2 / 4", "0 / 3", "50%", "100%", "No finite values"} <= text
    assert "0 / 0" not in text
    assert "Masked" not in text
    assert "#bebebe" in ET.tostring(svg, encoding="unicode").lower()
    assert [list(panel.row_names) for panel in plot.heatmaps] == [list(summary.means.index)] * 2
    assert [list(panel.col_names) for panel in plot.heatmaps] == [list(summary.means.columns)] * 2
    assert [list(panel.row_breaks) for panel in plot.heatmaps] == [[1], [1]]
    assert [list(panel.col_breaks) for panel in plot.heatmaps] == [[1], [1]]
    for fmt in ("png", "svg", "pdf"):
        output = tmp_path / f"blocks.{fmt}"
        plot.save(output)
        assert output.stat().st_size > 0


def test_block_heatmap_can_reuse_summary_and_validates_statistical_options():
    data = np.array([[2., 3., 0., 8.]])
    summary = ts.prepare_block_summary(data, block_shape=(1, 2))
    assert isinstance(ts.block_heatmap(summary), ts.Heatmap)
    with pytest.raises(ValueError, match="threshold"):
        ts.block_heatmap(summary, view="share")
    with pytest.raises(ValueError, match="row_order"):
        ts.block_heatmap(summary, row_order=[0])
    with pytest.raises(ValueError, match="show_counts"):
        ts.block_heatmap(summary, show_counts=True)

    prepared = ts.prepare_block_summary(data, block_shape=(1, 2), threshold=2.)
    share = ts.block_heatmap(prepared, view="share", show_counts=True)
    assert isinstance(share, ts.Heatmap)
    assert "1 / 2" in set(ET.fromstring(ts.draw(share)).itertext())

    threshold = np.nextafter(2., 0.)
    below = ts.prepare_block_summary(data, block_shape=(1, 2), threshold=threshold)
    precise = ts.block_heatmap(below, view="share", show_counts=True, color_space="RGB")
    words = set(ET.fromstring(ts.draw(precise)).itertext())
    assert "2 / 2" in words
    assert f"Share above {threshold} (hits / measured)" in words


@pytest.mark.parametrize("view", ["mean", "share", "both"])
def test_block_heatmap_keeps_prepared_split_order_even_when_strongest_blocks_disagree(view):
    data = np.array([[0., 9., 0., 8.], [0., 6., 0., 8.], [4., 0., 6., 0.], [8., 0., 7., 0.]])
    summary = ts.prepare_block_summary(
        data, block_shape=(1, 1), threshold=5., row_groups=["A", "A", "B", "B"],
        column_groups=["Before", "Before", "After", "After"],
    )
    plot = ts.block_heatmap(summary, view=view)
    panels = plot.heatmaps if view == "both" else [plot]
    for panel in panels:
        np.testing.assert_array_equal(ts.row_order(panel), [0, 1, 2, 3])
        np.testing.assert_array_equal(ts.column_order(panel), [0, 1, 2, 3])
        assert list(panel.row_breaks) == list(panel.col_breaks) == [2]
    with pytest.raises(ValueError, match="ordering"):
        ts.block_heatmap(summary, view=view, ordering="diagonal")

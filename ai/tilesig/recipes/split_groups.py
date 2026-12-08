"""Manually split both axes and check the default group-tree leaf centers."""

import argparse
from itertools import groupby
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pandas as pd
import tilesig as ts


def check_group_centers(svg, branch_color, terminal_axis, ordered_ids, groups):
    """Measure native SVG branch tips against the displayed item-label centers."""
    group = next(element for element in svg.iter() if element.get("stroke") == branch_color)
    endpoints = []
    for branch in group:
        if branch.tag.endswith("}polyline"):
            points = [tuple(map(float, xy.split(","))) for xy in branch.attrib["points"].split()]
            endpoints.extend((points[0], points[-1]))
    baseline = max(point[terminal_axis] for point in endpoints)
    leaves = sorted(point[1 - terminal_axis] for point in endpoints if point[terminal_axis] == baseline)

    coord = ("x", "y")[1 - terminal_axis]
    item_centers = {
        node.text: float(node.attrib[coord]) for node in svg.iter()
        if node.tag.endswith("}text") and node.text in ordered_ids
    }
    group_centers = [
        float(np.mean([item_centers[item_id] for item_id, _ in items]))
        for _, items in groupby(zip(ordered_ids, groups), key=lambda pair: pair[1])
    ]
    # SVG branch points are written to 0.1 px precision, while labels keep full precision.
    np.testing.assert_allclose(leaves, group_centers, atol=0.05, rtol=0)
    return len(leaves), float(np.max(np.abs(np.asarray(leaves) - group_centers)))


def main(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    row_ids = [f"r{i}" for i in range(6)]
    column_ids = [f"c{i}" for i in range(5)]
    matrix = pd.DataFrame(
        np.random.default_rng(22).uniform(0, 8, (6, 5)), index=row_ids, columns=column_ids,
    )
    # Series indices are source IDs. Shuffle their storage order to show ID alignment.
    row_groups = pd.Series(["B", "C", "A", "C", "A", "C"], index=row_ids).sample(frac=1, random_state=3)
    column_groups = pd.Series(["Y", "X", "Y", "X", "X"], index=column_ids).sample(frac=1, random_state=4)
    row_order, column_order = ["r2", "r4", "r0", "r1", "r3", "r5"], ["c1", "c3", "c4", "c0", "c2"]
    row_color, column_color = "#bc3c29", "#0072b5"
    plot = ts.Heatmap(
        matrix, row_split=row_groups, column_split=column_groups,
        row_order=row_order, column_order=column_order, ordering=None,
        cluster_rows=False, cluster_columns=False, z_score=False, symmetric=False,
        row_gap=[2, 5], column_gap=4, row_dend_gp={"col": row_color}, column_dend_gp={"col": column_color},
        show_row_names=True, show_column_names=True, column_names_rot=0,
        show_heatmap_legend=False, use_raster=False, dpi=100, width_mm=60, height_mm=70,
    )
    figure = output / "group-trees.svg"
    plot.save(figure)
    row = ts.algorithm_result(plot, "row")
    column = ts.algorithm_result(plot, "col")
    row_labels = row.labels.loc[list(row.ordered_ids)].tolist()
    column_labels = column.labels.loc[list(column.ordered_ids)].tolist()
    assert list(row.ordered_ids) == row_order and list(column.ordered_ids) == column_order
    assert row_labels == ["A", "A", "B", "C", "C", "C"] and column_labels == ["X", "X", "X", "Y", "Y"]
    assert plot.render_report["dendrograms"]["row"]["mode"] == "groups"
    assert plot.render_report["dendrograms"]["col"]["mode"] == "groups"
    assert ts.row_dend(plot) is None and ts.column_dend(plot) is None

    svg = ET.parse(figure).getroot()
    row_count, row_error = check_group_centers(svg, row_color, 0, row_order, row_labels)
    column_count, column_error = check_group_centers(svg, column_color, 1, column_order, column_labels)
    report = {
        "tilesig_version": ts.__version__, "row_ids": row.ordered_ids, "column_ids": column.ordered_ids,
        "row_labels": row_labels, "column_labels": column_labels,
        "row_leaf_count": row_count, "column_leaf_count": column_count,
        "max_center_error_px": max(row_error, column_error),
    }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    main(parser.parse_args().output_dir)

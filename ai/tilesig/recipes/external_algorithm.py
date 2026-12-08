"""Bind an external result by IDs and check the actual ordered display."""

import argparse
import json
from pathlib import Path

import pandas as pd
import tilesig as ts


def main(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    matrix = pd.DataFrame(
        [[1, 2, 2], [6, 8, 7], [2, 1, 1], [8, 9, 7]],
        index=["r1", "r2", "r3", "r4"], columns=["t1", "t2", "t3"],
    )
    # External arrays are indexed in that workflow's source order.
    external_ids = ["r3", "r1", "r4", "r2"]
    external = ts.AlgorithmResult.from_order(
        [2, 3, 0, 1], external_ids, labels=["low", "low", "high", "high"], method="synthetic external partition",
    )
    plot = ts.Heatmap(
        matrix, ordering=None, z_score=False, cluster_rows=False, cluster_columns=False,
        row_dendrogram="groups", column_dendrogram="none", show_row_names=True,
        show_column_names=True, column_names_rot=0, width_mm=45, height_mm=38, dpi=100,
    )
    ts.bind_algorithm(plot, "row", external)
    plot.save(output / "external.svg")

    bound = ts.algorithm_result(plot, "row")
    positions = ts.row_order(plot)
    display_ids = matrix.index[positions].tolist()
    assert bound.item_ids == tuple(matrix.index)
    assert list(bound.ordered_ids) == display_ids == ["r4", "r2", "r3", "r1"]
    ordered_labels = bound.labels.loc[display_ids].tolist()
    assert ordered_labels == ["high", "high", "low", "low"]
    assert ts.row_dend(plot) is None
    report = {
        "tilesig_version": ts.__version__, "external_source_ids": external.item_ids,
        "aligned_source_ids": bound.item_ids, "ordered_ids": bound.ordered_ids,
        "display_ids": display_ids, "source_positions": positions.tolist(), "ordered_labels": ordered_labels,
    }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    main(parser.parse_args().output_dir)

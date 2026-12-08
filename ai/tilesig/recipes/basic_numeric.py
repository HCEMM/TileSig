"""Render a named numeric matrix on its original value scale."""

import argparse
import json
from pathlib import Path

import pandas as pd
import tilesig as ts


def main(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    matrix = pd.DataFrame(
        [[0, 2, 4, 8], [1, 3, 2, 4], [8, 6, 4, 1]],
        index=["gene-a", "gene-b", "gene-c"],
        columns=["sample-1", "sample-2", "sample-3", "sample-4"],
    )
    plot = ts.Heatmap(
        matrix, ordering=None, cluster_rows=False, cluster_columns=False,
        row_dendrogram="none", column_dendrogram="none",
        z_score=False, col="viridis", symmetric=False, vmin=0, vmax=8,
        name="Raw signal", width_mm=58, height_mm=32, dpi=100,
        show_row_names=True, show_column_names=True, column_names_rot=0,
        cell_labels=True, number_format="%.0f",
    )
    for extension in ("png", "svg", "pdf"):
        plot.save(output / f"numeric.{extension}")

    row_ids = matrix.index[ts.row_order(plot)].tolist()
    column_ids = matrix.columns[ts.column_order(plot)].tolist()
    assert row_ids == matrix.index.tolist()
    assert column_ids == matrix.columns.tolist()
    assert (plot.vmin, plot.vmax, plot.z_score) == (0, 8, False)
    report = {
        "tilesig_version": ts.__version__, "row_ids": row_ids, "column_ids": column_ids,
        "display_range": [float(plot.vmin), float(plot.vmax)], "z_score": plot.z_score,
    }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    main(parser.parse_args().output_dir)

"""Compare per-axis automatic dendrograms with an order-preserving override."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import tilesig as ts


def modes(plot):
    branches = plot.render_report["dendrograms"]
    return {"row": branches["row"]["mode"], "column": branches["col"]["mode"]}


def main(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    matrix = pd.DataFrame(
        np.random.default_rng(17).normal(size=(101, 99)),
        index=[f"feature-{i:03d}" for i in range(101)], columns=[f"sample-{i:03d}" for i in range(99)],
    )
    options = dict(
        z_score=False, use_gpu=False, random_state=17,
        show_row_names=False, show_column_names=False,
        width_mm=45, height_mm=43, dpi=100, use_raster=True,
    )
    auto = ts.Heatmap(matrix, **options)
    override = ts.Heatmap(matrix, row_dendrogram="items", item_dendrogram_order="preserve", **options)

    auto.save(output / "auto.svg")
    override.save(output / "items.svg")
    assert modes(auto) == {"row": "none", "column": "items"}
    assert modes(override) == {"row": "items", "column": "items"}
    # Check source-position order on both axes, irrespective of tree visibility.
    row_unchanged = np.array_equal(ts.row_order(auto), ts.row_order(override))
    column_unchanged = np.array_equal(ts.column_order(auto), ts.column_order(override))
    assert row_unchanged and column_unchanged
    assert np.array_equal(np.sort(ts.row_order(override)), np.arange(101))
    assert np.array_equal(np.sort(ts.column_order(override)), np.arange(99))
    no_scientific_linkages = all(
        ts.row_dend(plot) is None and ts.column_dend(plot) is None for plot in (auto, override)
    )
    assert no_scientific_linkages
    report = {
        "tilesig_version": ts.__version__, "shape": list(matrix.shape),
        "auto_modes": modes(auto), "override_modes": modes(override),
        "row_order_unchanged": row_unchanged, "column_order_unchanged": column_unchanged,
        "scientific_linkages_absent": no_scientific_linkages,
    }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    main(parser.parse_args().output_dir)

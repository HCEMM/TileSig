"""Check how a source-ID permutation changes fixed-bin means."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import tilesig as ts


def main(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    matrix = pd.DataFrame({"signal": [0.0, 10.0, 1.0, 11.0]}, index=["a", "b", "c", "d"])
    order = ["a", "c", "b", "d"]
    before = ts.prepare_block_summary(matrix, block_shape=(2, 1), threshold=5)
    after = ts.prepare_block_summary(matrix, block_shape=(2, 1), threshold=5, row_order=order)
    whole_before = ts.prepare_block_summary(matrix, block_shape=(4, 1))
    whole_after = ts.prepare_block_summary(matrix, block_shape=(4, 1), row_order=order)

    np.testing.assert_array_equal(before.means, [[5.0], [6.0]])
    np.testing.assert_array_equal(after.means, [[0.5], [10.5]])
    np.testing.assert_array_equal(after.measured, [[2], [2]])
    np.testing.assert_array_equal(after.hits, [[0], [2]])
    assert after.row_bounds == ((0, 2), (2, 4))
    assert whole_before.means.iat[0, 0] == whole_after.means.iat[0, 0] == 5.5

    for filename, summary in (("before.svg", before), ("after.svg", after)):
        figure = ts.block_heatmap(
            summary, view="both", show_counts=True, width_mm=32, height_mm=24, dpi=100,
            mean_options={"vmin": 0, "vmax": 11, "name": "Mean signal"},
        )
        figure.save(output / filename)
    report = {
        "tilesig_version": ts.__version__, "row_order_after": order,
        "before": before.means.to_numpy().tolist(), "after": after.means.to_numpy().tolist(),
        "whole_block_before": float(whole_before.means.iat[0, 0]),
        "whole_block_after": float(whole_after.means.iat[0, 0]),
        "row_bounds": after.row_bounds, "measured": after.measured.to_numpy().tolist(),
        "hits_strictly_above_5": after.hits.to_numpy().tolist(),
    }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    main(parser.parse_args().output_dir)

"""Keep a CSR matrix sparse and verify bounded source reads and ownership."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy import sparse
import tilesig as ts


def main(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    shape = (40, 47)
    rows = [0, 1, 12, 21, 39]
    columns = [0, 12, 7, 23, 46]
    matrix = sparse.csr_matrix((np.array([9, 3, 7, 6, 8], dtype=np.float32), (rows, columns)), shape=shape)
    source = ts.as_matrix_source(
        matrix, row_names=[f"feature-{i}" for i in range(shape[0])],
        column_names=[f"observation-{i}" for i in range(shape[1])], block_bytes=2_048,
    )
    # The caller keeps the source open for plotting and closes it afterwards.
    with source:
        try:
            source.read()
        except MemoryError:
            assert source.read_calls == 0
        else:
            raise AssertionError("the whole source unexpectedly fit the read budget")

        plot = ts.SourceHeatmap(
            source, row_order=np.arange(shape[0] - 1, -1, -1), row_cluster=False, col_cluster=False,
            row_dendro=False, col_dendro=False, z_score=False,
            vmin=0, vmax=9, symmetric=False, cmap="viridis", rasterized=True,
            show_rownames=False, show_colnames=False, width_mm=60, height_mm=50, dpi=100,
            workspace_bytes=4 * 1024**2,
        )
        for extension in ("png", "svg", "pdf"):
            plot.save(output / f"bounded.{extension}")

        leading_ids = [source.index[ts.row_order(plot)[0]], source.columns[ts.column_order(plot)[0]]]
        assert leading_ids == ["feature-39", "observation-0"]
        assert plot.memory_report["path"] == "bounded source"
        assert 0 < source.max_read_cells <= source.max_block_cells < np.prod(shape)
        assert not source.closed
        caller_value = float(source.read([0], [0])[0, 0])
        assert caller_value == 9
    assert source.closed
    report = {
        "tilesig_version": ts.__version__, "render_path": plot.memory_report["path"],
        "leading_ids": leading_ids, "blocked_full_read": True,
        "block_cell_limit": source.max_block_cells, "max_read_cells": source.max_read_cells,
        "caller_read_after_render": caller_value, "caller_closed_on_exit": source.closed,
    }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    main(parser.parse_args().output_dir)

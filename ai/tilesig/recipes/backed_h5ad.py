"""Select and render a synthetic backed H5AD as genes by cells."""

import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import tilesig as ts


def main(output: Path) -> None:
    if importlib.util.find_spec("anndata") is None:
        raise SystemExit("This recipe requires the TileSig h5ad extra (anndata).")
    import anndata as ad

    output.mkdir(parents=True, exist_ok=True)
    path = output / "synthetic.h5ad"
    # AnnData stores cells by genes. TileSig's source puts genes on rows.
    fixture = ad.AnnData(
        X=np.arange(20, dtype=np.float32).reshape(5, 4),
        obs=pd.DataFrame(index=[f"c{i}" for i in range(5)]),
        var=pd.DataFrame(index=[f"g{i}" for i in range(4)]),
    )
    fixture.write_h5ad(path)
    with ts.H5Data(path, backed="r") as dataset:
        owner = dataset.adata
        assert owner.isbacked and owner.file.is_open
        genes, cells = ["g3", "g0"], ["c4", "c1", "c3"]
        source = dataset.matrix_source(genes=genes, cells=cells, block_bytes=512)
        selected = source.read()  # This selected 2 x 3 tile fits its read budget.
        np.testing.assert_array_equal(selected, [[19, 7, 15], [16, 4, 12]])
        assert source.index.tolist() == genes and source.columns.tolist() == cells
        plot = ts.SourceHeatmap(
            source, row_cluster=False, col_cluster=False, z_score=False,
            vmin=0, vmax=19, symmetric=False, row_dendro=False, col_dendro=False,
            show_rownames=True, show_colnames=True, width_mm=45, height_mm=30, dpi=100,
            workspace_bytes=4 * 1024**2,
        )
        plot.save(output / "h5ad.svg")
        gene_ids = source.index[ts.row_order(plot)].tolist()
        cell_ids = source.columns[ts.column_order(plot)].tolist()
        assert gene_ids == genes and cell_ids == cells
        assert plot.memory_report["path"] == "bounded source"
    assert not owner.file.is_open
    try:
        source.read([0], [0])
    except ValueError as exc:
        assert "closed" in str(exc)
    else:
        raise AssertionError("the backed source remained readable after its owner closed")
    report = {
        "tilesig_version": ts.__version__, "shape": list(selected.shape), "gene_ids": gene_ids,
        "cell_ids": cell_ids, "selected_values": selected.tolist(),
        "owner_closed": not owner.file.is_open, "read_after_close_rejected": True,
    }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    main(parser.parse_args().output_dir)

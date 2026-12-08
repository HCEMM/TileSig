"""Reuse prepared state across visual views and inspect a passive export bundle."""

import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from PIL import Image
import tilesig as ts


def main(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    matrix = pd.DataFrame(
        [[0.0, 1.0, 3.0], [4.0, 5.0, 7.0], [0.0, 2.0, 6.0]],
        index=["g1", "g2", "g3"], columns=["s1", "s2", "s3"],
    )
    prepared = ts.prepare_heatmap(
        matrix, ordering=None, row_order=["g3", "g1", "g2"], cluster_rows=False, cluster_columns=False,
        z_score=False, use_gpu=False, vmin=0, vmax=7, symmetric=False,
        row_dendrogram="none", column_dendrogram="none", width_mm=45, height_mm=33, dpi=100,
    )
    first = prepared.heatmap(col="viridis")
    second = prepared.heatmap(col="magma")
    for plot, filename in ((first, "viridis.png"), (second, "magma.png")):
        plot.save(output / filename)
    np.testing.assert_array_equal(ts.row_order(first), ts.row_order(second))
    np.testing.assert_array_equal(ts.column_order(first), ts.column_order(second))
    assert prepared.retained_bytes > 0 and prepared.report["views_share_numeric_storage"]
    with Image.open(output / "viridis.png") as a, Image.open(output / "magma.png") as b:
        assert a.size == b.size
        views_differ = not np.array_equal(np.asarray(a), np.asarray(b))
    assert views_differ
    try:
        prepared.heatmap(z_score=True)
    except ValueError as exc:
        assert "visual-only" in str(exc)
    else:
        raise AssertionError("a scientific option was accepted as a visual override")

    path = ts.export_bundle(
        second, output / "reproduction.zip", include_data=False,
        source_metadata={"dataset": "literal synthetic 3 by 3 fixture"}, overwrite=True,
        max_metadata_bytes=2 * 1024**2,
    )
    verified = ts.verify_bundle(path, max_bytes=4 * 1024**2, max_members=30)
    reproduction = verified["reproduction"]
    assert verified["integrity_verified"] and verified["data_included"] is False
    assert reproduction["automatic_reconstruction"] is False
    assert any("original data" in requirement for requirement in reproduction["requirements"])
    with ZipFile(path) as archive:
        order = json.loads(archive.read("panels/0000/order.json"))
        assert all(f"images/heatmap.{extension}" in archive.namelist() for extension in ("png", "pdf", "svg"))
        assert not any(name.endswith(".npy") for name in archive.namelist())
    assert order["row"]["display_ids"] == ["g3", "g1", "g2"]
    assert order["col"]["display_ids"] == list(matrix.columns)
    report = {
        "tilesig_version": ts.__version__, "display_ids": order["row"]["display_ids"],
        "visual_views_differ": views_differ, "scientific_override_rejected": True,
        "views_share_numeric_storage": prepared.report["views_share_numeric_storage"],
        "integrity_verified": verified["integrity_verified"], "data_included": verified["data_included"],
        "automatic_reconstruction": reproduction["automatic_reconstruction"],
        "reproduction_requirements": reproduction["requirements"],
    }
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    main(parser.parse_args().output_dir)

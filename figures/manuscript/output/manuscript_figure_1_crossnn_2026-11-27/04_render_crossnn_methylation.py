"""Draw continuous methylation at the top positive-weight CpGs of each class."""

import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import tilesig as ts
from tilesig.diagonal import diagonal_order


WORK = Path(__file__).resolve().parent
INPUTS = WORK / "figure1_inputs"
GALLERY = WORK.parents[1] / "docs/book_gallery_en/tcga/provenance.json"
INK = "#17354F"
BLOCK_SHAPE = (1, 15)


def main():
    with np.load(INPUTS / "methylation_preview_data.npz") as source:
        beta = source["beta"]
        row_groups = source["marker_Dx"]
        column_groups = source["sample_Dx"]
        probes = source["probe_id"]
        samples = source["sample_id"]
        ranks = source["positive_rank"]
        weights = source["crossnn_weight"]
    if beta.shape != (len(row_groups), len(column_groups)):
        raise ValueError("The marker matrix and class annotations have different axes")
    if not np.isfinite(beta).all() or beta.min() < 0 or beta.max() > 1:
        raise ValueError("Expected finite original methylation beta values from 0 to 1")
    if set(row_groups) != set(column_groups) or len(np.unique(samples)) != len(samples):
        raise ValueError("Expected the same marker and sample classes with distinct sample IDs")
    if set(np.unique(row_groups, return_counts=True)[1]) != {10}:
        raise ValueError("Expected ten ranked marker rows in each class")
    if set(np.unique(column_groups, return_counts=True)[1]) != {45}:
        raise ValueError("Expected forty-five training samples in each class")

    config = ts.HeatmapConfig()
    _, column_order, _, _, ordering = diagonal_order(
        beta, row_groups, column_groups, continuous=True,
        random_state=config.random_state, max_bytes=config.max_clustering_bytes,
    )
    sample_classes = column_groups[column_order]
    class_order = list(dict.fromkeys(sample_classes))
    class_rank = {name: rank for rank, name in enumerate(class_order)}
    # Keep a shared tumor class sequence while retaining the weight rank within marker sets.
    row_order = np.lexsort((ranks, [class_rank[name] for name in row_groups]))
    marker_classes = row_groups[row_order]
    ordered = beta[np.ix_(row_order, column_order)]
    summary = ts.prepare_block_summary(
        ordered, block_shape=BLOCK_SHAPE, row_groups=marker_classes, column_groups=sample_classes,
    )
    expected = ordered.reshape(len(row_order), -1, BLOCK_SHAPE[1]).mean(axis=2)
    np.testing.assert_allclose(summary.means.to_numpy(), expected, atol=2e-15, rtol=0)
    np.testing.assert_equal(summary.measured.to_numpy(), BLOCK_SHAPE[1])
    for start, stop in summary.column_bounds:
        np.testing.assert_equal(sample_classes[start:stop], sample_classes[start])

    tcga_colors = json.loads(GALLERY.read_text())["categorical_palettes"]["Tumour type"]
    aliases = {"CO-READ": "COAD", "MELAN": "SKCM"}
    colors = {name: tcga_colors[aliases.get(name, name)] for name in class_order}
    labels = ts.anno_block(
        summary.column_groups, colors={name: "#ffffff" for name in class_order},
        labels={name: name for name in class_order},
        labels_gp={"col": INK, "fontsize": 7.5}, labels_rot=45,
    )
    top = ts.HeatmapAnnotation(
        Type=labels, Training_class=ts.anno_simple(summary.column_groups, col=colors),
        annotation_height=[10, 2.2], gap=.4, show_legend=False, show_annotation_name=False,
    )
    left = ts.HeatmapAnnotation(
        df=pd.DataFrame({"Marker class": summary.row_groups}), col={"Marker class": colors},
        which="row", show_legend=False, show_annotation_name=False, simple_anno_size=2.2,
    )
    anchors = [0.0, 0.6, 1.0]
    palette = ["#397F99", "#FFFFFF", "#D76E08"]
    plot = ts.block_heatmap(
        summary, col=ts.colorRamp2(anchors, palette), name="Mean methylation β",
        column_title="CrossNN methylation markers", column_title_gp={"fontsize": 16, "col": INK, "fontface": "bold"},
        row_title_rot=0, row_title_gp={"fontsize": 8, "col": INK},
        top_annotation=top, left_annotation=left, width=235, height=181, dpi=230,
        row_gap=.7, column_gap=.65, cluster_border_width=0, rasterized=True, use_gpu=False,
        heatmap_legend_param={"at": anchors, "labels": ["0", "0.6", "1"]},
    )
    render_times = {}
    for fmt in ("pdf", "png"):
        start = perf_counter()
        plot.save(WORK / f"figure1_methylation_preview.{fmt}")
        render_times[fmt] = perf_counter() - start

    pd.DataFrame({
        "row": np.arange(1, len(row_order) + 1), "marker_Dx": marker_classes,
        "positive_rank": ranks[row_order], "probe_id": probes[row_order],
        "crossnn_weight": weights[row_order],
    }).to_csv(INPUTS / "methylation_preview_row_order.tsv", sep="\t", index=False)
    pd.DataFrame({
        "column": np.arange(1, len(column_order) + 1), "training_Dx": sample_classes,
        "sample_id": samples[column_order], "display_block": np.arange(len(column_order)) // BLOCK_SHAPE[1] + 1,
    }).to_csv(INPUTS / "methylation_preview_sample_order.tsv", sep="\t", index=False)
    report = {
        "source_shape": list(beta.shape), "unique_probes": len(np.unique(probes)),
        "display_shape": list(summary.means.shape), "block_shape": list(BLOCK_SHAPE),
        "class_order": class_order, "native_sample_ordering": ordering,
        "methylation_scale": {"anchors": anchors, "colors": palette},
        "class_colors": colors, "render_seconds_by_format": render_times,
    }
    (INPUTS / "methylation_preview_render.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Verified and rendered {beta.shape[0]} CpG rows × {beta.shape[1]} samples: {render_times}")


if __name__ == "__main__":
    main()

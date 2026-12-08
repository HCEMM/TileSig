"""Render block-mean views from prepared TCGA, Capper and lung multiome matrices."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import tilesig as ts


ROOT = Path(__file__).resolve().parents[2]
GALLERY = ROOT / "docs/book_gallery_en"
VALIDATION = ROOT / "validation"
FORMATS = ("png", "svg", "pdf")
TITLE = {"fontsize": 12, "fontface": "bold"}
LEGEND = {"title_gp": {"fontsize": 9, "fontface": "bold"}, "labels_gp": {"fontsize": 8}}
LUNG_SAMPLES_TITLE = "Lung samples · block mean z-score"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def prepared_blocks(path, row_groups, column_groups, block_shape, orders=None):
    matrix = np.load(path, mmap_mode="r", allow_pickle=False)
    assert matrix.shape == (len(row_groups), len(column_groups))
    with ts.as_matrix_source(matrix) as source:
        if orders is None:
            rr, cc = (np.arange(size) for size in matrix.shape)
            ordered = source
        else:
            rr, cc = orders
            for order, extent in zip(orders, matrix.shape):
                np.testing.assert_array_equal(np.sort(order), np.arange(extent))
            ordered = source.subset(rr, cc)
        rows, columns = row_groups[rr], column_groups[cc]
        summary = ts.prepare_block_summary(
            ordered, block_shape=block_shape, row_groups=rows, column_groups=columns,
        )
    means = summary.means.to_numpy()
    assert int(summary.measured.to_numpy().sum()) == matrix.size
    assert np.isfinite(means).all()
    for bounds, groups, max_size in zip(
        (summary.row_bounds, summary.column_bounds), (rows, columns), block_shape,
    ):
        assert bounds[0][0] == 0 and bounds[-1][1] == len(groups)
        assert all(a[1] == b[0] for a, b in zip(bounds, bounds[1:]))
        for start, stop in bounds:
            assert 0 < stop - start <= max_size and np.all(groups[start:stop] == groups[start])
    for i in np.linspace(0, means.shape[0] - 1, 9, dtype=int):
        a, b = summary.row_bounds[i]
        for j in np.linspace(0, means.shape[1] - 1, 9, dtype=int):
            c, d = summary.column_bounds[j]
            block = matrix[np.ix_(rr[a:b], cc[c:d])]
            np.testing.assert_allclose(means[i, j], block.mean(dtype=np.float64),
                                       atol=5e-12, rtol=0)
    metadata = dict(source_matrix=path.name, source_shape=list(matrix.shape),
                    max_block_shape=list(block_shape), display_shape=list(means.shape),
                    values_contributing=int(matrix.size), independently_checked_blocks=81,
                    statistic="Arithmetic mean of every value in each contiguous group-bounded block.",
                    source_order_preserved=True)
    return summary, metadata


def track(groups, name, colors, *, which, size, legend=False):
    return ts.HeatmapAnnotation(
        df=pd.DataFrame({name: groups}), col={name: colors}, which=which,
        show_legend=legend, show_annotation_name=False, simple_anno_size=size,
        annotation_legend_param={name: {**LEGEND, "ncol": 2}},
    )


def block_plot(summary, palette, *, title, name, size, gaps, top, left=None,
               show_row_titles=True, ticks=None):
    legend = {**LEGEND, "at": palette["anchors"] if ticks is None else ticks}
    return ts.block_heatmap(
        summary, view="mean",
        col=ts.colorRamp2(palette["anchors"], palette["colors"], space=palette.get("space", "LAB")),
        name=name, column_title=title, column_title_gp=TITLE,
        top_annotation=top, left_annotation=left,
        width=size[0], height=size[1], dpi=200, row_gap=gaps[0], column_gap=gaps[1],
        row_title=None if show_row_titles else "", row_title_rot=0,
        row_title_gp={"fontsize": 8}, cluster_border_width=0, rasterized=True, use_gpu=False,
        heatmap_legend_param=legend,
    )


def save(plot, dataset, stem, metadata):
    target = GALLERY / dataset
    hashes = {}
    for fmt in FORMATS:
        path = target / f"{stem}.{fmt}"
        plot.save(path)
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    metadata["figure_sha256"] = hashes
    (target / "block_mean.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(dataset, "block means verified and exported", flush=True)


def tcga():
    work = VALIDATION / "gallery_tcga_2026-11-13/prepared"
    meta = read_json(GALLERY / "tcga/provenance.json")
    genes = pd.read_csv(work / "genes.tsv", sep="\t")["gene_leiden"].to_numpy()
    samples = pd.read_csv(work / "samples.tsv", sep="\t")["tumour_type"].to_numpy()
    orders = tuple(np.load(work / f"{axis}_order.npy") for axis in ("row", "column"))
    summary, checked = prepared_blocks(work / "zscore.npy", genes, samples, (16, 16), orders)
    palette = meta["palette"]
    colors = meta["categorical_palettes"]
    plot = block_plot(
        summary, palette, title="TCGA expression · block mean z-score", name="Mean z-score",
        size=(245, 207), gaps=(.65, .57),
        top=track(summary.column_groups, "Tumour type", colors["Tumour type"],
                  which="column", size=3, legend=True),
    )
    save(plot, "tcga", "tcga_block_mean", {**checked, "palette": palette})


def capper():
    work = VALIDATION / "capper_showcase_2026-11-16/prepared"
    meta = read_json(GALLERY / "capper/provenance.json")
    probes = pd.read_csv(work / "communities.tsv", sep="\t")["probe_leiden"].to_numpy()
    samples = pd.read_csv(work / "samples.tsv", sep="\t")["Dx"].to_numpy()
    orders = tuple(np.load(work / f"{axis}_order.npy") for axis in ("row", "column"))
    summary, checked = prepared_blocks(work / "beta.npy", probes, samples, (128, 4), orders)
    palette = meta["palette"]
    plot = block_plot(
        summary, palette, title="Capper methylation · block mean beta values", name="Mean beta",
        size=(245, 207), gaps=(.67, .27), show_row_titles=False,
        top=track(summary.column_groups, "Source Dx", meta["dx_colors"], which="column", size=3),
        left=track(summary.row_groups, "CpG Leiden", meta["community_colors"],
                   which="row", size=3, legend=True),
    )
    save(plot, "capper", "capper_block_mean", {**checked, "palette": palette})


def nsclc_multiome():
    work = VALIDATION / "nsclc_multiome_heatmaps_2026-11-16"
    meta = read_json(work / "metadata.json")
    genes = pd.read_csv(work / "gene_order.tsv", sep="\t")["gene_Leiden"].to_numpy()
    cells = pd.read_csv(work / "cell_order.tsv.gz", sep="\t")["CellType"].to_numpy()
    plots, panels = [], {}
    for assay, limits in (("RNA", [-1.5, 0, 1.5]), ("GeneScore", [-1, 0, .5])):
        summary, checked = prepared_blocks(work / f"{assay}_zscore.npy", genes, cells, (16, 128))
        palette = {"anchors": limits, "colors": ["#0000FF", "#FFFFFF", "#FF0000"], "space": "RGB"}
        plots.append(block_plot(
            summary, palette, title=assay, name=f"{assay} mean z-score",
            size=(108, 113), gaps=(.48, .4), ticks=[-1, -.5, 0, .5] if assay == "GeneScore" else None,
            top=track(summary.column_groups, "Cell type", meta["class_palette"],
                      which="column", size=2.7, legend=assay == "RNA"),
        ))
        panels[assay] = {**checked, "palette": palette}
    np.testing.assert_array_equal(plots[0].df.index, plots[1].df.index)
    np.testing.assert_array_equal(plots[0].df.columns, plots[1].df.columns)
    figure = ts.HeatmapList(
        *plots, gap_mm=7, padding_mm=3,
        column_title=LUNG_SAMPLES_TITLE,
        column_title_gp={"fontsize": 15, "fontface": "bold"},
    )
    save(figure, "nsclc_multiome", "RNA_GeneScore_block_mean", {"panels": panels})


if __name__ == "__main__":
    renderers = {"tcga": tcga, "capper": capper, "nsclc_multiome": nsclc_multiome}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=renderers)
    renderers[parser.parse_args().dataset]()

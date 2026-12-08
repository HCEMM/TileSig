"""Compare local order and dendrogram display
Synthetic data only; arbitrary units, no scientific inference.
"""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage, leaves_list, optimal_leaf_ordering
from scipy.spatial.distance import pdist
import tilesig as ts

def sensors():
    rng = np.random.default_rng(17021)
    t = np.linspace(0, 2*np.pi, 20)
    phase = np.linspace(0, np.pi, 12)
    values = np.sin(t[None, :] + phase[:, None]) + rng.normal(0, .12, (12,20))
    return pd.DataFrame(values, index=[f"Sensor {i+1:02}" for i in range(12)],
                        columns=[f"T{i:02}" for i in range(20)])

def materials():
    rng = np.random.default_rng(17022)
    profiles = np.array([[1.5,1.,-.8,-1.],[-1.,-.6,1.4,.9],[.1,1.2,.2,-1.1]])
    values = np.repeat(profiles, 6, axis=0)
    values = np.repeat(values, 3, axis=1) + rng.normal(0,.18,(18,12))
    return pd.DataFrame(values, index=[f"Batch {i+1:02}" for i in range(18)],
                        columns=[f"Test {i+1:02}" for i in range(12)])

def heatmap(values, **options):
    defaults = dict(z_score=False, row_cluster=False, col_cluster=False,
        use_gpu=False, width=105, height=78, dpi=150, random_state=17,
        auto_dendrogram_max_items=0,
        row_names_gp={"fontsize":8}, column_names_gp={"fontsize":8},
        cluster_border_width=0, name="Response",
        col=ts.colorRamp2([-2,0,2],["#2166ac","#ffffff","#b2182b"]),
        heatmap_legend_param={"title_gp":{"fontsize":9},"labels_gp":{"fontsize":8}})
    defaults.update(options)
    for alias, native in [("cluster_rows","row_cluster"),("cluster_columns","col_cluster")]:
        if alias in options:defaults.pop(native,None)
    palette = defaults.get("col")
    if isinstance(palette, ts.ColorMapping) and not palette.is_categorical:
        defaults.setdefault("vmin",float(palette.breaks[0]))
        defaults.setdefault("vmax",float(palette.breaks[-1]))
    return ts.Heatmap(values, **defaults)

plots = {}
records = {}

rng = np.random.default_rng(17031)
row_groups = np.repeat(["A", "B"], 12)
column_groups = np.repeat(["A", "B"], 9)
row_phase = rng.permutation(np.tile(np.linspace(-1.2, 1.2, 12), 2))
column_phase = rng.permutation(np.tile(np.linspace(-1.2, 1.2, 9), 2))
response = 2.0 + 1.25 * np.cos(row_phase[:, None] - column_phase)
response += 1.15 * (row_groups[:, None] == column_groups)
response += rng.normal(0, .06, response.shape)
values = pd.DataFrame(response, index=[f"R{i:02}" for i in range(24)],
    columns=[f"C{i:02}" for i in range(18)])

common = dict(z_score=False, width=91, height=68, dpi=200, use_gpu=False,
    show_row_names=False, show_column_names=False, row_title="", random_state=17,
    col=ts.colorRamp2([0., 2.5, 5.], ["#f1f6f5", "#8abbb2", "#1f6f5f"]),
    vmin=0., vmax=5., name="Response (a.u.)", row_dend_width=10,
    column_dend_height=9, row_dend_gp={"col":"#444444", "lwd":.65},
    column_dend_gp={"col":"#444444", "lwd":.65},
    column_title_gp={"fontsize":11, "fontface":"bold", "col":"#171717"})
split = dict(row_split=row_groups, column_split=column_groups,
    row_gap=1.5, column_gap=1.5)
for number, mode, title in [(1, "input", "Source order within blocks"),
                            (2, "svd", "Local SVD within blocks"),
                            (3, "hierarchical", "Ward hierarchy within blocks")]:
    plots[f"{number:02}_split_{mode}"] = ts.Heatmap(values, **common, **split,
        within_block_order=mode, column_title=title)
plots["04_split_full_preserve"] = ts.Heatmap(values, **common, **split,
    within_block_order="svd", split_dendrogram="full", item_dendrogram_order="preserve",
    column_title="Local SVD with full item trees")

unsplit = values.iloc[:15, :12]
plots["05_unsplit_hidden"] = ts.Heatmap(unsplit, **common,
    row_dendrogram="none", column_dendrogram="none", column_title="SVD with trees hidden")
plots["06_unsplit_preserve"] = ts.Heatmap(unsplit, **common,
    item_dendrogram_order="preserve", column_title="SVD with order-preserving trees")
plots["07_unsplit_tree"] = ts.Heatmap(unsplit, **common, row_split=1, column_split=1,
    clustering_method_rows="complete", clustering_method_columns="complete",
    item_dendrogram_order="tree", column_title="Order from a complete-linkage tree")

columns = np.linspace(-1.6, 1.6, 101)
rows = np.linspace(-1.6, 1.6, 99)
boundary = pd.DataFrame(2.5 + np.cos(rows[:, None] - columns),
    index=[f"R{i:03}" for i in range(99)], columns=[f"C{i:03}" for i in range(101)])
plots["08_automatic_threshold"] = ts.Heatmap(boundary, **common, use_raster=True,
    column_title="Only the row tree at 99 × 101")

def describe(view, matrix):
    row_positions, column_positions = ts.row_order(view), ts.column_order(view)
    ts.width(view)  # Realise the native layout and its dendrogram report.
    return dict(row_ids=matrix.index[row_positions].tolist(),
        column_ids=matrix.columns[column_positions].tolist(),
        within_block_order=view.render_report.get("within_block_order", {}),
        dendrograms=view.render_report.get("dendrograms", {}))

for key, view in plots.items():
    matrix = boundary if key == "08_automatic_threshold" else unsplit if "unsplit" in key else values
    records[key] = describe(view, matrix)

for axis in ("row_ids", "column_ids"):
    assert records["02_split_svd"][axis] == records["04_split_full_preserve"][axis]
    assert records["05_unsplit_hidden"][axis] == records["06_unsplit_preserve"][axis]
assert records["08_automatic_threshold"]["dendrograms"]["row"]["mode"] == "items"
assert records["08_automatic_threshold"]["dendrograms"]["col"]["mode"] == "none"
assert "adjacency-constrained" in records["04_split_full_preserve"]["dendrograms"]["row"]["representation"]
assert "source tree rotation" in records["07_unsplit_tree"]["dendrograms"]["row"]["representation"]

for key in ("01_split_input", "02_split_svd", "03_split_hierarchical"):
    ids = records[key]
    summary = ts.prepare_block_summary(values, block_shape=(5, 4),
        row_groups=row_groups, column_groups=column_groups,
        row_order=ids["row_ids"], column_order=ids["column_ids"])
    records[key]["grid_means"] = summary.means.to_numpy().tolist()
    records[key]["row_bounds"] = summary.row_bounds
    records[key]["column_bounds"] = summary.column_bounds
    row_index = values.index.get_indexer(ids["row_ids"])
    column_index = values.columns.get_indexer(ids["column_ids"])
    ordered = values.iloc[row_index, column_index].to_numpy()
    records[key]["whole_block_means"] = [
        block.mean() for row_block in np.split(ordered, [12], axis=0)
        for block in np.split(row_block, [9], axis=1)]

input_record, svd_record = records["01_split_input"], records["02_split_svd"]
np.testing.assert_allclose(input_record["whole_block_means"], svd_record["whole_block_means"])
assert not np.allclose(input_record["grid_means"], svd_record["grid_means"])

output = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/"assets"
output.mkdir(parents=True,exist_ok=True)
for key, plot in plots.items():
    for extension in ("png","svg","pdf"):
        plot.save(output / ("02_ts_within_block_order__" + key + "." + extension))
(output/"02_ts_within_block_order__records.json").write_text(json.dumps(records,indent=2)+"\n")

# Place the two native PNGs next to each other without resizing the heatmaps.
from PIL import Image

with (
    Image.open(output / "02_ts_within_block_order__02_split_svd.png") as groups,
    Image.open(output / "02_ts_within_block_order__04_split_full_preserve.png") as items,
):
    gutter = 28
    comparison = Image.new("RGB", (groups.width + gutter + items.width,
                                   max(groups.height, items.height)), "white")
    comparison.paste(groups, (0, 0))
    comparison.paste(items, (groups.width + gutter, 0))
    comparison.save(output / "02_ts_within_block_order_comparison.png")

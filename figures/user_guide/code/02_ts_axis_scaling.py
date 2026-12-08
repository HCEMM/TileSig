"""Compare row and column scaling with native cell labels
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

values = pd.DataFrame(
    [[18., 22., 30., 26.], [55., 52., 48., 46.], [12., 12., 12., 12.], [28., 40., 46., 32.]],
    index=["Bench A", "Bench B", "Bench C", "Bench D"],
    columns=["Warm-up", "Load", "Hold", "Cool"],
)
common = dict(cluster_rows=False, cluster_columns=False, width=55, height=44, dpi=160,
    show_row_dend=False, show_column_dend=False,
    use_gpu=False, row_names_side="left", column_names_rot=0, label_policy="all",
    row_names_gp={"fontsize":9}, column_names_gp={"fontsize":8},
    column_title_gp={"fontsize":11,"fontface":"bold","col":"#17354f"},
    fontsize_number=9, number_color="#132b42", rect_gp={"col":"white","lwd":.65})

z_colors = ts.colorRamp2([-1.6, 0., 1.6], ["#7398c9", "#fcfaf8", "#df9486"])
z_options = dict(common, name="z-score", col=z_colors, vmin=-1.6, vmax=1.6,
    cell_labels=True, number_format="%.2f")
row_z = ts.Heatmap(values, scale="row_zscore", column_title="Row z-score", **z_options)
column_z = ts.Heatmap(values, scale="column_zscore", column_title="Column z-score", **z_options)
plots["zscore"] = ts.HeatmapList(row_z, column_z, gap_mm=6)

range_colors = ts.colorRamp2([0., .5, 1.], ["#f0f7f5", "#a8d5cd", "#5caea0"])
range_options = dict(common, name="0–1 scale", col=range_colors,
    heatmap_legend_param={"at":[0., .5, 1.]})
row_range = ts.Heatmap(values, scale="row_minmax", column_title="Row min–max",
    cell_labels=True, number_format="%.2f", **range_options)
labels = values.astype(object)
labels.loc["Bench A", "Hold"] = "Review"
labels.loc["Bench D", "Cool"] = None
column_range = ts.Heatmap(values, scale="column_minmax", column_title="Column min–max",
    cell_labels=labels, number_format="%.1f", **range_options)
plots["minmax"] = ts.HeatmapList(row_range, column_range, gap_mm=6)

for plot in (row_z, column_z, row_range, column_range):
    ts.prepare(plot)
np.testing.assert_allclose(row_z._matrix_sorted.mean(axis=1), 0., atol=1e-6)
np.testing.assert_allclose(column_z._matrix_sorted.mean(axis=0), 0., atol=1e-6)
np.testing.assert_array_equal(row_range._matrix_sorted[2], 0.)
records["modes"] = [plot.scale for plot in (row_z, column_z, row_range, column_range)]

output = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/"assets"
output.mkdir(parents=True,exist_ok=True)
for key, plot in plots.items():
    for extension in ("png","svg","pdf"):
        plot.save(output / ("02_ts_axis_scaling__" + key + "." + extension))
(output/"02_ts_axis_scaling__records.json").write_text(json.dumps(records,indent=2)+"\n")

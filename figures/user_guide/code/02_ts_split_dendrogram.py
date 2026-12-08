"""Compare group and item dendrograms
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

values = materials()
common = dict(
    ordering=None, row_split=3, column_split=4,
    cluster_rows=linkage(values.to_numpy(), method="complete"),
    cluster_columns=linkage(values.to_numpy().T, method="complete"),
    row_gap=1.5, column_gap=1.5, show_row_names=False, show_column_names=False,
    row_title="", name="Response (a.u.)",
)
larger = dict(row_dend_width=12, column_dend_height=10)
plots["compact"] = heatmap(values, **common, column_title="Group trees · 6 mm bands")
plots["expanded"] = heatmap(
    values, **common, **larger, column_title="Group trees · 12 mm left, 10 mm top"
)
plots["full"] = heatmap(
    values, **common, **larger, split_dendrogram="full",
    column_title="Full item trees · 12 mm left, 10 mm top"
)
row_order = ts.row_order(plots["compact"])
column_order = ts.column_order(plots["compact"])
for plot in plots.values():
    np.testing.assert_array_equal(ts.row_order(plot), row_order)
    np.testing.assert_array_equal(ts.column_order(plot), column_order)
records["row_order"] = row_order.tolist()
records["column_order"] = column_order.tolist()

output = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/"assets"
output.mkdir(parents=True,exist_ok=True)
for key, plot in plots.items():
    for extension in ("png","svg","pdf"):
        plot.save(output / ("02_ts_split_dendrogram__" + key + "." + extension))
(output/"02_ts_split_dendrogram__records.json").write_text(json.dumps(records,indent=2)+"\n")

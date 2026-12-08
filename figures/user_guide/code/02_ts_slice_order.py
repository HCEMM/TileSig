"""Keep a deliberate group sequence or cluster group profiles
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
groups = pd.Series(["Lot 1"]*6+["Lot 2"]*6+["Lot 3"]*6,index=values.index)
for key, enabled in [("supplied",False),("profile",True)]:
    plots[key] = heatmap(values,row_split=groups,row_cluster=True,cluster_row_slices=enabled,
        column_title="Group order: "+key)
    order = ts.row_order(plots[key])
    records[key] = groups.loc[values.index[order]].drop_duplicates().tolist()
assert records["supplied"] != records["profile"]

output = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/"assets"
output.mkdir(parents=True,exist_ok=True)
for key, plot in plots.items():
    for extension in ("png","svg","pdf"):
        plot.save(output / ("02_ts_slice_order__" + key + "." + extension))
(output/"02_ts_slice_order__records.json").write_text(json.dumps(records,indent=2)+"\n")

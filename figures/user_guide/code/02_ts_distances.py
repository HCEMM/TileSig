"""Choose a distance that matches the comparison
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

values = sensors()
for metric in ["euclidean","pearson","spearman","kendall"]:
    plots[metric] = heatmap(values,cluster_rows=True,row_split=1,
        clustering_distance_rows=metric,clustering_method_rows="average",column_title=metric)
def matrix_distance(x):
    low, high = np.quantile(x,[.1,.9],axis=0)
    return pdist(np.clip(x,low,high),metric="euclidean")
plots["robust"] = heatmap(values,cluster_rows=True,row_split=1,
    clustering_distance_rows=matrix_distance,clustering_method_rows="complete",column_title="Clipped-distance callback")
plots["pairwise"] = heatmap(values,cluster_rows=True,row_split=1,
    clustering_distance_rows=lambda a,b:float(np.abs(a-b).sum()),
    clustering_method_rows="complete",column_title="Pairwise absolute distance")
rng = np.random.default_rng(17025)
states = pd.DataFrame(rng.choice(["OK","Warn","Fail"],(9,10)),
    index=[f"Unit {i+1}" for i in range(9)],columns=[f"Check {i+1}" for i in range(10)])
raw = states.to_numpy()
mismatch = np.array([np.mean(a != b) for i,a in enumerate(raw) for b in raw[i+1:]])
tree = linkage(mismatch,method="average")
plots["categorical_distance"] = heatmap(states,cluster_rows=tree,
    col={"OK":"#2b8c7e","Warn":"#e6ab02","Fail":"#b64b3b"},name="State",
    column_title="Hierarchy from categorical mismatch fractions")

output = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/"assets"
output.mkdir(parents=True,exist_ok=True)
for key, plot in plots.items():
    for extension in ("png","svg","pdf"):
        plot.save(output / ("02_ts_distances__" + key + "." + extension))
(output/"02_ts_distances__records.json").write_text(json.dumps(records,indent=2)+"\n")

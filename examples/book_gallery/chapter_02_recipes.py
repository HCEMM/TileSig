"""Independent synthetic recipes for the complete single-heatmap chapter."""
import textwrap

SETUP = '''from pathlib import Path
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
'''

CASES = []


def add(key, title, sections, explanation, body, *, figure_labels=None):
    CASES.append(dict(id='02_ts_'+key, key=key, title=title, sections=sections,
                      explanation=explanation, body=textwrap.dedent(body).strip(),
                      figure_labels=figure_labels or {}))


add('scales', 'Preserve a measurement scale or show relative profiles', ['2.1'],
    'A simulated sensor panel is shown in its supplied units and as row z-scores. A separate panel injects two extreme values while retaining a fixed colour scale. Colours saturate at the endpoints; clipping colours does not remove measurements.', '''
values = sensors()
plots["raw"] = heatmap(values, column_title="Original simulated response")
plots["zscore"] = heatmap(values, z_score=True, column_title="Row standardisation")
extreme = values.copy()
extreme.iloc[0,0], extreme.iloc[-1,-1] = 15, -12
plots["outliers"] = heatmap(extreme, column_title="Fixed colours with extreme values")
records["input_unchanged"] = bool(values.equals(sensors()))
''')

add('categories', 'QC states, missing values and discrete numbers', ['2.1'],
    'Simulated instrument checks have explicit pass/review/fail colours and missing entries. The second plot treats integers as discrete states through a categorical colour mapping rather than a continuous gradient.', '''
rng = np.random.default_rng(17023)
states = pd.DataFrame(rng.choice(["Pass","Review","Fail"],(8,10),p=[.65,.25,.1]),
    index=[f"Unit {i+1}" for i in range(8)], columns=[f"Check {i+1}" for i in range(10)])
states.iloc[1,3] = None
plots["states"] = heatmap(states, col={"Pass":"#2b8c7e","Review":"#e6ab02","Fail":"#b64b3b"},
    name="QC", na_col="#d0d0d0", column_title="Simulated quality checks")
codes = pd.DataFrame([[1,2,3,1],[3,2,1,2],[2,1,3,3]],index=["Mode A","Mode B","Mode C"])
plots["numeric"] = heatmap(codes, col=ts.ColorMapping(colors={1:"#2b8c7e",2:"#e6ab02",3:"#b64b3b"}),
    name="State", column_title="Discrete numeric states", height=40)
''')

add('colour_spaces', 'Compare interpolation on one fixed scale', ['2.1'],
    'An evenly spaced artificial gradient isolates the effect of colour interpolation. LAB and RGB share the same breakpoints, matrix and ordering. Cell and outer borders are controlled independently in the second pair.', '''
values = pd.DataFrame(np.tile(np.linspace(-2,2,24),(5,1)))
for space in ["LAB","RGB"]:
    plots[space.lower()] = heatmap(values,
        col=ts.colorRamp2([-2,0,2],["#245a81","#ffffff","#b5473c"],space=space),
        show_row_names=False,show_column_names=False,height=32,column_title=space)
for key, style in [("body",dict(border_gp={"col":"#333333","lwd":1.2})),
                   ("cells",dict(rect_gp={"col":"white","lwd":1}))]:
    plots[key] = heatmap(sensors().iloc[:5,:8],column_title=key,height=45,**style)
''')

add('titles', 'Titles carry context and units', ['2.2'],
    'A sensor panel uses a bottom title and a horizontal row title. A second panel uses a Unicode symbol. Title backgrounds, outlines and segment-level text styles are native. The third view uses a measured TextBox title with independently styled segments; mathematical symbols are Unicode text.', '''
values = sensors().iloc[:7,:12]
plots["placement"] = heatmap(values,column_title="Simulated response over time (a.u.)",
    column_title_side="bottom",row_title="Devices",row_title_rot=0,
    column_title_gp={"fontsize":12,"fontface":"bold","col":"#245a81"})
plots["styled"] = heatmap(values,
    column_title="Sensor panel · Synthetic Δ response",
    column_title_gp={"fontsize":11,"fontface":"italic","col":"#245a81",
        "fill":"#edf2f7","border":"#245a81","lwd":.8})
plots["segments"] = heatmap(values,column_title=ts.gt_render(
    ["Signal response"," · Δ at 24 h"],gp={"col":["#245a81","#a34932"],
        "fontsize":[12,10],"fontface":["bold","italic"]},
    background_gp={"fill":"#edf2f7","col":None},padding=4,text_space=0))
''')

add('distances', 'Choose a distance that matches the comparison', ['2.3','2.3.1'],
    'Euclidean distance compares absolute responses; correlation distance compares profile shape. Matrix-level and two-vector callbacks are executable. A robust callback clips features to their 10th–90th percentiles. A categorical QC panel uses mismatch fractions calculated from the original strings, with the resulting hierarchy supplied explicitly. Constant correlation profiles need an explicit policy.', '''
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
''')

add('linkage', 'Select a hierarchy or supply a clustering function', ['2.3.2'],
    'A material-response panel compares complete and average linkage. A callable constructs a valid SciPy linkage from the supplied axis matrix. For column clustering, that matrix is transposed by the heatmap interface. A supplied tree and callback must match the axis length.', '''
values = materials()
for method in ["complete","average"]:
    plots[method] = heatmap(values,cluster_rows=True,row_split=1,
        clustering_method_rows=method,clustering_distance_rows="euclidean",column_title=method)
def build_tree(axis_matrix):
    return linkage(pdist(axis_matrix),method="average")
plots["callable"] = heatmap(values,cluster_rows=build_tree,column_title="Supplied clustering function")
''')

add('tree_style', 'Control the tree separately from matrix values', ['2.3.3'],
    'A supplied hierarchy is placed to the right. Merge-indexed branch styles and optional node symbols are drawn directly in the heatmap; the same hierarchy can also be exported as a standalone native tree.', '''
values = materials()
tree = linkage(values.to_numpy(),method="average")
plots["heatmap"] = heatmap(values,cluster_rows=tree,row_dend_side="right",
    row_names_side="left",row_dend_width=15,
    row_dend_gp={"col":["#245a81"]*8+["#a34932"]*9,"lwd":[.7,1.1]},
    row_dend_node_gp={"pch":[21,22],"col":"#245a81","fill":"white","size":1.5},
    column_title="An external material hierarchy")
plots["branches"] = ts.dendrogramGrob(ts.Dendrogram(tree,labels=values.index),
    facing="bottom",width=110,height=42,
    gp={"col":["#245a81"]*8+["#b5473c"]*9,"lwd":1})
''')

add('split_dendrogram', 'Compare group and item dendrograms', ['2.3.3'],
    'The same 18 × 12 synthetic matrix, split by cuts of two supplied complete-linkage trees, is shown with the default 6 mm group bands, larger group bands and full item trees at the larger size. All three panels use the same matrix, split boundaries, display order and colour scale.', '''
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
''')

add('within_block_order', 'Compare local order and dendrogram display', ['2.3.6'],
    'The split panels use one 24 × 18 simulated matrix and a fixed scale. Local SVD is shown with group trees and with full item trees. The unsplit panels compare the angular order with its trees hidden or visible and show a separately requested hierarchical order. A 99 × 101 example displays the automatic row tree.', '''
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
''', figure_labels={
    '01_split_input': 'Split blocks in source order',
    '02_split_svd': 'Local SVD with group trees',
    '03_split_hierarchical': 'Local Ward order with group trees',
    '04_split_full_preserve': 'Local SVD with item trees',
    '05_unsplit_hidden': 'Angular order with trees hidden',
    '06_unsplit_preserve': 'Angular order with item trees',
    '07_unsplit_tree': 'Complete-linkage order',
    '08_automatic_threshold': 'Automatic display on a 99 × 101 matrix',
})

add('tree_rotation', 'Rotate a tree without changing its merges', ['2.3.4'],
    'The same material hierarchy is shown with and without explicit leaf-weight rotation. This changes left/right traversal, not the underlying merge heights or cluster membership. A record stores the displayed source-row order for each view.', '''
values = materials()
tree = linkage(values.to_numpy(),method="average")
for key, rule in [("original",False),("weighted",np.arange(len(values),0,-1))]:
    plots[key] = heatmap(values,cluster_rows=tree,row_dend_reorder=rule,column_title=key)
    records[key] = ts.row_order(plots[key]).tolist()
''')

add('orders', 'Set the order by stable labels or zero-based positions', ['2.4'],
    'Devices are arranged in a deliberately chosen order, while alternating time points are grouped. The explicit order disables clustering on that axis. Source identifiers remain distinct from the labels printed on the figure.', '''
values = sensors()
row_ids = list(values.index[::2])+list(values.index[1::2])
columns = list(range(0,20,2))+list(range(1,20,2))
plots["manual"] = heatmap(values,row_order=row_ids,column_order=columns,
    column_title="Explicit device and time-point order")
records["rows"] = ts.row_order(plots["manual"]).tolist()
records["columns"] = ts.column_order(plots["manual"]).tolist()
''')

add('seriation', 'Arrange similar neighbouring profiles', ['2.5'],
    'This example actually computes an optimal leaf ordering with SciPy, then supplies the resulting hierarchy. It is a distance-based seriation workflow, not a manually reversed matrix or a claim to implement every seriation algorithm. Pairwise methods need quadratic distance storage.', '''
values = sensors().sample(frac=1,random_state=25)
distance = pdist(values.to_numpy(),metric="euclidean")
base_tree = linkage(distance,method="average")
ordered_tree = optimal_leaf_ordering(base_tree,distance)
plots["optimal"] = heatmap(values,cluster_rows=ordered_tree,row_dend_reorder=False,
    column_title="Optimal neighbouring-profile order")
records["leaf_order"] = leaves_list(ordered_tree).tolist()
''')

add('labels', 'Display labels are not source identifiers', ['2.6'],
    'Unique sensor IDs can have repeated readable labels. Unicode, rotations, side placement, maximum label space and per-item text styles are illustrated together. Font size is in points; label_policy="all" requests every label and may need a larger canvas.', '''
values = sensors().iloc[:8,:10]
labels = ["Probe α","Probe β","Probe α","Probe γ","Probe δ","Probe ε","Probe ζ","Probe η"]
plots["display"] = heatmap(values,row_labels=labels,row_names_side="left",
    column_names_rot=45,row_names_max_width=38,label_policy="all",
    row_names_gp={"fontsize":9,"col":["#245a81","#333333"],"fontface":["bold","plain"]},
    column_title="Repeated labels; unique sensor identities")
''')

add('kmeans', 'Reproducible repeated partitioning', ['2.7','2.7.1'],
    'Simulated material batches are partitioned on both axes with a fixed seed. Repeated partitions use the native aligned-vote procedure with MiniBatchKMeans. Splitting changes grouping and order; it does not replace a batch by a cluster mean.', '''
values = materials()
plots["partitions"] = heatmap(values,row_km=3,column_km=2,row_km_repeats=4,
    column_km_repeats=4,random_state=17,column_title="Repeated material-profile partitions")
records["row_count"] = len(ts.row_order(plots["partitions"]))
assert records["row_count"] == len(values)
''')

add('metadata_split', 'Combine supplied categories and inferred groups', ['2.7.2'],
    'A two-column metadata table defines a slice for each observed category combination. The second panel combines a supplied production lot with inferred k-means groups. Metadata is indexed by source identity, so its row order can differ from the matrix.', '''
values = materials()
meta = pd.DataFrame({"Lot":["L1"]*9+["L2"]*9,
    "Condition":["Dry","Wet"]*9},index=values.index)
plots["two_fields"] = heatmap(values,row_split=meta.iloc[::-1],
    cluster_row_slices=False,row_gap=1.2,column_title="Lot and condition")
plots["combined"] = heatmap(values,row_split=meta["Lot"],row_km=2,
    random_state=17,cluster_row_slices=False,column_title="Lot and inferred partition")
''')

add('tree_cut', 'Cut one global hierarchy into groups', ['2.7.3'],
    'An integer split cuts a supplied global tree. The figure draws the group tree by default, while the original item linkage remains available for extraction.', '''
values = materials()
tree = linkage(values.to_numpy(),method="complete")
plots["cut"] = heatmap(values,cluster_rows=tree,row_split=3,
    column_title="Three groups from one hierarchy")
records["tree_shape"] = list(ts.row_dend(plots["cut"]).shape)
''')

add('slice_order', 'Keep a deliberate group sequence or cluster group profiles', ['2.7.4'],
    'Three supplied production lots make the group-order decision visible. With group clustering disabled, the native interface preserves Lot 1, Lot 2, Lot 3. Enabling it produces Lot 2, Lot 1, Lot 3 for these profiles. Within-group clustering is enabled in both panels; pandas category levels are not an independent order rule.', '''
values = materials()
groups = pd.Series(["Lot 1"]*6+["Lot 2"]*6+["Lot 3"]*6,index=values.index)
for key, enabled in [("supplied",False),("profile",True)]:
    plots[key] = heatmap(values,row_split=groups,row_cluster=True,cluster_row_slices=enabled,
        column_title="Group order: "+key)
    order = ts.row_order(plots[key])
    records[key] = groups.loc[values.index[order]].drop_duplicates().tolist()
assert records["supplied"] != records["profile"]
''')

add('slice_titles', 'Name each observed group', ['2.7.5'],
    'A sequence supplies one title per resolved slice. Titles are bound to source identities after layout. Build these labels explicitly in Python; a scalar string is a global title and does not expand a percent-format template.', '''
values = materials()
groups = pd.Series(["A"]*6+["B"]*6+["C"]*6,index=values.index)
titles = [f"Lot {key} · n={int((groups==key).sum())}" for key in groups.unique()]
plots["titles"] = heatmap(values,row_split=groups,cluster_row_slices=False,
    row_title=titles,row_title_rot=0,row_title_gp={"fontsize":9},
    column_title="Explicit group titles")
''')

add('slice_style', 'Style labels and titles without changing groups', ['2.7.6'],
    'Title styles may vary between slices while label styles follow individual source IDs. This example uses separate title colours, font sizes and backgrounds; group identities remain in text. Subsetting retains surviving group styles.', '''
values = materials()
groups = ["A"]*6+["B"]*6+["C"]*6
plots["style"] = heatmap(values,row_split=groups,row_title=["Dry","Wet","Heated"],
    row_title_gp={"col":["#245a81","#7c4b13","#27633f"],"fontface":"bold",
        "fontsize":[9,10,9],"fill":["#edf2f7","#fff1dc","#e7f4ea"],"border":"#b4bec8"},
    row_names_gp={"fontsize":8,"col":["#245a81","#333333"]},
    column_title="Independent title and label styling")
''')

add('slice_gaps', 'Make group boundaries explicit', ['2.7.7'],
    'Gaps are millimetres, either one scalar or a sequence with one value per adjacent pair. The three views compare touching groups, uniform spacing and a wider separator before the final group. Cell borders and slice borders are separate controls.', '''
values = materials()
for key, gap in [("touching",0),("separated",3.),("unequal",[1.,5.])]:
    plots[key] = heatmap(values,row_split=["A"]*6+["B"]*6+["C"]*6,
        row_gap=gap,border=True,column_title="Slice gaps: "+key)
''')

add('split_annotations', 'Keep metadata aligned when the heatmap is split', ['2.7.8'],
    'A supplied assay family is shown above the columns and material lot labels beside rows. Both tracks follow the heatmap slices and identities automatically. Annotation construction is introduced here and expanded in the next chapter.', '''
values = materials()
rows = pd.Series(["A"]*6+["B"]*6+["C"]*6,index=values.index)
columns = pd.Series(["Optical"]*6+["Mechanical"]*6,index=values.columns)
top = ts.HeatmapAnnotation(df=columns.to_frame("Assay"),
    col={"Assay":{"Optical":"#245a81","Mechanical":"#b97536"}})
left = ts.rowAnnotation(df=rows.to_frame("Lot"),col={"Lot":{"A":"#245a81","B":"#b97536","C":"#438276"}})
plots["tracks"] = heatmap(values,row_split=rows,column_split=columns,
    top_annotation=top,left_annotation=left,column_title="Identity-aligned metadata")
''')

add('raster', 'Control detail and numerical reduction explicitly', ['2.8'],
    'A deliberately small heatmap body maps many measurements to each output pixel. Mean and maximum reduction are applied to numeric blocks before colouring. Supersampling changes raster payload resolution, not the matrix or canvas size. The vector panel uses a smaller matrix so individual cells remain meaningful.', '''
rng = np.random.default_rng(17024)
values = pd.DataFrame(rng.normal(0,.35,(180,240)))
values.iloc[::11,::13] = 2
for key, reducer in [("sample",False),("mean",True),("maximum",np.max)]:
    plots[key] = heatmap(values,width=38,height=30,dpi=96,
        show_row_names=False,show_column_names=False,raster_resize_mat=reducer,
        column_title="Reduction: "+key)
plots["quality"] = heatmap(values,width=38,height=30,dpi=96,
    show_row_names=False,show_column_names=False,raster_quality=2,column_title="2× raster quality")
plots["vector"] = heatmap(sensors().iloc[:5,:8],use_raster=False,height=40,
    rect_gp={"col":"white","lwd":.5},column_title="Vector cells")
''')

add('area_raster', 'Compare centre sampling and area-weighted averaging', ['2.8', '2.8.1'],
    'A simulated sensor field combines broad response bands with narrow alternating columns. At the same image size, area weighting reveals the broad bands and reduces the stripes caused by sampling.',
    '''
rng = np.random.default_rng(731)
y, x = np.ogrid[:720, :880]
response = (1.15 * np.sin(2 * np.pi * (x / 460 + y / 690))
            + 0.65 * np.cos(2 * np.pi * (y / 420 - x / 1150))
            + 0.45 * rng.standard_normal((720, 880)))
response += 0.9 * np.where(x % 5 < 2, 1, -1) * ((x > 325) & (x < 630) & (y > 180) & (y < 450))

for key, reducer, title in (
    ("centre", False, "Centre sampling"),
    ("area", "area", "Area-weighted mean"),
):
    plots[key] = heatmap(response, width=46, height=36, dpi=96,
        show_row_names=False, show_column_names=False,
        raster_resize_mat=reducer, column_title=title)
''')

add('cells', 'Mark only measurements that pass a rule', ['2.9','2.9.1'],
    'A cell callback adds a small ring only when the displayed source value exceeds a threshold. The example disables reordering so the original-array lookup is unambiguous. With clustering or subsetting, use stable identities through slice_fun instead of capturing positional external arrays.', '''
values = sensors().iloc[:6,:10]
def mark(j,i,x,y,w,h,sink):
    if values.iloc[i,j] > .85:
        sink.write(f'<circle cx="{x}" cy="{y}" r="{min(w,h)*.22}" fill="none" stroke="#111111" stroke-width="1.2"/>')
plots["threshold"] = heatmap(values,cell_fun=mark,height=50,
    column_title="Ring: simulated response > 0.85")
''')

add('layers', 'Add a group-level message with a slice callback', ['2.9.2'],
    'slice_fun receives one context per row-slice/column-slice intersection. Its values and identities follow the displayed order. Helpers draw text, outlines and lines in every native format. Existing layer_fun remains a separate whole-matrix callback; its original four-argument protocol is retained.', '''
values = materials()
def decorate(ctx):
    ctx.rect(stroke="#333333",line_width=1)
    if float(np.mean(ctx.values)) > .5:
        ctx.text("Higher mean",font_size=8,color="#111111")
    if ctx.row_slice == ctx.column_slice:
        ctx.line(.08,.9,.92,.9,color="#111111",line_width=1.5)
plots["groups"] = heatmap(values,row_split=["A"]*6+["B"]*6+["C"]*6,
    column_split=["X"]*6+["Y"]*6,slice_fun=decorate,
    column_title="Group-level rules on displayed values")
def whole_layer(j,i,sink,layout):
    records["whole_layer_cells"] = int(len(i))
plots["whole"] = heatmap(values,layer_fun=whole_layer,column_title="Retained whole-matrix callback")
''')

add('dimensions', 'Specify the heatmap body or the complete component', ['2.10'],
    'width/height set body dimensions in millimetres. heatmap_width/heatmap_height constrain the complete heatmap component, including its labels and tree tracks, while packed external legends add separately. An impossible constraint raises an error rather than silently shrinking text.', '''
values = sensors().iloc[:6,:10]
plots["body"] = heatmap(values,width=70,height=45,column_title="70 × 45 mm body")
plots["component"] = heatmap(values,width=None,height=None,
    heatmap_width=115,heatmap_height=85,column_title="115 × 85 mm component")
records["body_total_mm"] = [ts.width(plots["body"]),ts.height(plots["body"])]
''')

add('export', 'Build once and export three formats', ['2.11'],
    'An explicit preparation creates reusable numerical state. Two visual views share that state while using different body widths and palettes. Every plot below is saved as PNG, SVG and PDF by the standalone script. draw(plot) returns SVG text; save writes a file.', '''
values = sensors()
prepared = ts.prepare_heatmap(values,z_score=False,row_cluster=False,col_cluster=False,
    use_gpu=False,random_state=17,auto_dendrogram_max_items=0)
plots["blue_red"] = prepared.heatmap(width=95,height=65,dpi=150,
    col=ts.colorRamp2([-2,0,2],["#2166ac","#ffffff","#b2182b"]))
plots["teal"] = prepared.heatmap(width=115,height=65,dpi=150,
    col=ts.colorRamp2([-2,0,2],["#735a91","#ffffff","#278476"]))
records["prepared_type"] = type(prepared).__name__
''')

add('extract', 'Recover source order and a reusable tree', ['2.12'],
    'The public getters return copies: flat zero-based permutations for orders and a SciPy linkage array or None for a global tree. A display assembled from independently clustered groups need not have a single global linkage. Use the recovered source IDs to export a correctly ordered table.', '''
values = materials()
plots["hierarchy"] = heatmap(values,row_split=1,cluster_rows=True,
    clustering_method_rows="average",clustering_distance_rows="euclidean",
    column_title="Order and hierarchy extraction")
h = plots["hierarchy"]
rows, columns = ts.row_order(h), ts.column_order(h)
tree = ts.row_dend(h)
records["row_source_ids"] = values.index[rows].tolist()
records["column_source_ids"] = values.columns[columns].tolist()
records["linkage"] = tree.tolist()
assert sorted(rows.tolist()) == list(range(len(values)))
''')

add('subset', 'Select an existing heatmap and retain aligned annotations', ['2.13'],
    'This example subsets an existing object, not just its input DataFrame. Source-ID-bound metadata and display labels follow the selected items. Callbacks that capture external arrays cannot be automatically rewritten; the slice callback below reads its current context instead.', '''
values = sensors()
labels = pd.Series(["Line A"]*6+["Line B"]*6,index=values.index)
track = ts.rowAnnotation(df=labels.to_frame("Production line"),
    col={"Production line":{"Line A":"#245a81","Line B":"#b97536"}})
def outline(ctx):
    ctx.rect(stroke="#333333",line_width=.8)
parent = heatmap(values,left_annotation=track,slice_fun=outline,
    row_labels=[f"Device {i+1}" for i in range(len(values))],column_title="Complete sensor panel")
plots["parent"] = parent
plots["selection"] = ts.subset_heatmap(parent,rows=list(values.index[::3]),
    columns=list(values.columns[2:12:2]))
records["selected_shape"] = [4,5]
assert plots["selection"].df.shape == (4,5)
''')


add('axis_scaling', 'Compare row and column scaling with native cell labels', ['2.1','2.1.1'],
    'The same four benches are measured at four checkpoints. The z-score panels label the transformed values. The min–max panels share a 0–1 colour scale, with scaled labels on the left and a separate matrix of original values and a review note on the right.', '''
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
''')


WITHIN_BLOCK_COMPARISON = '''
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
'''


def script(case):
    code = ('"""' + case['title'] + '\nSynthetic data only; arbitrary units, no scientific inference.\n"""\n'
        + SETUP + '\n' + case['body'] + '\n\n'
        + 'output = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/"assets"\n'
        + 'output.mkdir(parents=True,exist_ok=True)\n'
        + 'for key, plot in plots.items():\n'
        + '    for extension in ("png","svg","pdf"):\n'
        + f'        plot.save(output / ("{case["id"]}__" + key + "." + extension))\n'
        + f'(output/"{case["id"]}__records.json").write_text(json.dumps(records,indent=2)+"\\n")\n')
    if case['key'] == 'within_block_order':
        code += WITHIN_BLOCK_COMPARISON
    return code

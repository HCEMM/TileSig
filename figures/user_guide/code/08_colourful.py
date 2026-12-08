"""Four fictional measurement sets share synthetic features. Blue, teal, orange and purple identify intersections belonging to one, two, three or four sets. The intersection bars, active dots, connectors and the narrow colour key use the same mapping; neutral side bars show total set sizes.
Distinct intersections: each feature is counted once, in its exact membership combination. Colour describes the number of participating sets, not the intersection size. These are synthetic features, with no biological interpretation. All styling uses the existing UpSet and annotation APIs; package defaults are unchanged."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import tilesig as ts
rng = np.random.default_rng(20261112)
# Three row modules and three sample groups; no scientific interpretation.
groups = np.repeat(['A', 'B', 'C'], 6)
modules = np.repeat(['M1', 'M2', 'M3'], 6)
x = rng.normal(0, .35, (18, 18))
for k in range(3): x[k*6:(k+1)*6, k*6:(k+1)*6] += 1.8
mat = pd.DataFrame(x, index=[f'Gene {i+1:02d}' for i in range(18)],
                   columns=[f'S{i+1:02d}' for i in range(18)])
ramp = ts.colorRamp2([-2.5, 0, 2.5], ['#2166ac', '#f7f7f7', '#b2182b'])
# Explicit example parameters; package defaults are unchanged.
base = dict(z_score=False, row_cluster=False, col_cluster=False,
            width=95, height=75, dpi=160, use_gpu=False,
            row_names_gp={'fontsize':8}, column_names_gp={'fontsize':8},
            heatmap_legend_param={'title_gp':{'fontsize':10}, 'labels_gp':{'fontsize':9}})
plots = {}

# A colourful UpSet: how many sets share an item?
# Deterministic synthetic membership, including single-set and shared features.
local_rng = np.random.default_rng(20261114)
features = np.array([f'Feature {i+1:03d}' for i in range(180)])
set_names = ['RNA', 'Protein', 'Chromatin', 'Methylation']
membership = local_rng.random((len(features), 4)) < [0.65, 0.55, 0.45, 0.35]
sets = {name: features[membership[:, i]].tolist()
        for i, name in enumerate(set_names)}
m = ts.make_comb_mat(sets, mode='distinct')
codes = ts.comb_name(m)
degree_labels = {code: f'{code.count("1")} set' +
                 ('s' if code.count('1') != 1 else '') for code in codes}
palette = {'1 set': '#377eb8', '2 sets': '#009e73',
           '3 sets': '#e69f00', '4 sets': '#984ea3'}
combination_colours = {code: palette[degree_labels[code]] for code in codes}

# Explicit IDs keep the key aligned when UpSet orders the intersections.
key = ts.HeatmapAnnotation(
    df=pd.DataFrame({'Shared by': [degree_labels[code] for code in codes]},
                    index=codes),
    side='bottom', col={'Shared by': palette}, simple_anno_size=2,
    show_annotation_name=False,
    annotation_legend_param={'Shared by': {
        'title_gp': {'fontsize': 10}, 'labels_gp': {'fontsize': 9}}})
plots['shared_features'] = ts.UpSet(
    m, comb_order=ts.order_comb_mat(m), set_order=np.arange(4),
    comb_col=combination_colours,
    bg_col={name: ('#f0f5fa' if i % 2 == 0 else '#ffffff')
            for i, name in enumerate(set_names)},
    bg_pt_col='#dce3e8', pt_size=2.4, lwd=1.4,
    bottom_annotation=key,
    top_annotation=ts.upset_top_annotation(
        m, gp={'fill': combination_colours}, height_mm=28,
        annotation_name_gp={'fontsize': 9}),
    right_annotation=ts.upset_right_annotation(
        m, gp={'fill': '#708090'}, width_mm=25,
        annotation_name_gp={'fontsize': 9}),
    column_title='Shared features across four measurement sets',
    column_title_gp={'fontsize': 12},
    row_names_gp={'fontsize': 9}, show_column_names=False,
    width=125, height=42, dpi=180, use_gpu=False)

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'
output.mkdir(parents=True,exist_ok=True)
for name,plot in plots.items():
    for fmt in ('png','svg','pdf'):
        plot.save(output/('08_colourful__'+name+'.'+fmt))

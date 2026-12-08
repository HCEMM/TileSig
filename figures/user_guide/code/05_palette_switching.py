"""Seven views of the same synthetic data separate heatmap colour choices from annotation colour choices. Compare named continuous palettes, qualitative palettes, explicit category mappings, a continuous annotation scale and a global default. Every view keeps the input values, order and numeric colour limits fixed.
Palette settings are visual controls. Heatmap(col=...) controls the matrix, HeatmapAnnotation(discrete_palette=...) controls automatic categorical tracks, and annotation col={track: mapping} sets explicit colours. Numeric annotation tracks need a continuous colour mapping. Explicit mappings take precedence over automatic defaults. Global settings affect newly created objects; reset them when finished."""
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

# Switching palettes for heatmaps and annotations
# One numeric matrix and one group vector reused in all comparisons.
values = mat.iloc[:12, :15]
labels = groups[:15]
options = dict(base, width=85, height=65, vmin=-2.5, vmax=2.5,
               symmetric=True, column_title_gp={'fontsize':11})

# 1. Switch the numeric heatmap palette; keep annotation colours fixed.
for palette in ('viridis', 'magma'):
    annotation = ts.HeatmapAnnotation(
        Group=labels, discrete_palette='Set1', simple_anno_size=4)
    plots[palette + '_Set1'] = ts.Heatmap(
        values, col=palette, name='Signal', top_annotation=annotation,
        column_title=f'Heatmap: {palette} | Annotation: Set1', **options)

# 2. Switch only the categorical annotation palette.
annotation = ts.HeatmapAnnotation(
    Group=labels, discrete_palette='Set2', simple_anno_size=4)
plots['viridis_Set2'] = ts.Heatmap(
    values, col='viridis', name='Signal', top_annotation=annotation,
    column_title='Heatmap: viridis | Annotation: Set2', **options)

# 3. Explicit heatmap, categorical annotation and numeric annotation colours.
#    Dictionary keys match the annotation track names: Group and Score.
custom_signal = ts.colorRamp2(
    [-2.5, 0, 2.5], ['#2166ac', '#f7f7f7', '#b2182b'])
group_colours = {'A':'#0072b2', 'B':'#e69f00', 'C':'#009e73'}
score_colours = ts.colorRamp2([0, 1], ['#fff7ec', '#7f0000'])
annotation = ts.HeatmapAnnotation(
    Group=labels, Score=np.linspace(0, 1, len(labels)),
    col={'Group':group_colours, 'Score':score_colours},
    simple_anno_size=4)
plots['explicit_mappings'] = ts.Heatmap(
    values, col=custom_signal, name='Signal', top_annotation=annotation,
    column_title='Explicit heatmap and annotation mappings', **options)

# 4. A categorical heatmap uses qualitative palettes or a category dictionary.
#    Changing its palette does not change the annotation palette.
states = pd.DataFrame(
    np.where(values < .2, 'Low', np.where(values < 1.2, 'Medium', 'High')),
    index=values.index, columns=values.columns)
for palette in ('Set1', 'Set2'):
    plots['categorical_' + palette] = ts.Heatmap(
        states, col=palette, name='State',
        top_annotation=ts.HeatmapAnnotation(
            Group=labels, discrete_palette='Set2', simple_anno_size=4),
        column_title=f'Categorical heatmap: {palette} | Annotation: Set2',
        **options)
# Alternative with explicit category identity:
# ts.Heatmap(states, col={'Low':'#deebf7', 'Medium':'#9ecae1', 'High':'#3182bd'})

# 5. Set a shared default for NEW categorical heatmaps and annotations.
#    Explicit col mappings / per-object palette choices still take precedence.
try:
    ts.ht_opt(discrete_palette='Set2')
    annotation = ts.HeatmapAnnotation(Group=labels, simple_anno_size=4)
    plots['global_Set2'] = ts.Heatmap(
        states, name='State', top_annotation=annotation,
        column_title='Global categorical default: Set2', **options)
finally:
    ts.ht_opt(RESET=True)

# Other existing annotation entry points use cmap for categorical palettes:
# ts.anno_simple(labels, cmap='Set2')
# ts.SimpleAnnotation(df=pd.DataFrame({'Group': labels}), cmap='Set2')

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'
output.mkdir(parents=True,exist_ok=True)
for name,plot in plots.items():
    for fmt in ('png','svg','pdf'):
        plot.save(output/('05_palette_switching__'+name+'.'+fmt))

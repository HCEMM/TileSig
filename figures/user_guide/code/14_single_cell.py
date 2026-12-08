"""120 fictional cells, 12 genes and three known groups. Dot colour represents the group mean; dot area represents the fraction detected.
Aggregation of known groups, not discovery of new cell types. Dot area is proportional to the size value."""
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

# Cell heterogeneity and native dot heatmaps
g=np.repeat(['Cell type A','Cell type B','Cell type C'],40)
rates=np.full((120,12),.15)
for k in range(3): rates[k*40:(k+1)*40,k*4:(k+1)*4]=4
counts=rng.poisson(rates)
cell_frame=pd.DataFrame(counts.T,index=[f'Gene {i+1}' for i in range(12)])
summary=ts.aggregate_groups(cell_frame,g)
plots['dot']=summary.dot_heatmap(width=55,height=85,dpi=160,
    col=ts.colorRamp2([0,4],['#f7fbff','#08519c']),name='Mean count',size_legend_title='Fraction > 0')
plots['cells']=ts.Heatmap(np.log1p(cell_frame),name='log1p count',
    col=ts.colorRamp2([0,2.5],['#f7fbff','#08519c']),
    top_annotation=ts.HeatmapAnnotation(Group=g),show_column_names=False,**dict(base,width=120,height=70))

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'
output.mkdir(parents=True,exist_ok=True)
for name,plot in plots.items():
    for fmt in ('png','svg','pdf'):
        path=output/('14_single_cell__'+name+'.'+fmt)
        if isinstance(plot,(ts.Legend,ts.PackedLegends,ts.HeatmapAnnotation)):
            plot.save(path,dpi=160)
        else:
            plot.save(path)

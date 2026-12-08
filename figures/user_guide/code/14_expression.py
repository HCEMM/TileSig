"""Relative expression, absolute mean and gene type on shared rows. All data are synthetic.
Synthetic thematic adaptation; not a pixel-identical reproduction of the R output."""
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

# Expression and gene features
raw=pd.DataFrame(rng.lognormal(2,.6,mat.shape),index=mat.index,columns=mat.columns)
scaled=raw.sub(raw.mean(axis=1),axis=0).div(raw.std(axis=1),axis=0)
a=ts.Heatmap(scaled,col=ramp,name='Row z-score',top_annotation=ts.HeatmapAnnotation(Group=groups),**base)
b=ts.Heatmap(pd.DataFrame({'Mean':raw.mean(axis=1)}),col=ts.colorRamp2([0,15],['white','#a65628']),
    name='Mean',**dict(base,width=12,show_row_names=False))
c=ts.Heatmap(pd.DataFrame({'Type':np.tile(['Coding','Other'],9)},index=mat.index),name='Type',**dict(base,width=10))
plots['genes']=a+b+c

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'
output.mkdir(parents=True,exist_ok=True)
for name,plot in plots.items():
    for fmt in ('png','svg','pdf'):
        path=output/('14_expression__'+name+'.'+fmt)
        if isinstance(plot,(ts.Legend,ts.PackedLegends,ts.HeatmapAnnotation)):
            plot.save(path,dpi=160)
        else:
            plot.save(path)

"""Five groups with different synthetic distributions. The vertical axis represents the value range; colour represents estimated density or bin proportion.
Native KDE/frequency estimation; binning and normalisation are not automatically identical to R."""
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

# Distribution heatmaps
data={f'Group {i+1}':rng.normal(i*.6,.35+i*.1,240) for i in range(5)}
density_y=np.linspace(5,-2,60)
frequency_y=((np.linspace(-2,5,36)[:-1]+np.linspace(-2,5,36)[1:])/2)[::-1]
plots['density']=ts.densityHeatmap(data,bins=60,range=(-2,5),show_quantiles=True,
    col=ts.colorRamp2([0,1.2],['#f7fbff','#08519c']),width=80,height=85,dpi=160,use_gpu=False,
    row_names_gp={'fontsize':8},column_names_gp={'fontsize':9},label_policy='all',
    row_labels=[f'{v:.1f}' if i%10==0 else '' for i,v in enumerate(density_y)])

plots['frequency']=ts.frequencyHeatmap(data,bins=35,range=(-2,5),stat='proportion',
    col=ts.colorRamp2([0,.18],['#f7fbff','#08519c']),width=80,height=85,dpi=160,use_gpu=False,
    row_names_gp={'fontsize':8},column_names_gp={'fontsize':9},label_policy='all',
    row_labels=[f'{v:.1f}' if i%6==0 else '' for i,v in enumerate(frequency_y)])

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'
output.mkdir(parents=True,exist_ok=True)
for name,plot in plots.items():
    for fmt in ('png','svg','pdf'):
        path=output/('11_density__'+name+'.'+fmt)
        if isinstance(plot,(ts.Legend,ts.PackedLegends,ts.HeatmapAnnotation)):
            plot.save(path,dpi=160)
        else:
            plot.save(path)

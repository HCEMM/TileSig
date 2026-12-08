"""Synthetic methylation profiles around a target region, with row-level CpG density and module blocks.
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

# Methylation profiles with complex annotations
t=np.linspace(-1,1,30)
profile=np.clip(.7-.5*np.exp(-8*t*t)[None,:]+rng.normal(0,.06,(18,30)),0,1)
df=pd.DataFrame(profile,index=mat.index,columns=[f'{v:.3f}' for v in t])
plots['profile']=ts.Heatmap(df,name='Methylation',col=ts.colorRamp2([0,1],['#fff7fb','#7a0177']),
    row_split=modules,left_annotation=ts.rowAnnotation(Module=ts.anno_block(modules,which='row',width=8)),
    right_annotation=ts.rowAnnotation(CpG=ts.anno_barplot(rng.uniform(.2,.8,18),which='row',width=20)),**base)

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'
output.mkdir(parents=True,exist_ok=True)
for name,plot in plots.items():
    for fmt in ('png','svg','pdf'):
        path=output/('14_profiles__'+name+'.'+fmt)
        if isinstance(plot,(ts.Legend,ts.PackedLegends,ts.HeatmapAnnotation)):
            plot.save(path,dpi=160)
        else:
            plot.save(path)

"""Two groups with different event frequencies and a cohort annotation strip. These are not cBioPortal data, and no clinical interpretation is implied.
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

# A synthetic clinical cohort
status=np.repeat(['Group A','Group B'],10)
p=np.where(np.arange(20)<10,.6,.2)
events=np.where(rng.random((7,20))<p,'MUT','')
df=pd.DataFrame(events,index=[f'Gene {i+1}' for i in range(7)],columns=[f'Patient {i+1}' for i in range(20)])
plots['cohort']=ts.oncoPrint(df,col={'MUT':'#4daf4a'},top_annotation=ts.HeatmapAnnotation(Cohort=status),
    width=115,height=50,dpi=160,use_gpu=False)

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'
output.mkdir(parents=True,exist_ok=True)
for name,plot in plots.items():
    for fmt in ('png','svg','pdf'):
        path=output/('07_cohort__'+name+'.'+fmt)
        if isinstance(plot,(ts.Legend,ts.PackedLegends,ts.HeatmapAnnotation)):
            plot.save(path,dpi=160)
        else:
            plot.save(path)

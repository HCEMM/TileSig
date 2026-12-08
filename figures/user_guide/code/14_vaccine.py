"""Synthetic event rates for fictional regions between 1980 and 2019. The line at 1998 is an illustrative intervention date only.
These are not the book’s real measles data. This is an illustrative time series without causal or vaccine-effect claims."""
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

# A heatmap of events over time
years=np.arange(1980,2020)
rate=rng.gamma(3,8,(12,40))*np.where(years<1998,1,.12)
df=pd.DataFrame(rate,index=[f'Region {i+1}' for i in range(12)],columns=years.astype(str))
h=ts.Heatmap(df,col=ts.colorRamp2([0,20,70],['#f7fbff','#6baed6','#08306b']),name='Toy rate',
    column_title='Synthetic event rates',**dict(base,width=135,height=65,column_names_gp={'fontsize':6}))
ts.decorate_heatmap_body(h,lambda c:c.line(18/40,0,18/40,1,color='#e41a1c',width=2))
plots['timeline']=h

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'
output.mkdir(parents=True,exist_ok=True)
for name,plot in plots.items():
    for fmt in ('png','svg','pdf'):
        path=output/('14_vaccine__'+name+'.'+fmt)
        if isinstance(plot,(ts.Legend,ts.PackedLegends,ts.HeatmapAnnotation)):
            plot.save(path,dpi=160)
        else:
            plot.save(path)

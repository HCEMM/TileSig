"""The existing callback panel draws text and a fill. A zoom/link annotation connects two row groups to detail panels.
Uses a Python AnnotationPanel callback, rather than the R viewport/closure system or the full panel_fun contract."""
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

# Custom annotations and linked panels
def panel(ctx):
    ctx.rect(fill='#eef3f7',stroke='#777777')
    from xml.sax.saxutils import escape, quoteattr
    x,y=ctx.x+ctx.width/2,ctx.y+ctx.height/2
    ctx.sink.write(f'<text x="{x}" y="{y}" font-size="{ctx.fontsize}" '
        f'font-family={quoteattr(ctx.fontfamily)} text-anchor="middle" dominant-baseline="middle" '
        f'fill="#222222" transform="rotate(-45,{x},{y})">{escape("Group "+str(ctx.group))}</text>')
zoom=ts.anno_zoom({'First':list(range(6)), 'Last':list(range(12,18))},n=18,
    panel_fun=panel,which='row',width=27)
custom=ts.anno_customize(groups,panel_fun=lambda c:(c.rect(fill='#eef3f7'),c.text(c.values[0])),height=25)
plots['custom']=ts.Heatmap(mat,col=ramp,name='Signal',right_annotation=ts.rowAnnotation(Zoom=zoom,show_annotation_name=False),
    top_annotation=ts.HeatmapAnnotation(Custom=custom),**base)

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'
output.mkdir(parents=True,exist_ok=True)
for name,plot in plots.items():
    for fmt in ('png','svg','pdf'):
        path=output/('03_custom__'+name+'.'+fmt)
        if isinstance(plot,(ts.Legend,ts.PackedLegends,ts.HeatmapAnnotation)):
            plot.save(path,dpi=160)
        else:
            plot.save(path)

"""Locate body, names, titles, trees and tracks. Fixed-seed synthetic inputs; no external data.
"""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
import tilesig as ts

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path("decoration-output")
output.mkdir(parents=True,exist_ok=True)
DPI=150
NAVY,BLUE,AMBER,TEAL="#0e4380","#739dff","#b77932","#398b83"
RACKS={"Rack A":NAVY,"Rack B":AMBER,"Rack C":TEAL}
RAMP=ts.colorRamp2([-2,0,2],["#245a81","#ffffff","#b77932"])

def pt(value):return value*DPI/72

def readings():
    rng=np.random.default_rng(63021)
    matrix=np.linspace(-1,1,12)[:,None]*np.cos(np.linspace(0,2.8,9))[None,:]
    matrix+=rng.normal(0,.18,matrix.shape)
    return pd.DataFrame(matrix,index=[f"Channel {i+1:02}" for i in range(12)],
        columns=[f"Step {i+1:02}" for i in range(9)])

def racks():return pd.Series(["Rack A"]*4+["Rack B"]*4+["Rack C"]*4,index=readings().index)
def phases():return pd.Series(["Warm"]*3+["Hold"]*3+["Cool"]*3,index=readings().columns)

def heat(data=None,**options):
    defaults=dict(name="Response",col=RAMP,vmin=-2,vmax=2,z_score=False,
        row_cluster=False,col_cluster=False,use_gpu=False,dpi=DPI,width=66,height=64,
        row_names_gp={"fontsize":9},column_names_gp={"fontsize":8.5},
        cluster_border_width=0,heatmap_legend_param={"title":"Response (a.u.)","at":[-2,0,2],
            "labels_gp":{"fontsize":9},"title_gp":{"fontsize":10}})
    defaults.update(options)
    return ts.Heatmap(readings() if data is None else data,**defaults)

def outline(ctx):
    ctx.inset(left=.02,right=.02,top=.02,bottom=.02).rect(stroke=NAVY,stroke_width=2)

def plain(value):
    if isinstance(value,np.ndarray):return value.tolist()
    if isinstance(value,dict):return {str(k):plain(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):return [plain(v) for v in value]
    if isinstance(value,np.generic):return value.item()
    return value

plots={}
records={}

p=heat(row_cluster=True,col_cluster=True,row_split=1,column_split=1,
    row_title="Channels",column_title="Calibration sweep",show_cluster_labels=False,
    left_annotation=ts.rowAnnotation(Rack=racks(),col={"Rack":RACKS}),
    top_annotation=ts.HeatmapAnnotation(Phase=phases(),annotation_name_gp={"fontsize":9}))
for decorate in [ts.decorate_heatmap_body,ts.decorate_row_names,ts.decorate_column_names,
    ts.decorate_row_title,ts.decorate_column_title,ts.decorate_row_dend,ts.decorate_column_dend]:
    decorate(p,outline)
ts.decorate_annotation(p,"top_annotation:Phase",outline)
ts.decorate_annotation(p,"left_annotation:Rack",outline)
records["components"]=ts.list_components(p)
records["body_box"]=ts.get_component(p,"heatmap_body")
plots["component_atlas"]=p

for name,plot in plots.items():
    for fmt in ("png","svg","pdf"):
        plot.save(output/('06_ts_components'+"__"+name+"."+fmt))
(output/('06_ts_components'+"__metadata.json")).write_text(json.dumps(plain(records),indent=2)+"\n")

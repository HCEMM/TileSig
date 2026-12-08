"""Locate a source channel after clustering. Fixed-seed synthetic inputs; no external data.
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

frame=readings()
p=heat(row_cluster=True,col_cluster=True,row_split=1,column_split=1,show_cluster_labels=False)
ts.prepare(p)
row_ids=list(frame.index[ts.row_order(p)])
column_ids=list(frame.columns[ts.column_order(p)])
i=row_ids.index("Channel 03");j=column_ids.index("Step 07")
def selected_cell(ctx):
    ctx.rect(j/len(column_ids),i/len(row_ids),1/len(column_ids),1/len(row_ids),stroke="black",stroke_width=2)
ts.decorate_heatmap_body(p,selected_cell)
plots["source_id_target"]=p
records["displayed_rows"]=row_ids
records["displayed_columns"]=column_ids
records["target_display_position"]=[i,j]

for name,plot in plots.items():
    for fmt in ("png","svg","pdf"):
        plot.save(output/('06_ts_identity'+"__"+name+"."+fmt))
(output/('06_ts_identity'+"__metadata.json")).write_text(json.dumps(plain(records),indent=2)+"\n")

"""Draw a custom trace in explicit data coordinates. Fixed-seed synthetic inputs; no external data.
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

values=np.array([-.9,-.4,.2,.7,.3,-.2,.1,.8,1.1])
annotation=ts.HeatmapAnnotation(Trace=ts.anno_empty(),annotation_height=22,show_annotation_name=False)
p=heat(top_annotation=annotation)
def trace(ctx):
    frame=ctx.inset(left=.04,right=.04,top=.12,bottom=.18)
    data=frame.scaled(xlim=(0,8),ylim=(-1.5,1.5))
    data.line(0,0,8,0,color="#8996a4",width=1)
    for i in range(8):data.line(i,values[i],i+1,values[i+1],color=NAVY,width=2)
    for i,value in enumerate(values):data.circle(i,value,.025,fill=NAVY)
    ctx.text("Overlay response (a.u.)",x=.5,y=.04,fontsize=pt(9))
ts.decorate_annotation(p,"top_annotation:Trace",trace)
plots["explicit_data_trace"]=p
records["trace_values"]=values

for name,plot in plots.items():
    for fmt in ("png","svg","pdf"):
        plot.save(output/('06_ts_data_frame'+"__"+name+"."+fmt))
(output/('06_ts_data_frame'+"__metadata.json")).write_text(json.dumps(plain(records),indent=2)+"\n")

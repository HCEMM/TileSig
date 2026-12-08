"""Summarize a one-column view with duration weights. Fixed-seed synthetic inputs; no external data.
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

ids=[f"Module {i+1:02}" for i in range(12)]
availability=pd.Series([.92,.76,.84,.68,.88,.79,.60,.73,.83,.65,.71,.81],index=ids)
hours=pd.Series([2,5,3,9,4,7,8,2,6,3,10,4],index=ids)
bench=pd.Series(["Bench A"]*6+["Bench B"]*6,index=ids)
means={name:float((hours.loc[group.index]*availability.loc[group.index]).sum()/hours.loc[group.index].sum())
    for name,group in availability.groupby(bench,sort=False)}
annotation=ts.HeatmapAnnotation(Summary=ts.anno_empty(),annotation_height=28,show_annotation_name=False)
p=heat(availability.to_frame("Availability"),name="Availability",width=34,height=74,
    col=ts.colorRamp2([0,1],["white",NAVY]),vmin=0,vmax=1,row_split=bench,
    row_title=["Bench A","Bench B"],top_annotation=annotation,
    heatmap_legend_param={"title":"Availability fraction","at":[0,.5,1]})
def summary(ctx):
    frame=ctx.inset(left=.23,right=.04,top=.22,bottom=.23)
    data=frame.scaled(xlim=(.5,2.5),ylim=(0,1))
    for tick in [0,.5,1]:
        data.line(.5,tick,2.5,tick,color="#d7dfe7",width=1)
        data.text(str(tick),x=.40,y=tick,fontsize=pt(8),anchor="end")
    for i,(name,value) in enumerate(means.items(),start=1):
        data.rect(i-.30,0,.60,value,fill=NAVY if i==1 else AMBER)
        data.text("A" if i==1 else "B",x=i,y=-.19,fontsize=pt(9))
    ctx.text("Duration-weighted mean",x=.5,y=.07,fontsize=pt(9))
ts.decorate_annotation(p,"top_annotation:Summary",summary)
plots["duration_weighted_availability"]=p
records["availability"]=availability.to_dict()
records["operating_hours"]=hours.to_dict()
records["weighted_means"]=means
records["unweighted_means"]=availability.groupby(bench,sort=False).mean().to_dict()

for name,plot in plots.items():
    for fmt in ("png","svg","pdf"):
        plot.save(output/('06_ts_weighted'+"__"+name+"."+fmt))
(output/('06_ts_weighted'+"__metadata.json")).write_text(json.dumps(plain(records),indent=2)+"\n")

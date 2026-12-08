from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
import tilesig as ts

output = Path(sys.argv[1]) if len(sys.argv)>1 else Path("annotation-output")
output.mkdir(parents=True,exist_ok=True)

BLUE, TEAL, OCHRE = "#245a81", "#2b8c7e", "#b87932"
GROUP_COLORS = {"Line A":BLUE,"Line B":OCHRE,"Line C":TEAL}

def process():
    rng=np.random.default_rng(31017)
    t=np.linspace(0,2*np.pi,16)
    amplitude=np.linspace(.6,1.5,12)
    values=amplitude[:,None]*np.cos(t[None,:]+np.linspace(0,1.8,12)[:,None])
    values+=rng.normal(0,.1,values.shape)
    return pd.DataFrame(values,index=[f"Unit {i+1:02}" for i in range(12)],
                        columns=[f"Stage {i+1:02}" for i in range(16)])

def batches():
    values=process()
    return pd.Series(["Line A"]*4+["Line B"]*4+["Line C"]*4,index=values.index,name="Production line")

def samples():
    rng=np.random.default_rng(31018)
    return pd.Series([rng.normal(i/8,.25+(i%3)*.07,45) for i in range(12)],
                     index=process().index,name="Replicate response")

def heatmap(values=None,**options):
    defaults=dict(z_score=False,row_cluster=False,col_cluster=False,use_gpu=False,
        width=100,height=75,dpi=150,random_state=31,cluster_border_width=0,
        name="Response",col=ts.colorRamp2([-2,0,2],["#2166ac","#ffffff","#b2182b"]),
        row_names_gp={"fontsize":8},column_names_gp={"fontsize":8},
        heatmap_legend_param={"title_gp":{"fontsize":9},"labels_gp":{"fontsize":8}})
    defaults.update(options)
    for alias,native in [("cluster_rows","row_cluster"),("cluster_columns","col_cluster")]:
        if alias in options:defaults.pop(native,None)
    return ts.Heatmap(process() if values is None else values,**defaults)

def row_track(track,name="Detail",size=16,**settings):
    return ts.rowAnnotation(**{name:track},annotation_width=size,
        annotation_name_gp={"fontsize":8},**settings)

def column_track(track,name="Detail",size=14,**settings):
    return ts.HeatmapAnnotation(**{name:track},annotation_height=size,
        annotation_name_gp={"fontsize":8},**settings)

plots={}
records={}

CASE_ID='03_ts_collections'

# Assemble a small dashboard of aligned tracks
values=process();confidence=pd.Series(np.linspace(.1,.95,12),index=values.index)
annotation=ts.rowAnnotation(Line=batches(),Calibration=ts.anno_points(confidence,which="row",ylim=(0,1)),
    Action=ts.anno_text(pd.Series(["Check" if i%4==0 else "Routine" for i in range(12)],index=values.index),which="row",gp={"fontsize":8}),
    col={"Line":GROUP_COLORS},annotation_width=[4,18,23],gap=[1,2],
    show_legend={"Line":True},show_annotation_name={"Line":False,"Calibration":True,"Action":True},
    border={"Line":False,"Calibration":True,"Action":False},annotation_name_gp={"fontsize":8})
plots["dashboard"]=heatmap(left_annotation=annotation,column_title="Three tracks with different jobs")
records["track_names"]=ts.get_annotation_names(annotation)

for key,plot in plots.items():
    stem=CASE_ID+"__"+key
    for fmt in ("png","svg","pdf"):
        target=output/(stem+"."+fmt)
        if isinstance(plot,ts.HeatmapAnnotation):plot.save(target,dpi=150,length_mm=80)
        elif isinstance(plot,ts.TextBox):plot.save(target,dpi=150)
        else:plot.save(target)
if "visited" in globals():records["visited_ids"]=visited
(output/(CASE_ID+"__records.json")).write_text(json.dumps(records,indent=2,default=str)+"\n")

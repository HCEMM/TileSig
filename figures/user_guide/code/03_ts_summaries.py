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

CASE_ID='03_ts_summaries'

# Summarise exactly the groups being shown
values=process();plots["items"]=heatmap(right_annotation=row_track(ts.anno_summary(which="row"),"Row summary",size=22),
    column_title="Per-item summary of the displayed matrix")
rng=np.random.default_rng(31020)
states=pd.DataFrame({"Outcome":rng.choice(["Pass","Review","Fail"],12,p=[.6,.25,.15])},index=values.index)
cat=ts.anno_summary(mode="slice",axis=False,which="column")
h=heatmap(states,col={"Pass":TEAL,"Review":OCHRE,"Fail":"#a34732"},row_split=batches(),
    top_annotation=column_track(cat,"Proportions",size=18),width=22,height=80,name="Outcome")
plots["categorical"]=h
h._compute_layout();records["slice_proportions"]=h.top_annotations[0].summary_data(h).to_dict()
scalar=pd.DataFrame({"Offset":np.linspace(-1,1.5,12)},index=values.index)
plots["numeric"]=heatmap(scalar,row_split=batches(),width=22,height=80,
    top_annotation=column_track(ts.anno_summary(mode="slice",axis=False,box_color=BLUE),"Distribution",size=18))

for key,plot in plots.items():
    stem=CASE_ID+"__"+key
    for fmt in ("png","svg","pdf"):
        target=output/(stem+"."+fmt)
        if isinstance(plot,ts.HeatmapAnnotation):plot.save(target,dpi=150,length_mm=80)
        elif isinstance(plot,ts.TextBox):plot.save(target,dpi=150)
        else:plot.save(target)
if "visited" in globals():records["visited_ids"]=visited
(output/(CASE_ID+"__records.json")).write_text(json.dumps(records,indent=2,default=str)+"\n")

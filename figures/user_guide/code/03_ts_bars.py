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

CASE_ID='03_ts_bars'

# Separate totals, components and side-by-side bars
values=process();counts=pd.DataFrame({"Accepted":np.arange(12)+12,"Review":np.arange(12)%4+1},index=values.index)
for key,beside in [("stacked",False),("beside",True)]:
    track=ts.anno_barplot(counts,which="row",colors=[TEAL,OCHRE],beside=beside,bar_width=.7,
        show_legend=True,axis_param={"gp":{"fontsize":8}},background=False)
    plots[key]=heatmap(right_annotation=row_track(track,"Checked pieces",size=24),column_title="Counts: "+key)
signed=pd.Series(np.linspace(-.8,.8,12),index=values.index)
plots["signed"]=heatmap(right_annotation=row_track(ts.anno_barplot(signed,which="row",baseline=0,
    colors=BLUE,add_numbers=True,numbers_format=lambda v:f"{v:.1f}",numbers_gp={"fontsize":7}),"Offset",size=26))
proportions=counts.div(counts.sum(axis=1),axis=0)
plots["proportions"]=heatmap(right_annotation=row_track(ts.anno_barplot(proportions,which="row",
    colors=[TEAL,OCHRE],ylim=(0,1),axis_param={"at":[0,.5,1]}),"Fraction",size=24))
records["proportion_sums"]=proportions.sum(axis=1).tolist()

for key,plot in plots.items():
    stem=CASE_ID+"__"+key
    for fmt in ("png","svg","pdf"):
        target=output/(stem+"."+fmt)
        if isinstance(plot,ts.HeatmapAnnotation):plot.save(target,dpi=150,length_mm=80)
        elif isinstance(plot,ts.TextBox):plot.save(target,dpi=150)
        else:plot.save(target)
if "visited" in globals():records["visited_ids"]=visited
(output/(CASE_ID+"__records.json")).write_text(json.dumps(records,indent=2,default=str)+"\n")

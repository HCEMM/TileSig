"""Build an overview entirely from metadata. Fixed-seed synthetic data; no external files.
"""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
import tilesig as ts

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path("composition-output")
output.mkdir(parents=True,exist_ok=True)
NAVY,BLUE,AMBER="#0e4380","#739dff","#b77932"
REGIONS={"Valley":NAVY,"Ridge":AMBER,"Coast":"#398b83"}

def campaign():
    rng=np.random.default_rng(41017)
    sites=[f"Station {i+1:02}" for i in range(12)]
    phase=np.linspace(-1,1,12)
    air=phase[:,None]*np.cos(np.linspace(0,3,10))[None,:]+rng.normal(0,.15,(12,10))
    water=np.sin(phase[:,None]*2+np.linspace(0,2,6)[None,:])+rng.normal(0,.12,(12,6))
    return (pd.DataFrame(air,index=sites,columns=[f"Day {i+1:02}" for i in range(10)]),
            pd.DataFrame(water,index=sites,columns=[f"Visit {i+1:02}" for i in range(6)]))

def regions():
    return pd.Series(["Valley"]*4+["Ridge"]*4+["Coast"]*4,index=campaign()[0].index,name="Region")

def heat(values=None,name="Air",**options):
    defaults=dict(z_score=False,row_cluster=False,col_cluster=False,use_gpu=False,
        width=55,height=65,dpi=150,random_state=41,cluster_border_width=0,
        col=ts.colorRamp2([-1.6,0,1.6],["#245a81","#ffffff","#b77932"]),
        row_names_gp={"fontsize":9},column_names_gp={"fontsize":8.5},
        column_title=name+" anomaly",column_title_gp={"fontsize":11},
        heatmap_legend_param={"title_gp":{"fontsize":9},"labels_gp":{"fontsize":8.5}})
    defaults.update(options)
    for alias,native in [("cluster_rows","row_cluster"),("cluster_columns","col_cluster")]:
        if alias in options:defaults.pop(native,None)
    return ts.Heatmap(campaign()[0] if values is None else values,name=name,**defaults)

def region_track():
    return ts.rowAnnotation(Region=regions(),col={"Region":REGIONS},simple_anno_size=4,
        annotation_name_side="top",annotation_name_rot=0,annotation_name_gp={"fontsize":9})

def plain(value):
    if isinstance(value,np.ndarray):return value.tolist()
    if isinstance(value,dict):return {str(k):plain(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [plain(v) for v in value]
    if isinstance(value,np.generic):return value.item()
    return value

plots={}
records={}

air,_=campaign()
load=pd.Series(np.linspace(.2,1.4,12),index=air.index)
bars=ts.rowAnnotation(Load=ts.anno_barplot(load,which="row",gp={"fill":NAVY},axis_param={"side":"top"}),annotation_width=20,
    annotation_name_rot=0,annotation_name_gp={"fontsize":10})
names=ts.rowAnnotation(Station=ts.anno_text(pd.Series(air.index,index=air.index),which="row",
    gp={"fontsize":10},location=0,just="left"),annotation_width=26,show_annotation_name=False)
plots["metadata_dashboard"]=ts.HeatmapList(region_track(),bars,names,gap_mm=[4,6],column_title="Station metadata overview")
for name,plot in plots.items():
    for fmt in ("png","svg","pdf"):
        plot.save(output/("04_ts_annotations_only__"+name+"."+fmt))
(output/("04_ts_annotations_only__metadata.json")).write_text(json.dumps(plain(records),indent=2)+"\n")

"""Measure the key, its body and the exported pack. Synthetic inputs; no external data.
"""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
import tilesig as ts

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path("legend-output")
output.mkdir(parents=True,exist_ok=True)
NAVY,BLUE,AMBER,TEAL="#0e4380","#739dff","#b77932","#398b83"
STATES={"Ready":NAVY,"Review":AMBER,"Held":TEAL}
RAMP=ts.colorRamp2([-2,0,2],["#245a81","#ffffff","#b77932"],na_col="#bec5cc")

def readings():
    rng=np.random.default_rng(52019)
    values=np.linspace(-1.5,1.5,8)[:,None]*np.cos(np.linspace(0,2.7,12))[None,:]
    values+=rng.normal(0,.12,values.shape)
    return pd.DataFrame(values,index=[f"Module {i+1:02}" for i in range(8)],
        columns=[f"Run {i+1:02}" for i in range(12)])

def context():
    columns=readings().columns
    return pd.DataFrame({"State":["Ready","Review","Held"]*4,
        "Load":np.linspace(.1,.9,12)},index=columns)

def heat(**options):
    defaults=dict(name="Deviation",col=RAMP,vmin=-2,vmax=2,z_score=False,row_cluster=False,col_cluster=False,
        use_gpu=False,dpi=160,width=72,height=48,cluster_border_width=0,
        row_names_gp={"fontsize":9},column_names_gp={"fontsize":8},
        heatmap_legend_param={"title":"Deviation (a.u.)","at":[-2,0,2],
            "labels_gp":{"fontsize":9},"title_gp":{"fontsize":10}})
    defaults.update(options)
    return ts.Heatmap(readings(),**defaults)

def scale(title="Deviation (a.u.)",**options):
    return ts.Legend(col_fun=RAMP,title=title,**options)

def states(title="Module state",**options):
    return ts.Legend(labels=list(STATES),colors=list(STATES.values()),title=title,**options)

def plain(value):
    if isinstance(value,np.ndarray):return value.tolist()
    if isinstance(value,dict):return {str(k):plain(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [plain(v) for v in value]
    if isinstance(value,np.generic):return value.item()
    return value

plots={}
records={}

key=scale("Measured scale",at=[-2,0,2],legend_height=32)
pack=ts.packLegend(key,states(),direction="horizontal",gap_mm=9)
records["single_mm"]=key.measure(dpi=160)
records["body_mm"]=ts.legend_body_size(key,dpi=160)
records["pack_no_padding_mm"]=ts.legend_size(pack,dpi=160)
records["pack_with_padding_mm"]=pack.measure(dpi=160)
records["pack_pixels"]=pack.measure(dpi=160,unit="px")
plots["measured_pack"]=pack
svg=ts.draw(key)
assert isinstance(svg,str) and "<svg" in svg

for name,plot in plots.items():
    for fmt in ("png","svg","pdf"):
        path=output/('05_ts_measure'+"__"+name+"."+fmt)
        if isinstance(plot,(ts.Legend,ts.PackedLegends)):plot.save(path,dpi=160)
        else:plot.save(path)
(output/('05_ts_measure'+"__metadata.json")).write_text(json.dumps(plain(records),indent=2)+"\n")

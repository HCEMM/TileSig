"""Declare unequal bins and edge membership. Fixed local synthetic inputs.
"""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
import tilesig as ts

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path("prism-output")
output.mkdir(parents=True,exist_ok=True)
DPI=150
NAVY,AMBER,TEAL="#0e4380","#b77932","#398b83"
RAMP=ts.colorRamp2([0,4,10],["#ffffff","#b9cee6",NAVY])

def readings():
    y=np.linspace(-1.5,1.5,6)[:,None];x=np.linspace(-1.8,1.8,8)[None,:]
    data=np.round(.7+8*np.exp(-((x-.3)**2+(y+.2)**2))+.3*(x+1.8),1)
    data[0,0]=0;data[-1,-1]=10
    return pd.DataFrame(data,index=[f"Sensor {i+1:02}" for i in range(6)],columns=[f"Pass {i+1:02}" for i in range(8)])

def common():
    return dict(col=RAMP,vmin=0,vmax=10,name="Readout",z_score=False,row_cluster=False,col_cluster=False,
        use_gpu=False,dpi=DPI,width=88,height=60,cluster_border_width=0,
        row_names_gp={"fontsize":9},column_names_gp={"fontsize":8},
        heatmap_legend_param={"title":"Readout (a.u.)","at":[0,5,10],"labels_gp":{"fontsize":9},"title_gp":{"fontsize":10}})

def projected(data=None,**options):
    defaults=common();defaults.update(base_color="white")
    for alias,native in [("cluster_rows","row_cluster"),("cluster_columns","col_cluster")]:
        if alias in options:defaults.pop(native,None)
    defaults.update(options)
    return ts.Heatmap3D(readings() if data is None else data,**defaults)

def flat(data=None,**options):
    defaults=common();defaults.update(options)
    return ts.Heatmap(readings() if data is None else data,**defaults)

def samples():
    rng=np.random.default_rng(12029)
    return {f"Bench {i+1}":rng.normal(2+i*.65,.55+i*.1,80) for i in range(4)}

def histogram(data=None,**options):
    defaults=dict(bins=8,range=(0,6),stat="count",use_3d=True,base_color="white",name="Bin count",
        dpi=DPI,width=68,height=80,use_gpu=False,row_names_gp={"fontsize":8},column_names_gp={"fontsize":9},
        cluster_border_width=0,col=ts.colorRamp2([0,35],["white",NAVY]))
    defaults.update(options)
    return ts.frequencyHeatmap(samples() if data is None else data,**defaults)

def canvas(callback,title,width=100,height=48):
    return ts.Heatmap([[0]],col=["white","white"],name="Canvas",layer_fun=callback,width=width,height=height,
        z_score=False,row_cluster=False,col_cluster=False,dpi=DPI,use_gpu=False,show_row_names=False,
        show_column_names=False,show_heatmap_legend=False,cluster_border_width=0,column_title=title)

def plain(value):
    if isinstance(value,pd.DataFrame):return plain(value.to_dict(orient="split"))
    if isinstance(value,pd.Series):return plain(value.to_dict())
    if isinstance(value,np.ndarray):return value.tolist()
    if isinstance(value,dict):return {str(k):plain(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):return [plain(v) for v in value]
    if isinstance(value,np.generic):return value.item()
    return value

def snapshot(plot):
    ts.prepare(plot)
    if isinstance(plot,ts.HeatmapList):return {str(i):snapshot(view) for i,view in enumerate(plot._composed_views)}
    result={"rows":list(plot.row_names),"columns":list(plot.col_names),"display_values":np.asarray(plot._matrix_sorted),
        "colour_limits":[plot.vmin,plot.vmax],"page_mm":ts.ht_size(plot)}
    if hasattr(plot,"distribution_edges"):result.update(edges=plot.distribution_edges,stat=plot.distribution_stat,support=plot.distribution_support)
    return result

plots={}
records={}

data={"Edge sample":[0,1,1,2,3,4,5]}
for label,right in [("right_closed",True),("left_closed",False)]:
    plots[label]=histogram(data,breaks=[0,1,3,5],right=right,stat="density",name="Bin density",range=(0,5),
        width=32,height=60,col=ts.colorRamp2([0,.5],["white",NAVY]),column_title=label.replace("_"," "))
    records[label]=plots[label].df
records["source_values"]=data
boundary=ts.frequencyHeatmap({"Five observations":[0,1,2,3,4]},breaks=[0,2,4],range=(1,3),stat="proportion")
np.testing.assert_allclose(boundary.df.iloc[:,0].to_numpy(),[2/5,3/5])
records["explicit_edges_override_range"]={"breaks":[0,2,4],"range":[1,3],"source_values":[0,1,2,3,4],"descending_proportions":boundary.df.iloc[:,0].to_numpy()}

records["views"]={name:snapshot(plot) for name,plot in plots.items()}
for name,plot in plots.items():
    for fmt in ("png","svg","pdf"):
        plot.save(output/('12_ts_bins'+"__"+name+"."+fmt))
(output/('12_ts_bins'+"__metadata.json")).write_text(json.dumps(plain(records),indent=2)+"\n")

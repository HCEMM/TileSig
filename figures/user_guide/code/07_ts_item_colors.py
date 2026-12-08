"""Bind one-type bar colours to original run IDs. Fixed-seed synthetic inputs; no external data.
"""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
import tilesig as ts

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path("event-output")
output.mkdir(parents=True,exist_ok=True)
DPI=150
NAVY,AMBER,TEAL="#0e4380","#b77932","#398b83"
COLORS={"Shift":NAVY,"Drop":AMBER,"Noise":TEAL}
TYPES=list(COLORS)

def event_table():
    rng=np.random.default_rng(73021)
    flags=rng.random((8,12,3))<np.array([.22,.13,.18])
    flags[-1,:,:]=False;flags[:,-1,:]=False
    flags[0,0,:]=[True,False,True]
    flags[1,1,:]=[False,True,False]
    flags[2,2,:]=[True,True,True]
    cells=[[";".join(t for k,t in enumerate(TYPES) if flags[i,j,k]) for j in range(12)] for i in range(8)]
    return pd.DataFrame(cells,index=[f"Module {i+1:02}" for i in range(8)],columns=[f"Run {i+1:02}" for i in range(12)])

def onco(data=None,**options):
    defaults=dict(col=COLORS,name="Inspection events",dpi=DPI,width=82,height=58,use_gpu=False,
        cmap=["#f0f3f6","#f0f3f6"],
        show_column_names=True,row_names_gp={"fontsize":9},column_names_gp={"fontsize":8},
        pct_gp={"fontsize":9},cluster_border_width=0,
        annotation_legend_param={"Alterations":{"title":"Event type"}})
    defaults.update(options)
    return ts.oncoPrint(event_table() if data is None else data,**defaults)

def frame_context(f,x,y,w,h):return ts.DrawingContext(f,x-w/2,y-h/2,w,h)

def marker_functions():
    return {"background":ts.alter_graphic(fill="#f0f3f6",horiz_margin=.5,vertical_margin=.5),
        "Shift":ts.alter_graphic(width=.82,height=.76,fill=NAVY),
        "Drop":ts.alter_graphic(width=.82,height=.22,fill=AMBER),
        "Noise":ts.alter_graphic("point",width=.72,height=.72,fill=TEAL)}

def event_key():
    graphics=[lambda ctx:ctx.rect(.08,.12,.84,.76,fill=NAVY),
        lambda ctx:ctx.rect(.08,.39,.84,.22,fill=AMBER),
        lambda ctx:ctx.circle(radius=.18,fill=TEAL)]
    return ts.Legend(labels=TYPES,title="Event marks",graphics=graphics,grid_width=5,grid_height=4,
        labels_gp={"fontsize":9},title_gp={"fontsize":10})

def custom_onco(data=None,**options):
    defaults=dict(alter_fun=marker_functions(),heatmap_legend_list=[event_key()],
        top_annotation=ts.HeatmapAnnotation(Events=ts.anno_oncoprint_barplot(),annotation_height=18,
            show_annotation_name=False,show_legend=False))
    defaults.update(options)
    return onco(data,**defaults)

def plain(value):
    if isinstance(value,np.ndarray):return value.tolist()
    if isinstance(value,dict):return {str(k):plain(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):return [plain(v) for v in value]
    if isinstance(value,np.generic):return value.item()
    return value

def snapshot(plot):
    ts.prepare(plot)
    if isinstance(plot,ts.HeatmapList):return {str(i):snapshot(p) for i,p in enumerate(plot._composed_views)}
    result={"rows":list(plot.row_names),"columns":list(plot.col_names),"page_mm":ts.ht_size(plot)}
    if hasattr(plot,"alterations"):
        result.update(events=plot.alterations.reindex(index=plot.row_names,columns=plot.col_names).to_dict(orient="split"),
            type_counts=dict(plot.alteration_counts),percentages=plot.alteration_percentages.to_dict(),colors=plot.alteration_colors)
        for side in ["top","bottom","left","right"]:
            bars={}
            for track in getattr(plot,side+"_annotations"):
                if isinstance(track,ts.OncoPrintBarAnnotation):bars[track.label or "Events"]=track._resolved(plot).df.to_dict(orient="split")
            if bars:result[side+"_bars"]=bars
    return result

plots={}
records={}

data=event_table()
phase=pd.Series(["Early"]*4+["Middle"]*4+["Late"]*4,index=data.columns)
phase_colors={"Early":NAVY,"Middle":AMBER,"Late":TEAL}
item_colors={run:phase_colors[label] for run,label in phase.items()}
bar=ts.anno_oncoprint_barplot(type="Noise",item_colors=item_colors)
phase_key=ts.Legend(labels=list(phase_colors),colors=list(phase_colors.values()),title="Upper-bar phase",
    labels_gp={"fontsize":9},title_gp={"fontsize":10})
p=custom_onco(top_annotation=ts.HeatmapAnnotation(Noise=bar,annotation_height=20,
        show_annotation_name=False,show_legend=False),heatmap_legend_list=[event_key(),phase_key],
    remove_empty_columns=True,column_order=list(data.columns[::-1]),
    column_title="Upper: Noise counts, coloured by run phase")
plots["identity_bound_bar_colors"]=p
records["bar_colors_by_original_run"]=item_colors

records["views"]={name:snapshot(plot) for name,plot in plots.items()}
for name,plot in plots.items():
    for fmt in ("png","svg","pdf"):
        plot.save(output/('07_ts_item_colors'+"__"+name+"."+fmt))
(output/('07_ts_item_colors'+"__metadata.json")).write_text(json.dumps(plain(records),indent=2)+"\n")

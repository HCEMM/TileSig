"""Build an OncoPrint directly from event records. Fixed-seed synthetic inputs; no external data.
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

sample_ids = [f"S{i:02}" for i in range(1, 11)]
gene_ids = [f"Panel {letter}" for letter in "ABCDEF"]
data = pd.DataFrame([
    ("S02", "Panel A", "Gain"), ("S02", "Panel A", "Variant"),
    ("S02", "Panel A", "Variant"), ("S05", "Panel A", "Loss"),
    ("S01", "Panel B", "Variant"), ("S03", "Panel B", "Gain"),
    ("S06", "Panel B", "Variant"), ("S08", "Panel B", "Loss"),
    ("S01", "Panel C", "Loss"), ("S04", "Panel C", "Loss"),
    ("S09", "Panel C", "Variant"), ("S03", "Panel D", "Gain"),
    ("S03", "Panel D", "Variant"), ("S05", "Panel D", "Variant"),
    ("S06", "Panel D", "Loss"), ("S02", "Panel E", "Variant"),
    ("S08", "Panel E", "Gain"), ("S09", "Panel E", "Gain"),
    ("S04", "Panel F", "Variant"), ("S05", "Panel F", "Loss"),
], columns=["sample", "gene", "event_type"])

plot = ts.oncoPrint(
    data, sample="sample", gene="gene", event="event_type",
    sample_ids=sample_ids, gene_ids=gene_ids,
    col={"Gain": AMBER, "Variant": NAVY, "Loss": TEAL},
    column_title="OncoPrint from long-form event records",
    column_title_gp={"fontsize": 12, "fontface": "bold", "col": "#17354f"},
    row_names_gp={"fontsize": 9}, column_names_gp={"fontsize": 9},
    column_names_rot=0, show_column_names=True, pct_gp={"fontsize": 9},
    cmap=["#f0f3f6", "#f0f3f6"], rect_gp={"col": "white", "lwd": .5},
    annotation_legend_param={"Alterations": {"title": "Event type"}},
    width=116, height=56, dpi=DPI, use_gpu=False,
)
assert plot.alterations.loc["Panel A", "S02"] == ("Gain", "Variant")
assert plot.alteration_percentages["Panel A"] == 20
assert not plot.alterations["S10"].map(bool).any()
plots["full_cohort"] = plot
records["event_records"] = data.to_dict(orient="records")
records["original_sample_denominator"] = len(sample_ids)

records["views"]={name:snapshot(plot) for name,plot in plots.items()}
for name,plot in plots.items():
    for fmt in ("png","svg","pdf"):
        plot.save(output/('07_ts_long_table'+"__"+name+"."+fmt))
(output/('07_ts_long_table'+"__metadata.json")).write_text(json.dumps(plain(records),indent=2)+"\n")

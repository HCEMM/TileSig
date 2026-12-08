"""Read a gene-by-sample OncoPrint. Fixed-seed synthetic inputs; no external data.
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

genes=["TP53","KRAS","PIK3CA","PTEN","CDKN2A","ERBB2"]
samples=[f"Sample {i:02}" for i in range(1,13)]
data=pd.DataFrame("",index=genes,columns=samples)
events={
    "TP53":{1:"Mutation",2:"Mutation",4:"Mutation;Deletion",5:"Mutation",7:"Mutation",10:"Mutation"},
    "KRAS":{2:"Mutation",3:"Mutation",8:"Mutation"},
    "PIK3CA":{5:"Mutation",9:"Mutation;Amplification"},
    "PTEN":{1:"Deletion",6:"Mutation;Deletion"},
    "CDKN2A":{3:"Deletion",4:"Deletion",8:"Deletion",11:"Deletion"},
    "ERBB2":{2:"Amplification",7:"Amplification",12:"Mutation;Amplification"}}
for gene,cells in events.items():
    for sample,types in cells.items():data.loc[gene,f"Sample {sample:02}"]=types
alteration_colors={"Mutation":NAVY,"Amplification":AMBER,"Deletion":"#a9d6ce"}
def mutation(sink,x,y,w,h):frame_context(sink,x,y,w,h).circle(radius=.16,fill=alteration_colors["Mutation"])
def amplification(sink,x,y,w,h):frame_context(sink,x,y,w,h).rect(.1,.1,.8,.2,fill=alteration_colors["Amplification"])
def deletion(sink,x,y,w,h):frame_context(sink,x,y,w,h).rect(.1,.74,.8,.12,fill=alteration_colors["Deletion"])
functions={"background":ts.alter_graphic(fill="#f0f3f6",horiz_margin=.5,vertical_margin=.5),
    "Mutation":mutation,"Amplification":amplification,"Deletion":deletion}
key=ts.Legend(labels=list(alteration_colors),title="Alteration type",
    graphics=[lambda ctx:ctx.circle(radius=.16,fill=alteration_colors["Mutation"]),
        lambda ctx:ctx.rect(.1,.1,.8,.2,fill=alteration_colors["Amplification"]),
        lambda ctx:ctx.rect(.1,.74,.8,.12,fill=alteration_colors["Deletion"])],
    grid_width=5,grid_height=5,labels_gp={"fontsize":9},title_gp={"fontsize":10})
p=onco(data,col=alteration_colors,alter_fun=functions,heatmap_legend_list=[key],
    name="Gene alterations",width=130,height=48,sort="r",pct_digits=1,
    column_title="Synthetic OncoPrint: 12 simulated samples",
    top_annotation=ts.HeatmapAnnotation(Occurrences=ts.anno_oncoprint_barplot(),
        annotation_height=17,show_annotation_name=False,show_legend=False),
    right_annotation=ts.rowAnnotation(Occurrences=ts.anno_oncoprint_barplot(which="row"),
        annotation_width=22,show_annotation_name=False,show_legend=False))
plots["gene_alterations"]=p
records["source_events"]=data.to_dict(orient="split")
records["original_sample_denominator"]=12
records["affected_samples_by_gene"]={gene:int(data.loc[gene].ne("").sum()) for gene in genes}
records["summary_unit"]="Type occurrences; co-occurring types count separately."
records["mark_key"]={"Mutation":"circle","Amplification":"upper strip","Deletion":"lower strip"}
records["synthetic"]=True

records["views"]={name:snapshot(plot) for name,plot in plots.items()}
for name,plot in plots.items():
    for fmt in ("png","svg","pdf"):
        plot.save(output/('07_ts_oncoprint'+"__"+name+"."+fmt))
(output/('07_ts_oncoprint'+"__metadata.json")).write_text(json.dumps(plain(records),indent=2)+"\n")

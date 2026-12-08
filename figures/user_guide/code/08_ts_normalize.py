"""Align absent sets and combinations across sources. Synthetic local inputs; no external dataset.
"""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
import tilesig as ts

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path("overlap-output")
output.mkdir(parents=True,exist_ok=True)
DPI=150
NAVY,AMBER,TEAL="#0e4380","#b77932","#398b83"

def task_sets():
    counts={"111":2,"110":2,"101":1,"011":1,"100":3,"010":2,"001":1}
    names=["Thermal","Seal","Timing"];data={name:[] for name in names};item=1
    for code,count in counts.items():
        for k in range(count):
            for name,bit in zip(names,code):
                if bit=="1":data[name].append(f"Task {item:02}")
            item+=1
    return data

def matrix(**options):return ts.make_comb_mat(task_sets(),**options)

def upset(m=None,**options):
    defaults=dict(dpi=DPI,width=88,height=32,use_gpu=False,comb_col=NAVY,
        show_column_names=True,row_names_gp={"fontsize":9},column_names_gp={"fontsize":8},
        cluster_border_width=0)
    defaults.update(options)
    return ts.UpSet(matrix() if m is None else m,**defaults)

def bar(values,which="column",color=NAVY,**options):
    defaults=dict(which=which,gp={"fill":color},border=False,axis_param={"gp":{"fontsize":8}})
    defaults.update(options)
    return ts.anno_barplot(values,**defaults)

def task_table():
    rng=np.random.default_rng(81027);n=90
    flags=rng.random((n,4))<np.array([.52,.40,.33,.28])
    frame=pd.DataFrame(flags,index=[f"Job {i+1:03}" for i in range(n)],columns=["Thermal","Seal","Timing","Optics"])
    frame["Phase"]=np.repeat(["Pilot","Steady","Audit"],30)
    frame["Minutes"]=np.round(rng.uniform(12,54,n),1)
    frame["Load"]=np.round(rng.uniform(.15,.95,n),2)
    return frame

def cohorts():
    table=task_table()
    matrices=[ts.make_comb_mat(part[["Thermal","Seal","Timing"]]) for _,part in table.groupby("Phase",sort=False)]
    matrices=ts.normalize_comb_mat(matrices)
    return table,matrices

def ranges():
    def frame(rows):return pd.DataFrame(rows,columns=["chrom","start","end"])
    return {"Scan A":frame([("chrQ",0,10),("chrQ",8,15),("chrQ",30,40)]),
            "Scan B":frame([("chrQ",5,20),("chrQ",35,45)]),
            "Scan C":frame([("chrQ",12,18),("chrQ",40,50)])}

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
    if isinstance(plot,ts.HeatmapList):return {str(i):snapshot(p) for i,p in enumerate(plot._composed_views)}
    result={"rows":list(plot.row_names),"columns":list(plot.col_names),"page_mm":ts.ht_size(plot)}
    if hasattr(plot,"combination_matrix"):
        result.update(source=ts.comb_summary(ts.upset_source_matrix(plot)),displayed_sizes=plot.combination_sizes,
            colors=plot.upset_colors,queries=plot.upset_queries,set_on_rows=plot._upset_set_on_rows)
    return result

plots={}
records={}

a=ts.make_comb_mat({"Thermal":["A1","A2"],"Seal":["A2"]})
b=ts.make_comb_mat({"Timing":["B1"],"Thermal":["B1","B2"]})
aligned=ts.normalize_comb_mat(a,b,full_comb_sets=True,complement_set=True)
for label,m in zip(["source_A","source_B"],aligned):
    plots[label]=upset(m,set_order=[0,1,2],comb_order=list(range(len(ts.comb_name(m)))),column_title=label.replace("_"," "))
    records[label]=ts.comb_summary(m)
known=ts.make_comb_mat({"Thermal":["K1"],"Seal":["K1"]},universal_set=["K1","K2"])
ordinary=ts.normalize_comb_mat(known)
nonzero=ts.normalize_comb_mat(known,full_comb_sets=True)
including_outside=ts.normalize_comb_mat(known,full_comb_sets=True,complement_set=True)
assert ts.complement_size(ordinary)==1
assert ts.complement_size(nonzero)==0
assert ts.complement_size(including_outside)==1
records["outside_normalization"]={"ordinary":ts.comb_size(ordinary),"full_nonzero":ts.comb_size(nonzero),"full_with_outside":ts.comb_size(including_outside)}

records["views"]={name:snapshot(plot) for name,plot in plots.items()}
for name,plot in plots.items():
    for fmt in ("png","svg","pdf"):
        plot.save(output/('08_ts_normalize'+"__"+name+"."+fmt))
(output/('08_ts_normalize'+"__metadata.json")).write_text(json.dumps(plain(records),indent=2)+"\n")

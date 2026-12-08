"""Runnable annotation/config/composition/export gallery; no external inputs."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import tilesig as ts
out=Path(sys.argv[1] if len(sys.argv)>1 else 'heatmap-gallery');out.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(12)
frame=pd.DataFrame(rng.normal(size=(12,8)),index=[f'gene_{i}' for i in range(12)],columns=[f'cell_{i}' for i in range(8)])
metadata=pd.DataFrame({'Group':pd.Categorical(['A']*4+['B']*4)},index=frame.columns)
top=ts.HeatmapAnnotation(df=metadata,col={'Group':{'A':'#4477AA','B':'#EE6677'}},simple_anno_size=4)
right=ts.rowAnnotation(mean=ts.anno_barplot(frame.mean(axis=1),which='row',axis=True))
config=ts.HeatmapConfig(z_score=False,row_cluster=False,col_cluster=False,width_mm=90,height_mm=65,dpi=120,use_gpu=False)
config.to_yaml(out/'config.yaml')
h=ts.Heatmap(frame,top_annotation=top,right_annotation=right,config=config,name='Signal',col=ts.colorRamp2([-3,0,3],['#2166AC','white','#B2182B']),vmin=-3,vmax=3)
for fmt in ['png','svg','pdf']:h.save(out/f'heatmap.{fmt}')
# The same engine handles independent aligned heatmaps and specialized plots.
second=ts.Heatmap(frame.iloc[:,:4],config=config,name='Subset',show_row_names=False)
(h+second).save(out/'composition.svg')
ts.UpSet(ts.make_comb_mat({'A':['a','b','c'],'B':['b','c','d'],'C':['c','e']}),dpi=120).save(out/'upset.svg')
onco=pd.DataFrame([['M','A','M;A',''],['','M','','A']],index=['GeneA','GeneB'],columns=list('WXYZ'))
ts.oncoPrint(onco,col={'M':'#CC3311','A':'#0077BB'},dpi=120).save(out/'oncoprint.svg')
print(out.resolve())

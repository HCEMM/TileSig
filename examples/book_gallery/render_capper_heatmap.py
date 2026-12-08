"""Capper methylation showcase using existing public heatmap/Leiden APIs.
Run prepare, cluster, then render. No download or original-data modification.
"""
from pathlib import Path
import argparse,json,os,sys,time,hashlib,resource
# Explicit per-process virtual-address guard also bounds resident memory.
resource.setrlimit(resource.RLIMIT_AS,(48_000_000_000,48_000_000_000))
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
 os.environ[key]='2'
import numpy as np
import pandas as pd

def write(path,data):path.write_text(json.dumps(data,indent=2)+'\n')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def prepare(a):
 import h5py
 a.work.mkdir(parents=True,exist_ok=True)
 with h5py.File(a.input,'r') as f:
  d=f['betaValues'];nr,nc=d.shape
  ids=f['probeIDs'].asstr()[:];samples=f['sampleIDs'].asstr()[:];dx=f['Dx'].asstr()[:]
  assert nr==len(ids) and nc==len(samples)==len(dx)
  assert len(set(ids))==nr and len(set(samples))==nc
  variance=np.full(nr,np.nan);mean=np.full(nr,np.nan);sd=np.full(nr,np.nan)
  invalid=0;constant=0;minimum=np.inf;maximum=-np.inf
  for start in range(0,nr,1000):
   block=d[start:start+1000,:]
   valid=np.isfinite(block).all(axis=1)
   invalid+=int((~valid).sum())
   good=block[valid]
   if len(good):
    minimum=min(minimum,float(good.min()));maximum=max(maximum,float(good.max()))
    vv=good.var(axis=1,dtype=np.float64,ddof=0);mu=good.mean(axis=1,dtype=np.float64)
    indices=start+np.flatnonzero(valid)
    variance[indices]=vv;mean[indices]=mu;sd[indices]=np.sqrt(vv)
    constant+=int((vv==0).sum())
   if start%50000==0:print('QC/variance rows:',min(start+1000,nr),'/',nr,flush=True)
  assert 0<=minimum<=maximum<=1,'Input outside beta 0..1 scale; inspect before proceeding'
  usable=np.flatnonzero(np.isfinite(variance)&(variance>0))
  assert len(usable)>=a.top
  selected=usable[np.argsort(-variance[usable],kind='stable')[:a.top]]
  output=np.lib.format.open_memmap(a.work/'beta.npy',mode='w+',dtype=np.float32,shape=(a.top,nc))
  levels=sorted(set(dx));masks=[np.flatnonzero(dx==kind) for kind in levels]
  profiles=np.empty((a.top,len(levels)),dtype=np.float64)
  destination=np.full(nr,-1,dtype=np.int64);destination[selected]=np.arange(a.top)
  for start in range(0,nr,1000):
   local=np.flatnonzero(destination[start:start+1000]>=0)
   if not len(local):continue
   # Sequential source blocks respect the file's 10 x 1000 compressed chunks.
   block=d[start:start+1000,:][local,:];original=start+local;target=destination[original]
   output[target,:]=block.astype(np.float32)
   # Graph-only standardization; displayed values remain original beta values.
   for j,cols in enumerate(masks):
    profiles[target,j]=(block[:,cols].mean(axis=1,dtype=np.float64)-mean[original])/sd[original]
   if start%50000==0:print('Selected beta/profile rows scanned:',start,flush=True)
  output.flush();np.save(a.work/'profiles.npy',profiles)
  pd.DataFrame({'probe_id':ids[selected],'source_row':selected,'beta_variance':variance[selected],'beta_mean':mean[selected],'beta_sd':sd[selected]}).to_csv(a.work/'probes.tsv',sep='\t',index=False)
  pd.DataFrame({'sample_id':samples,'Dx':dx}).to_csv(a.work/'samples.tsv',sep='\t',index=False)
  np.save(a.work/'column_order.npy',np.concatenate([np.flatnonzero(dx==kind) for kind in levels]))
  write(a.work/'prepared.json',dict(input_shape=[nr,nc],selected_probes=a.top,selected_shape=[a.top,nc],source_file=a.input.name,source_file_bytes=a.input.stat().st_size,source_mtime_ns=a.input.stat().st_mtime_ns,source_dataset='betaValues',source_dtype=str(d.dtype),source_chunks=d.chunks,source_compression=d.compression,dx_counts={kind:int((dx==kind).sum()) for kind in levels},excluded_nonfinite_probes=invalid,excluded_constant_probes=constant,full_finite_row_range=[minimum,maximum],variance_ddof=0,selection='top finite nonconstant probe variance, descending; source order breaks ties',display='original beta values float32, z_score=False, vmin=0, vmax=1',graph_representation='91 Dx group means of per-probe standardized beta values; source-label-informed representation',raw_data_modified=False))
 print('Preparation saved',flush=True)

def cluster(a):
 # Fail before expensive graph work if optional community dependencies are absent.
 import igraph,leidenalg
 import tilesig as ts
 from scipy.spatial import cKDTree
 from scipy import sparse
 profiles=np.load(a.work/'profiles.npy')
 ids=pd.read_csv(a.work/'probes.tsv',sep='\t').probe_id.astype(str)
 n,d=profiles.shape;k=15
 required=24*n*d+512*n+256*n*(k+1)+1024*n*k+1024*(n+1)
 assert required<=4*1024**3 and np.isfinite(profiles).all()
 signature=dict(profiles_sha256=digest(a.work/'profiles.npy'),shape=[n,d],n_neighbors=k,metric='euclidean',eps=0.,workers=8,graph_policy='binary union kNN, remove own ID exactly as existing embedding adapter')
 meta_path=a.work/'graph_checkpoint.json';neighbor_path=a.work/'neighbors.npy';graph_path=a.work/'probe_knn.npz'
 if meta_path.exists():
  meta=json.loads(meta_path.read_text());assert meta['signature']==signature,'Graph cache representation changed'
 else:
  meta={'signature':signature,'rows_complete':0};write(meta_path,meta)
 if not graph_path.exists():
  mode='r+' if neighbor_path.exists() else 'w+'
  neighbors=np.lib.format.open_memmap(neighbor_path,mode=mode,dtype=np.int64,shape=(n,k+1))
  tree=cKDTree(profiles)
  for begin in range(meta['rows_complete'],n,4096):
   end=min(n,begin+4096)
   _,neighbors[begin:end]=tree.query(profiles[begin:end],k=k+1,eps=0.,workers=8)
   neighbors.flush();meta['rows_complete']=end;write(meta_path,meta)
   print('Exact 91-dimensional neighbours:',end,'/',n,flush=True)
  chosen=np.concatenate([near[near!=i][:k] for i,near in enumerate(neighbors)])
  graph=sparse.csr_matrix((np.ones(len(chosen)),(np.repeat(np.arange(n),k),chosen)),shape=(n,n))
  graph=graph.maximum(graph.T);sparse.save_npz(graph_path,graph)
  meta['graph_saved']=True;write(meta_path,meta)
 else:graph=sparse.load_npz(graph_path)
 print('Saved exact union 15NN graph; CPU Leiden:',graph.shape,graph.nnz,flush=True)
 result=ts.cluster_cells(graph=graph,cell_ids=ids,method='leiden',resolution=1.,random_state=17,max_bytes=4*1024**3)
 labels='L'+result.labels.astype(int).add(1).astype(str)
 counts=labels.value_counts();levels=sorted(counts.index,key=lambda s:(-counts[s],int(s[1:])))
 order=np.concatenate([np.flatnonzero(labels.to_numpy()==group) for group in levels])
 np.save(a.work/'row_order.npy',order)
 pd.DataFrame({'probe_id':ids.to_numpy(),'probe_leiden':labels.to_numpy()}).to_csv(a.work/'communities.tsv',sep='\t',index=False)
 write(a.work/'clustering.json',dict(report=result.report,graph_construction=signature,axis='CpG probes, not samples or genes',row_levels=levels,community_counts={key:int(counts[key]) for key in levels},input_representation='Dx-informed mean standardized beta profiles, all 91 dimensions retained; no PCA',ordering='communities by decreasing size; variance rank within each community'))
 print('Leiden saved:',len(levels),'communities',flush=True)

def render(a):
 import tilesig as ts
 import colorsys
 p=json.loads((a.work/'prepared.json').read_text());c=json.loads((a.work/'clustering.json').read_text())
 a.output.mkdir(parents=True,exist_ok=True)
 beta=np.load(a.work/'beta.npy',mmap_mode='r');rr=np.load(a.work/'row_order.npy');cc=np.load(a.work/'column_order.npy')
 probes=pd.read_csv(a.work/'probes.tsv',sep='\t');samples=pd.read_csv(a.work/'samples.tsv',sep='\t');communities=pd.read_csv(a.work/'communities.tsv',sep='\t')
 matrix=beta[np.ix_(rr,cc)]
 frame=pd.DataFrame(matrix,index=probes.probe_id.to_numpy()[rr],columns=samples.sample_id.to_numpy()[cc],copy=False)
 rows=pd.Series(pd.Categorical(communities.probe_leiden.to_numpy()[rr],categories=c['row_levels'],ordered=True),index=frame.index)
 levels=sorted(p['dx_counts']);cols=pd.Series(pd.Categorical(samples.Dx.to_numpy()[cc],categories=levels,ordered=True),index=frame.columns)
 # 91 source categories: annotation key in an expandable HTML table, not a tiny legend.
 dxcolors={name:'#%02x%02x%02x'%tuple(round(v*255) for v in colorsys.hsv_to_rgb((i*.61803398875)%1,.52,.78)) for i,name in enumerate(levels)}
 rowcolors=dict(zip(c['row_levels'],ts.Legend(labels=c['row_levels'],discrete_palette='Set2').colors))
 top=ts.HeatmapAnnotation(df=pd.DataFrame({'Source Dx':cols}),col={'Source Dx':dxcolors},show_legend=False,show_annotation_name=False,simple_anno_size=4)
 left=ts.rowAnnotation(df=pd.DataFrame({'CpG Leiden':rows}),col={'CpG Leiden':rowcolors},show_legend=False,show_annotation_name=False,simple_anno_size=3,Labels=ts.anno_empty(which='row',width=14))
 mapping=ts.colorRamp2([0,.5,1],['#440154','#21918c','#fde725'])
 # Avoid 91 unreadably narrow slice titles; source Dx remains ordered/annotated.
 plot=ts.Heatmap(frame,render_backend='cpu_tiled',col=mapping,top_annotation=top,left_annotation=left,row_split=rows,column_split=cols,ordering=None,column_gap=.35,row_cluster=False,col_cluster=False,z_score=False,row_dendro=False,col_dendro=False,use_gpu=False,width_mm=290,height_mm=300,dpi=180,show_rownames=False,show_colnames=False,row_title='',row_title_rot=0,row_title_gp={'fontsize':7.5},row_gap=1,cluster_border_width=0,heatmap_element_border=False,border=False,vmin=0,vmax=1,symmetric=False,rasterized=True,name='Methylation beta',column_title=f'Capper | {len(rr):,} variable CpGs | {len(cc):,} samples | {len(levels)} source groups',column_title_gp={'fontsize':12,'fontface':'bold'},heatmap_legend_param={'title_gp':{'fontsize':10},'labels_gp':{'fontsize':9}})
 # A whole-band decoration keeps labels for tiny communities legible, with links
 # to their actual positions. It does not change the row sizes or ordering.
 label_layout=[]
 def community_labels(ctx):
  font=7.5*180/72;gap_pixels=180/25.4
  counts=np.array([c['community_counts'][name] for name in c['row_levels']])
  cell=(ctx.height-(len(counts)-1)*gap_pixels)/len(rr)
  anchors=(np.cumsum(counts)-counts/2)*cell+np.arange(len(counts))*gap_pixels
  spacing=font+3
  bounds=ts.smartAlign2(anchors-spacing/2,anchors+spacing/2,range=[0,ctx.height])
  aligned=bounds.mean(axis=1).to_numpy()
  label_layout.clear()
  for name,anchor,position in zip(c['row_levels'],anchors,aligned):
   ctx.line(.98,anchor/ctx.height,.76,anchor/ctx.height,color='#718096',width=.8)
   ctx.line(.76,anchor/ctx.height,.67,position/ctx.height,color='#718096',width=.8)
   ctx.text(name,x=.62,y=position/ctx.height,fontsize=font,anchor='end')
   label_layout.append(dict(label=name,anchor_y=float(ctx.y+anchor),label_y=float(ctx.y+position)))
 ts.decorate_annotation(plot,'Labels',community_labels)
 for fmt in ['png','svg','pdf']:plot.save(a.output/f'capper_heatmap.{fmt}')
 assert len(plot.row_breaks)==len(c['row_levels'])-1 and len(plot.col_breaks)==len(levels)-1
 assert np.array_equal(plot._row_order,np.arange(len(rr))) and np.array_equal(plot._col_order,np.arange(len(cc)))
 for start in range(0,len(rr),128):
  assert np.array_equal(plot._matrix_raw_sorted[start:start+128],matrix[start:start+128])
  assert np.array_equal(plot._matrix_sorted[start:start+128],matrix[start:start+128])
 p.update(clustering=c,numeric_export_check=True,saved_order_preserved=True,community_label_layout=label_layout,all_community_labels_complete=True,row_split_count=len(plot.row_breaks)+1,column_split_count=len(plot.col_breaks)+1,row_gap_mm=1,column_gap_mm=.35,displayed_shape=list(frame.shape),figure_sha256={fmt:digest(a.output/f'capper_heatmap.{fmt}') for fmt in ['png','svg','pdf']},dx_colors=dxcolors,community_colors=rowcolors,palette={'anchors':[0,.5,1],'colors':['#440154','#21918c','#fde725']},aggregation='No profile aggregation in the displayed input matrix; many probes share output pixels at overview resolution',source_labels_used_in_graph=True,render_report=plot.render_report,benchmark=False)
 write(a.output/'provenance.json',p)
 counts=pd.DataFrame({'Dx':levels,'samples':[p['dx_counts'][s] for s in levels],'color':[dxcolors[s] for s in levels]});counts.to_csv(a.output/'dx_counts.tsv',sep='\t',index=False)
 print('Three exports and exact numeric/order checks complete',flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('stage',choices=['prepare','cluster','render']);parser.add_argument('--input',type=Path,default=Path('Capper_et_al.h5'));parser.add_argument('--work',type=Path,default=Path('validation/capper_showcase_2026-11-16/prepared'));parser.add_argument('--output',type=Path,default=Path('docs/book_gallery_en/capper'));parser.add_argument('--top',type=int,default=100000);parser.add_argument('--optional-site',type=Path,default=None)
 a=parser.parse_args()
 if a.optional_site:sys.path.append(str(a.optional_site))
 globals()[a.stage](a)

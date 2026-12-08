"""Build a border-free native TCGA heatmap from user-supplied expression/clinical files.

Only the identifier and tumour-type columns are read from the clinical table.
No survival analysis, benchmark, new adapter or new package functionality.
Preparation is saved separately so visual changes can reuse the numeric result.

Prepare once:
  python render_tcga_heatmap.py --prepare --expression tcga.csv --clinical clinical.tsv --work tcga_work
Render saved preparation:
  python render_tcga_heatmap.py --work tcga_work --output tcga_output
The input data and prepared matrix are not included in the shareable gallery.
"""
from pathlib import Path
import argparse,hashlib,json,os,time
os.environ.update(OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',NUMEXPR_NUM_THREADS='2',MPLCONFIGDIR='/tmp/fast_heatmap_matplotlib')
import numpy as np
import pandas as pd
import tilesig as ts

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as stream:
  for chunk in iter(lambda:stream.read(1024**2),b''):h.update(chunk)
 return h.hexdigest()
def write_json(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2,default=str)+'\n')

def prepare(args):
 work=args.work;work.mkdir(parents=True,exist_ok=True)
 assert not (work/'prepared.json').exists(),'Preparation already exists; use render-only mode or a new work directory.'
 clinic=pd.read_csv(args.clinical,sep='\t',usecols=['bcr_patient_barcode','type'],dtype=str)
 assert clinic.bcr_patient_barcode.is_unique and not clinic.isna().any().any()
 chunks=[];names=[];columns=None;minimum=np.inf;maximum=-np.inf
 for i,chunk in enumerate(pd.read_csv(args.expression,index_col=0,chunksize=256)):
  if columns is None:
   columns=chunk.columns.astype(str)
   assert columns.is_unique and set(columns)==set(clinic.bcr_patient_barcode)
  assert chunk.columns.equals(columns)
  values=chunk.to_numpy(dtype=np.float64)
  assert np.isfinite(values).all(),'Nonfinite input values need an explicit data decision.'
  assert np.all(values>-1),'Values <= -1 need an explicit transformation decision.'
  minimum=min(minimum,float(values.min()));maximum=max(maximum,float(values.max()))
  logged=np.maximum(np.log2(values+1),0).astype(np.float32)
  chunks.append(logged);names.extend(chunk.index.astype(str))
  if i%20==0:print('Read gene rows:',len(names),flush=True)
 assert pd.Index(names).is_unique,'Duplicate gene IDs require an explicit aggregation decision.'
 logged=np.concatenate(chunks,axis=0);del chunks
 variance=logged.var(axis=1,dtype=np.float64,ddof=0)
 usable=np.flatnonzero(variance>0)
 assert len(usable)>=10000
 selected=usable[np.argsort(-variance[usable],kind='stable')[:10000]]
 genes=np.asarray(names)[selected];values=logged[selected].astype(np.float64);del logged
 means=values.mean(axis=1);scales=values.std(axis=1,ddof=0)
 z=((values-means[:,None])/scales[:,None]).astype(np.float32);del values
 groups=clinic.set_index('bcr_patient_barcode').loc[columns,'type']
 levels=sorted(groups.unique())
 profiles=pd.DataFrame(np.column_stack([z[:,groups.to_numpy()==kind].mean(axis=1,dtype=np.float64) for kind in levels]),index=genes,columns=levels)
 print('Leiden on gene profiles:',profiles.shape,flush=True)
 result=ts.cluster_cells(embedding=profiles,method='leiden',n_neighbors=15,
                         resolution=1.,random_state=17,max_bytes=512*1024**2)
 labels='L'+result.labels.astype(int).add(1).astype(str)
 # Order gene communities by size, then keep the selected variance rank within each group.
 counts=labels.value_counts();row_levels=sorted(counts.index,key=lambda x:(-counts[x],int(x[1:])))
 row_order=np.concatenate([np.flatnonzero(labels.to_numpy()==group) for group in row_levels])
 col_order=np.concatenate([np.flatnonzero(groups.to_numpy()==kind) for kind in levels])
 np.save(work/'zscore.npy',z)
 np.save(work/'row_order.npy',row_order);np.save(work/'column_order.npy',col_order)
 pd.DataFrame({'gene':genes,'gene_leiden':labels.to_numpy(),'log2_variance':variance[selected],
               'log2_mean':means,'log2_sd':scales}).to_csv(work/'genes.tsv',sep='\t',index=False)
 pd.DataFrame({'sample_id':columns,'tumour_type':groups.to_numpy()}).to_csv(work/'samples.tsv',sep='\t',index=False)
 profiles.to_csv(work/'gene_profiles.tsv',sep='\t')
 report=dict(dataset='TCGA supplied mapped expression matrix',input_shape=[len(names),len(columns)],
      selected_genes=10000,samples=len(columns),tumour_types=len(levels),
      clinical_key='bcr_patient_barcode',clinical_group='type',exact_identifier_match=True,
      duplicate_genes=0,duplicate_samples=0,unmatched_samples=0,missing_values=0,
      upstream_fillna='Input filename indicates upstream filling; original missingness is not recoverable from this matrix.',
      transformation='max(log2(x+1),0), exactly following the existing SurvSig loader; input units not independently verified',
      negative_input_handling='All negative input values are > -1; their finite negative log2(x+1) values are clipped to zero, matching SurvSig',
      input_audit=json.loads((work.parent/'input_audit.json').read_text()) if (work.parent/'input_audit.json').exists() else None,
      source_value_range=[minimum,maximum],gene_selection='Top 10000 nonconstant genes by max(log2(x+1),0) population variance; stable input-order ties',
      scaling='Per-gene population z-score across all 10205 samples, ddof=0',color_limits=[-2.5,2.5],
      row_profile='Mean gene z-score within each of 33 supplied tumour types; each type is one profile dimension',
      leiden=result.report,leiden_axis='genes, not samples',row_levels=row_levels,
      group_sizes={key:int(counts[key]) for key in row_levels},
      tumour_type_counts={key:int((groups==key).sum()) for key in levels},
      column_order='Alphabetical tumour type; original patient order within each type',
      row_order='Descending community size; original selected-variance rank within community',
      individual_sample_columns=True,sample_aggregation=False,
      input_sha256={'expression':sha(args.expression),'clinical':sha(args.clinical)},
      prepared_matrix_sha256=sha(work/'zscore.npy'))
 write_json(work/'prepared.json',report)
 print('Preparation saved:',len(row_levels),'gene communities',flush=True)

def render(args):
 import cv2
 cv2.setNumThreads(2)
 work=args.work;out=args.output;out.mkdir(parents=True,exist_ok=True)
 report=json.loads((work/'prepared.json').read_text())
 values=np.load(work/'zscore.npy',mmap_mode='r');rows=np.load(work/'row_order.npy');cols=np.load(work/'column_order.npy')
 gene_info=pd.read_csv(work/'genes.tsv',sep='\t');sample_info=pd.read_csv(work/'samples.tsv',sep='\t')
 genes=gene_info.gene.astype(str).to_numpy()[rows];samples=sample_info.sample_id.astype(str).to_numpy()[cols]
 matrix=values[np.ix_(rows,cols)]
 frame=pd.DataFrame(matrix,index=genes,columns=samples,copy=False)
 row_groups=pd.Series(pd.Categorical(gene_info.gene_leiden.to_numpy()[rows],categories=report['row_levels'],ordered=True),index=frame.index)
 types=sorted(report['tumour_type_counts'])
 column_groups=pd.Series(pd.Categorical(sample_info.tumour_type.to_numpy()[cols],categories=types,ordered=True),index=frame.columns)
 type_colors=dict(zip(types,ts.Legend(labels=types,discrete_palette='tab20').colors))
 group_colors=dict(zip(report['row_levels'],ts.Legend(labels=report['row_levels'],discrete_palette='Set2').colors))
 ann_style={'labels_gp':{'fontsize':8},'title_gp':{'fontsize':10,'fontface':'bold'},'grid_width':3,'grid_height':3}
 top=ts.HeatmapAnnotation(df=pd.DataFrame({'Tumour type':column_groups}),col={'Tumour type':type_colors},
       simple_anno_size=4,border=False,annotation_legend_param={'Tumour type':dict(ann_style,ncol=2)})
 left=ts.rowAnnotation(df=pd.DataFrame({'Gene Leiden':row_groups}),col={'Gene Leiden':group_colors},
       simple_anno_size=3,border=False,annotation_legend_param={'Gene Leiden':ann_style})
 mapping=ts.colorRamp2([-2.5,0,2.5],['#5e3c99','#f7f7f7','#e66101'],space='LAB')
 plot=ts.Heatmap(frame,render_backend='cpu_tiled',col=mapping,top_annotation=top,left_annotation=left,
       row_split=row_groups,column_split=column_groups,ordering=None,row_cluster=False,col_cluster=False,z_score=False,
       row_dendro=False,col_dendro=False,use_gpu=False,width_mm=290,height_mm=240,dpi=180,
       show_rownames=False,show_colnames=False,row_title_rot=0,row_title_gp={'fontsize':7.5},
       row_gap=1,column_gap=1,cluster_border_width=0,heatmap_element_border=False,border=False,
       vmin=-2.5,vmax=2.5,symmetric=True,rasterized=True,
       name='Gene z-score',column_title='TCGA | 10,000 variable genes | 10,205 samples | 33 tumour types',
       column_title_gp={'fontsize':13,'fontface':'bold'},
       heatmap_legend_param={'title_gp':{'fontsize':10,'fontface':'bold'},'labels_gp':{'fontsize':9}})
 for fmt in ['png','svg','pdf']:plot.save(out/f'tcga_heatmap.{fmt}')
 rr=np.asarray(plot._row_order);cc=np.asarray(plot._col_order)
 assert np.array_equal(rr,np.arange(len(rows))) and np.array_equal(cc,np.arange(len(cols)))
 for lo in range(0,len(rows),64):
  expected=matrix[lo:lo+64]
  assert np.array_equal(plot._matrix_raw_sorted[lo:lo+64,:],expected)
  assert np.array_equal(plot._matrix_sorted[lo:lo+64,:],np.clip(expected,-2.5,2.5))
 assert not plot.heatmap_element_border and plot.cluster_border_width==0
 assert all(not track.border and not track.element_border for track in plot.all_annotations)
 from tilesig.name_layout import envelope
 nodes=[n for n in plot._last_layout['title_nodes'] if n['component']=='row_title']
 assert [n['text'] for n in nodes]==report['row_levels']
 label_checks=[]
 for node,(begin,end) in zip(nodes,plot._get_bounds(len(rows),plot.row_breaks)):
  box=envelope(node,plot._appearance.font_family)
  start=plot._last_layout['heatmap_y']+begin*plot._last_layout['cell_h']+np.searchsorted(plot.row_breaks,begin,side='right')*plot.row_gap_pixels
  assert node['text']==node['full_text'] and box[1]>=start and box[3]<=start+(end-begin)*plot._last_layout['cell_h']
  label_checks.append(node['text'])
 report.update(numeric_export_check=True,saved_order_preserved=True,gene_labels_complete=label_checks,
       split_borders=False,cell_borders=False,annotation_block_borders=False,
       palette={'anchors':[-2.5,0,2.5],'colors':['#5e3c99','#f7f7f7','#e66101'],'space':'LAB'},
       categorical_palettes={'Tumour type':type_colors,'Gene Leiden':group_colors},
       render_report=plot.render_report,benchmark=False,
       figure_sha256={fmt:sha(out/f'tcga_heatmap.{fmt}') for fmt in ['png','svg','pdf']})
 write_json(out/'provenance.json',report)
 gene_info[['gene','gene_leiden']].to_csv(out/'gene_communities.tsv',sep='\t',index=False)
 print('TCGA native exports and numeric checks complete.',flush=True)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--prepare',action='store_true');p.add_argument('--expression',type=Path);p.add_argument('--clinical',type=Path)
 p.add_argument('--work',type=Path,required=True);p.add_argument('--output',type=Path,default=Path('tcga_output'))
 args=p.parse_args()
 if args.prepare:
  assert args.expression and args.clinical
  prepare(args)
 else:render(args)
if __name__=='__main__':main()

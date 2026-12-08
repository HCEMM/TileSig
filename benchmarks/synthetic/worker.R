# Isolated ComplexHeatmap worker, using the exact shared column-major binary.
start=proc.time()[['elapsed']]
.libPaths(c('.r-library',.libPaths()))
args=commandArgs(TRUE)
suppressPackageStartupMessages(library(jsonlite))
cfg=fromJSON(args[1]);out=cfg$run_dir
execute=function(){
 t=proc.time()[['elapsed']]
 suppressPackageStartupMessages(library(ComplexHeatmap))
 suppressPackageStartupMessages(library(circlize))
 result=list(import_s=proc.time()[['elapsed']]-t,library_version=as.character(packageVersion('ComplexHeatmap')))
 write_json(list(phase='read',time=as.numeric(Sys.time())),file.path(out,'phase.json'),auto_unbox=TRUE)
 read_start=proc.time()[['elapsed']]
 con=file(cfg$input_path,'rb')
 x=matrix(readBin(con,'numeric',as.double(cfg$shape[1])*cfg$shape[2],size=if(cfg$requested_dtype=='float32')4 else 8,endian='little'),nrow=cfg$shape[1]);close(con)
 result$read_s=proc.time()[['elapsed']]-read_start
 clustering_only=cfg$mode=='clustering_only'
 output_format=if(is.null(cfg$output_format))'png' else cfg$output_format
 if(!clustering_only)write_json(list(phase='render',time=as.numeric(Sys.time())),file.path(out,'phase.json'),auto_unbox=TRUE)
 loaded=proc.time()[['elapsed']]
 matrix_options=identical(cfg$profile,'matrix_options')
 ordered=matrix_options && cfg$task %in% c('common_ordered','common_ordered_mean_overview')
 mean_overview=cfg$task=='common_mean_overview' || (matrix_options && cfg$task=='common_ordered_mean_overview')
 if(matrix_options){
   result$ordering_s=0
   result$block_mean_s=0
 }
 if(ordered){
   phase_start=proc.time()[['elapsed']]
   source_rows=order(-rowMeans(x),seq_len(nrow(x)),method='radix')
   source_columns=order(-colMeans(x),seq_len(ncol(x)),method='radix')
   x=x[source_rows,source_columns,drop=FALSE]
   result$ordering_s=proc.time()[['elapsed']]-phase_start
 }
 if(mean_overview){
   phase_start=proc.time()[['elapsed']]
   nr=nrow(x);nc=ncol(x);tr=min(nr,cfg$body_px[2]);tc=min(nc,cfg$body_px[1])
   re=floor(seq(0,tr)*as.double(nr)/tr);ce=floor(seq(0,tc)*as.double(nc)/tc)
   if(matrix_options){
     # Every source cell belongs to one bin. Sum each axis separately before dividing.
     row_counts=diff(re);column_counts=diff(ce)
     x=rowsum(x,rep(seq_len(tr),row_counts),reorder=FALSE)
     x=t(rowsum(t(x),rep(seq_len(tc),column_counts),reorder=FALSE))
     x=x/outer(row_counts,column_counts)
   } else {
     z=matrix(0,tr,tc)
     for(i in seq_len(tr))for(j in seq_len(tc))z[i,j]=mean(x[seq.int(re[i]+1,re[i+1]),seq.int(ce[j]+1,ce[j+1]),drop=FALSE])
     x=z
   }
   # Shared overview boundary is explicitly float32, as in the existing protocol.
   con=rawConnection(raw(),'wb');writeBin(as.vector(x),con,size=4,endian='little');buf=rawConnectionValue(con);close(con)
   con=rawConnection(buf,'rb');x=matrix(readBin(con,'numeric',length(x),size=4,endian='little'),nrow=tr);close(con)
   if(matrix_options)result$block_mean_s=proc.time()[['elapsed']]-phase_start
 }
 draw_start=proc.time()[['elapsed']]
 result$transform_s=draw_start-loaded
 if(clustering_only){
   write_json(list(phase='clustering',time=as.numeric(Sys.time())),file.path(out,'phase.json'),auto_unbox=TRUE)
   t=proc.time()[['elapsed']];hc=hclust(dist(if(cfg$cluster_axis=='rows')x else t(x)),method='complete')
   result$clustering_s=proc.time()[['elapsed']]-t
   write_json(list(phase='validation',time=as.numeric(Sys.time())),file.path(out,'phase.json'),auto_unbox=TRUE)
   write_json(list(merge=hc$merge,height=hc$height),file.path(out,'linkage.json'))
   result$effective_shape=dim(x);result$effective_dtype='float64';result$zero_fraction=mean(x==0,na.rm=TRUE)
   result$numeric_pass=TRUE;result$order_pass=TRUE
   return(result)
 }
 level=cfg$feature_level;dpi=cfg$dpi
 top=NULL
 if(level=='L3'){
   d=as.data.frame(setNames(lapply(seq_len(cfg$annotation_count),function(i)c('A','B','C','D')[(seq_len(ncol(x))-1+i-1)%%4+1]),paste('Track',seq_len(cfg$annotation_count))))
   colors=setNames(rep(list(setNames(c('#e41a1c','#377eb8','#4daf4a','#984ea3'),c('A','B','C','D'))),cfg$annotation_count),names(d))
   top=HeatmapAnnotation(df=d,col=colors,simple_anno_size=unit(3,'mm'),show_annotation_name=FALSE,show_legend=FALSE,gap=unit(0,'mm'))
 }
 h=Heatmap(x,name='Value',col=colorRamp2(c(cfg$limits[1],mean(cfg$limits),cfg$limits[2]),c('#2166ac','#ffffff','#b2182b'),space='sRGB'),
   cluster_rows=FALSE,cluster_columns=FALSE,show_row_dend=FALSE,show_column_dend=FALSE,
   show_row_names=level=='L2',show_column_names=level=='L2',row_labels=as.character(seq_len(nrow(x))-1),column_labels=as.character(seq_len(ncol(x))-1),
   show_heatmap_legend=level!='L0',top_annotation=top,na_col='#cccccc',
   width=unit(cfg$body_px[1]/dpi,'inches'),height=unit(cfg$body_px[2]/dpi,'inches'),
   use_raster=TRUE,raster_device='png',raster_quality=dpi/72,raster_resize_mat=FALSE,raster_by_magick=FALSE,
   heatmap_legend_param=list(at=c(cfg$limits[1],mean(cfg$limits),cfg$limits[2]),labels=formatC(c(cfg$limits[1],mean(cfg$limits),cfg$limits[2]),format='g',digits=3),labels_gp=gpar(fontsize=8),legend_height=unit(20,'mm')))
 target=file.path(out,paste0('output.',output_format))
 if(output_format=='png'){
   png(target,width=cfg$canvas_px[1],height=cfg$canvas_px[2],res=dpi,type='cairo',family='DejaVu Sans')
 } else if(output_format=='pdf'){
   pdf(target,width=cfg$canvas_px[1]/dpi,height=cfg$canvas_px[2]/dpi,paper='special',bg='white')
 } else if(output_format=='svg'){
   svg(target,width=cfg$canvas_px[1]/dpi,height=cfg$canvas_px[2]/dpi,bg='white')
 } else stop('unsupported output format')
 drawn=draw(h,padding=unit(c(1,1,1,1),'mm'))
 body=NULL
 decorate_heatmap_body('Value',{
   loc=deviceLoc(unit(0,'npc'),unit(1,'npc'),valueOnly=TRUE)
   body<<-c(loc$x*dpi,cfg$canvas_px[2]-loc$y*dpi,convertWidth(unit(1,'npc'),'inches',valueOnly=TRUE)*dpi,convertHeight(unit(1,'npc'),'inches',valueOnly=TRUE)*dpi)
 })
 dev.off()
 closed=proc.time()[['elapsed']]
 result[[paste0('render_',output_format,'_s')]]=closed-draw_start
 result[[paste0('loaded_to_',output_format,'_s')]]=closed-loaded
 result[[paste0('read_to_',output_format,'_s')]]=result$read_s+(closed-loaded)
 result[[paste0('script_start_to_',output_format,'_s')]]=closed-start
 write_json(list(phase='validation',time=as.numeric(Sys.time())),file.path(out,'phase.json'),auto_unbox=TRUE)
 rr=unlist(row_order(drawn));cc=unlist(column_order(drawn))
 if(!identical(as.integer(rr),seq_len(nrow(x)))||!identical(as.integer(cc),seq_len(ncol(x))))stop('row/column order changed')
 if(!isTRUE(all.equal(drawn@ht_list[[1]]@matrix,x,check.attributes=FALSE,tolerance=0)))stop('ComplexHeatmap matrix mismatch')
 if(ordered){
   con=file(file.path(out,'source_order.i32'),'wb')
   writeBin(as.integer(c(source_rows,source_columns)-1L),con,size=4,endian='little');close(con)
 }
 con=file(file.path(out,'actual.f64'),'wb');writeBin(as.vector(x),con,size=8,endian='little');close(con)
 result$effective_shape=dim(x);result$effective_dtype='float64';result$zero_fraction=mean(x==0,na.rm=TRUE)
 result$canvas_px=cfg$canvas_px;result$body_bbox_px=body;result$numeric_pass=TRUE;result$order_pass=TRUE
 result$r_threads_note='BLAS/OpenMP environment limited; observed process-tree threads sampled separately'
 result
}
result=tryCatch({r=execute();r$status='success';r},error=function(e)list(status=if(grepl('there is no package',conditionMessage(e)))'missing_dependency' else 'error',error=conditionMessage(e)))
write_json(result,file.path(out,'worker.json'),auto_unbox=TRUE,pretty=TRUE,digits=16,null='null',na='null')

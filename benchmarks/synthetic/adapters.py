"""Declared drawing tasks; public APIs, with read-only numerical audit hooks."""
import numpy as np
from benchmarks.synthetic.data import NATIVE_MEAN_TASKS, NATIVE_ORDER_TASKS, NATIVE_TASKS

COLORS=['#2166ac','#ffffff','#b2182b']
SET1=['#e41a1c','#377eb8','#4daf4a','#984ea3','#ff7f00','#ffff33','#a65628','#f781bf','#999999']


def tracks(shape, count):
    import pandas as pd
    return pd.DataFrame({f'Track {i+1}':np.asarray(['A','B','C','D'])[(np.arange(shape[1])+i)%4] for i in range(count)})


def native(data,cfg):
    import tilesig as ts
    import pandas as pd
    import cv2
    cv2.setNumThreads(cfg['threads'])
    level=cfg['feature_level'];w,h=cfg['body_px'];dpi=cfg['dpi']
    options=dict(row_cluster=False,col_cluster=False,z_score=False,use_gpu=False,use_sparse=False,
                 row_dendro=False,col_dendro=False,render_backend='cpu_tiled',rasterized=True,raster_resize_mat=False,
                 show_rownames=level=='L2',show_colnames=level=='L2',show_heatmap_legend=level!='L0',
                 width_mm=w*25.4/dpi,dpi=dpi,vmin=cfg['limits'][0],vmax=cfg['limits'][1],symmetric=False,
                 cmap=ts.colorRamp2([cfg['limits'][0],sum(cfg['limits'])/2,cfg['limits'][1]],COLORS,space='sRGB'),
                 heatmap_name='Value')
    if level=='L2':options['label_policy']='all'
    if level=='L3':
        df=tracks(data.shape,cfg['annotation_count'])
        options['annotations']=list(ts.HeatmapAnnotation(df=df,col={k:dict(zip('ABCD',SET1[:4])) for k in df},simple_anno_size=3,show_annotation_name=False,show_legend=False,gap=0))
    if cfg.get('task') in NATIVE_TASKS:
        ordered = cfg['task'] in NATIVE_ORDER_TASKS
        options.update(row_cluster=ordered, col_cluster=ordered,
                       raster_resize_mat=cfg['task'] in NATIVE_MEAN_TASKS)
        return ts.Heatmap(pd.DataFrame(data, copy=False), height=h*25.4/dpi,
                          ordering='auto' if ordered else None, **options)
    if data.dtype==np.float32:
        return ts.SourceHeatmap(ts.as_matrix_source(data,block_bytes=64*1024**2),height_mm=h*25.4/dpi,
                                workspace_bytes=256*1024**2,**options)
    return ts.re_size(ts.Heatmap(pd.DataFrame(data),**options),width=w*25.4/dpi,height=h*25.4/dpi)


def pycomplex(data,cfg):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    import PyComplexHeatmap as pch
    import pandas as pd
    w,h=cfg['canvas_px'];x,y,bw,bh=cfg['body_bbox_px'];dpi=cfg['dpi'];level=cfg['feature_level']
    fig=plt.figure(figsize=(np.nextafter(w/dpi,np.inf),np.nextafter(h/dpi,np.inf)),dpi=dpi)
    annotation_px=3*cfg['annotation_count']*dpi/25.4 if level=='L3' else 0
    fig.subplots_adjust(left=x/w,right=(x+bw)/w,bottom=(h-y-bh)/h,top=(h-y+annotation_px)/h,wspace=0,hspace=0)
    ax=fig.add_subplot(111)
    kwargs={}
    if level=='L3':
        df=tracks(data.shape,cfg['annotation_count'])
        kwargs['top_annotation']=pch.HeatmapAnnotation(df=df,colors={k:dict(zip('ABCD',SET1[:4])) for k in df},axis=1,plot_kws={'height':3},legend=False,plot_legend=False,wgap=0,hgap=0,verbose=0)
    plot=pch.ClusterMapPlotter(pd.DataFrame(data),plot=False,row_cluster=False,col_cluster=False,
        row_dendrogram=False,col_dendrogram=False,show_rownames=level=='L2',show_colnames=level=='L2',
        z_score=None,standard_scale=None,cmap=LinearSegmentedColormap.from_list('shared',COLORS,N=256),
        vmin=cfg['limits'][0],vmax=cfg['limits'][1],rasterized=True,subplot_gap=0,
        legend=level!='L0',legend_anchor='ax_heatmap',legend_width=4,legend_vpad=0,legend_hpad=1,
        legend_kws={'extend':'neither','cbar_height':20},label='Value',verbose=0,**kwargs)
    plot.plot(ax=ax)
    if level!='L0':plot.plot_legends(ax=plot.ax_heatmap)
    plot.post_processing()
    fig.subplots_adjust(bottom=(h-y-bh)/h)
    return fig,plot

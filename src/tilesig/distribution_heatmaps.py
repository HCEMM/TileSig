"""Native distribution scenes retaining NumPy/SciPy numerical defaults."""
import numpy as np
from .slice_geometry import slice_gaps
import pandas as pd
from scipy.stats import gaussian_kde
from .api import Heatmap


def _bins(value):
    if isinstance(value,(bool,np.bool_)) or not isinstance(value,(int,np.integer)) or value<1:raise ValueError('bins must be a positive integer')
    return int(value)


def _range(data,requested,density=False):
    if requested is None:lo=min(v.min() for v in data.values());hi=max(v.max() for v in data.values())
    else:
        if len(requested)!=2 or not np.isfinite(requested).all() or requested[1]<=requested[0]:raise ValueError('range must be an increasing finite pair')
        return tuple(map(float,requested))
    if hi<=lo:
        if density:lo-=.5;hi+=.5
        else:hi=lo+1
    return lo,hi


def _index(values):
    short=[f'{v:.4g}' for v in values]
    ids=short if len(set(short))==len(short) else [f'{v:.17g}' for v in values]
    if len(set(ids))!=len(ids):raise ValueError('support precision cannot distinguish requested bins')
    return ids


def _style(kwargs,title,ylab,col,color_space,maximum):
    from .style import ColorMapping
    for value,key in [(title,'column_title'),(ylab,'row_title')]:
        if value is not None:
            if key in kwargs:raise TypeError('supply either title/ylab or native title option')
            kwargs[key]=value
    if col is not None:
        if 'cmap' in kwargs:raise TypeError('supply either col or cmap')
        kwargs['cmap']=col if isinstance(col,(str,ColorMapping)) else ColorMapping(np.linspace(0,max(float(maximum),1e-12),len(col)),col,space=color_space)
    kwargs.setdefault('z_score',False)
    # Distribution rows represent ordered measurement coordinates.
    kwargs.setdefault('ordering', None)
    if 'cluster_rows' not in kwargs:kwargs.setdefault('row_cluster',False)
    if 'cluster_columns' not in kwargs:kwargs.setdefault('col_cluster',False)


def frequencyHeatmap(data,bins=100,range=None,name='Frequency',*,breaks=None,stat='count',right=None,use_3d=False,col=None,color_space='LAB',title=None,ylab=None,max_distribution_cells=2_000_000,**kwargs):
    from .specialized import _distributions,Heatmap3D
    d=_distributions(data);n=_bins(bins)
    if stat not in ('count','proportion','density'):raise ValueError('stat must be count, proportion or density')
    lo,hi=_range(d,range)
    if breaks is None:
        if n*len(d)>max_distribution_cells:raise ValueError('distribution matrix exceeds cell budget')
        edges=np.linspace(lo,hi,n+1)
    elif isinstance(breaks,str):edges=np.histogram_bin_edges(np.concatenate(list(d.values())),bins=breaks,range=(lo,hi))
    elif np.isscalar(breaks):
        count=_bins(breaks)
        if count*len(d)>max_distribution_cells:raise ValueError('distribution matrix exceeds cell budget')
        edges=np.linspace(lo,hi,count+1)
    else:edges=np.asarray(breaks,dtype=float)
    if edges.ndim!=1 or len(edges)<2 or not np.isfinite(edges).all() or np.any(np.diff(edges)<=0):raise ValueError('breaks must be finite strictly increasing edges')
    if (len(edges)-1)*len(d)>max_distribution_cells:raise ValueError('distribution matrix exceeds cell budget')
    right=breaks is not None if right is None else bool(right);values={}
    for key,v in d.items():
        ids=np.searchsorted(edges,v,side='left' if right else 'right')-1
        ids[v==edges[0]]=0;ids[v==edges[-1]]=len(edges)-2
        counts=np.bincount(ids[(v>=edges[0])&(v<=edges[-1])],minlength=len(edges)-1).astype(float)
        if stat!='count':counts=counts/max(float(counts.sum()),1)
        if stat=='density':counts=counts/np.diff(edges)
        values[key]=counts[::-1]
    support=((edges[:-1]+edges[1:])/2)[::-1];frame=pd.DataFrame(values,index=_index(support))
    _style(kwargs,title,ylab,col,color_space,np.max(frame.to_numpy()))
    ht=Heatmap3D(frame,name=name,**kwargs) if use_3d else Heatmap(frame,name=name,**kwargs)
    ht._specialized_kind='distribution';ht.distribution_edges=edges.copy();ht.distribution_support=support.copy()
    ht.distribution_stat=stat;ht.distribution_value_by_id=dict(zip(frame.index,support))
    return ht


def _ks_columns(data,kwargs):
    metric=kwargs.get('clustering_distance_columns',kwargs.get('col_distance'))
    enabled=kwargs.get('cluster_columns',kwargs.get('col_cluster',False))
    if not isinstance(metric,str) or metric!='ks' or not isinstance(enabled,(bool,np.bool_)) or not enabled or kwargs.get('column_order') is not None:return
    n=len(data);budget=kwargs.get('max_clustering_bytes',1_073_741_824);required=3*8*n*(n-1)//2
    if budget is not None and (not np.isfinite(budget) or budget<=0 or required>budget):raise ValueError('KS pairwise distance workspace exceeds clustering budget')
    if n<2:return
    from scipy.stats import ks_2samp
    from .clustering import explicit_linkage
    distance=np.empty(n*(n-1)//2);samples=list(data.values());k=0
    for i in builtins.range(n):
        for j in builtins.range(i+1,n):distance[k]=ks_2samp(samples[i],samples[j]).statistic;k+=1
    method=kwargs.get('clustering_method_columns',kwargs.get('col_cluster_method','complete'))
    tree=explicit_linkage(np.zeros((n,1)),metric=lambda data:distance,method=method,max_bytes=budget)
    kwargs.pop('col_cluster',None);kwargs['cluster_columns']=tree


def densityHeatmap(data,bins=100,range=None,name='Density',*,density_param=None,show_quantiles=False,quantile_gp=None,show_mean=False,mean_gp=None,col=None,color_space='LAB',title=None,ylab=None,max_distribution_cells=2_000_000,**kwargs):
    """Estimate Gaussian densities on shared support and optionally mark sample summaries.

    Quantile marks span a column; the mean mark spans its central 60 percent.
    Both use the finite input observations, including values outside the displayed
    range. Values beyond the displayed support do not produce a mark.
    """
    from .specialized import _distributions
    from .graphics import validate_gp,gp_value
    from .appearance import _coord
    if not isinstance(show_mean,(bool,np.bool_)):raise TypeError('show_mean must be boolean')
    mean_style=validate_gp(mean_gp,{'col','lwd'})
    d=_distributions(data);param=dict(density_param or {})
    if set(param)-{'n','bw','bw_method','adjust','kernel'}:raise TypeError('unsupported density_param keys')
    if param.get('kernel','gaussian')!='gaussian':raise ValueError('only gaussian KDE is supported')
    if 'bw' in param and 'bw_method' in param:raise ValueError('provide bw or bw_method')
    n=_bins(param.get('n',bins));_bins(bins)
    if n*len(d)>max_distribution_cells:raise ValueError('distribution matrix exceeds cell budget')
    adjust=float(param.get('adjust',1))
    if not np.isfinite(adjust) or adjust<=0:raise ValueError('adjust must be positive finite')
    bw=param.get('bw')
    if bw is not None and (not np.isscalar(bw) or not np.isfinite(bw) or bw<=0):raise ValueError('bw must be positive finite')
    lo,hi=_range(d,range,True);support=np.linspace(lo,hi,n)[::-1];values={};quantiles={}
    for key,v in d.items():
        quantiles[str(key)]=np.quantile(v,[0,.25,.5,.75,1])
        if len(v)>1 and np.ptp(v)>1e-12:
            kde=gaussian_kde(v,bw_method=(bw/np.std(v,ddof=1) if bw is not None else param.get('bw_method')))
            if adjust!=1:kde.set_bandwidth(kde.factor*adjust)
            values[key]=kde(support)
        else:
            sigma=(bw if bw is not None else max((hi-lo)/max(n,2),1e-6))*adjust
            values[key]=np.exp(-.5*((support-v[0])/sigma)**2)/(sigma*np.sqrt(2*np.pi))
    frame=pd.DataFrame(values,index=_index(support));gp=validate_gp(quantile_gp,{'col','lwd'})
    _style(kwargs,title,ylab,col,color_space,np.max(frame.to_numpy()))
    _ks_columns(d,kwargs)
    if show_quantiles or show_mean:
        previous=kwargs.pop('layer_fun',None)
        def layer(jj,ii,f,l):
            p=f.plotter;grid=np.asarray([p.distribution_value_by_id[str(v)] for v in p.row_names])
            yy=np.asarray([l['heatmap_y']+_coord(i,l['cell_h'],p.row_breaks,slice_gaps(p,'row'))+l['cell_h']/2 for i in builtins.range(len(grid))])
            order=np.argsort(grid)
            lo,hi=grid[order[0]],grid[order[-1]]
            cell_width=l['cell_w']
            for j,label in enumerate(p.col_names):
                x=l['heatmap_x']+_coord(j,cell_width,p.col_breaks,slice_gaps(p,'column'))
                key=str(label)
                markers=[]
                if show_quantiles:
                    markers.extend((q,0,gp_value(gp,'col',k,'black'),gp_value(gp,'lwd',k,.75))
                                   for k,q in enumerate(p.distribution_quantiles[key]))
                if show_mean:
                    markers.append((p.distribution_means[key],.2*cell_width,
                                    gp_value(mean_style,'col',0,'#17354f'),
                                    gp_value(mean_style,'lwd',0,1.5)))
                for value,inset,stroke,line_width in markers:
                    if lo<=value<=hi:
                        y=np.interp(value,grid[order],yy[order])
                        width=p._appearance.pt(line_width)
                        f.write(f'<line x1="{x+inset}" x2="{x+cell_width-inset}" y1="{y}" y2="{y}" stroke="{stroke or "none"}" stroke-width="{width}"/>')
            if previous is not None:previous(jj,ii,f,l)
        kwargs['layer_fun']=layer
    ht=Heatmap(frame,name=name,**kwargs);ht._specialized_kind='distribution'
    ht.distribution_support=support.copy();ht.distribution_quantiles=quantiles;ht.distribution_value_by_id=dict(zip(frame.index,support))
    ht.distribution_means={str(key):float(np.mean(v)) for key,v in d.items()}
    return ht


import builtins

"""Physical text styling bound to original IDs, without a plotting backend."""
import numpy as np
from .graphics import validate_gp,gp_value,font_face,color,_vector


def initialize(p):
    p._name_gp={};p._title_gp={}
    for axis in ('row','column'):
        p._name_gp[axis]=validate_gp(p._visual_options.get(axis+'_names_gp'),{'col','fontsize','fontface','fontfamily'})
        gp=p._name_gp[axis]
        if 'fontfamily' in gp:
            from .style import resolved_font_family
            import warnings
            value=gp['fontfamily'];values=list(value) if _vector(value,'fontfamily') else [value]
            if not values or any(not isinstance(v,str) or not v.strip() for v in values):
                raise ValueError('gp fontfamily must contain nonempty family names')
            resolved=[]
            for family in values:
                actual=resolved_font_family(family)
                if actual.casefold()!=family.casefold():
                    warnings.warn(f'font family {family!r} resolves to {actual!r}; using the resolved family for measurements and all exports',UserWarning,stacklevel=2)
                resolved.append(actual)
            gp['fontfamily']=resolved if _vector(value,'fontfamily') else resolved[0]
        raw=dict(p._visual_options.get(axis+'_title_gp') or {})
        border=raw.pop('border',None)
        gp=validate_gp(raw,{'col','fontsize','fontface','fontfamily','fill','lwd'})
        if border is not None:gp['border']=validate_gp({'col':border},{'col'})['col']
        p._title_gp[axis]=gp
        side=p._visual_options.get(axis+'_title_side','left' if axis=='row' else 'top')
        if side not in (('left','right') if axis=='row' else ('top','bottom')):raise ValueError('invalid title side')
        rot=p._visual_options.get(axis+'_title_rot')
        if rot is not None and not np.isfinite(float(rot)):raise ValueError('title rotation must be finite')
        limit=p._visual_options.get('row_names_max_width_mm' if axis=='row' else 'column_names_max_height_mm',60)
        if not np.isscalar(limit) or not np.isfinite(limit) or limit<=0:raise ValueError('name maximum must be positive finite mm')


def bind_name_ids(p):
    positions=dict(getattr(p,'_name_gp_positions',{}))
    for axis,gp in p._name_gp.items():
        if axis in positions or not any(_vector(v,k) and len(v)>1 for k,v in gp.items()):continue
        names=getattr(p,'_name_gp_input_ids',{}).get(axis)
        if names is None:
            # Source metadata precedes explicit permutations; no matrix read.
            source=getattr(p,'_input_source',p.df)
            if axis=='row' and source is p.df and p.df_filter is not None and p.label in p.df.columns:
                # The native filter promotes the label column to the row axis.
                names=p.df[p.label]
            else:names=source.index if axis=='row' else source.columns
        positions[axis]={str(name):i for i,name in enumerate(names)}
    p._name_gp_positions=positions


def transform_name_ids(p,row_map=None,column_map=None,subset=False):
    positions={}
    for axis,by_id in getattr(p,'_name_gp_positions',{}).items():
        if subset:
            names=p.df.index if axis=='row' else p.df.columns
            by_id={str(n):by_id[str(n)] for n in names if str(n) in by_id}
        else:
            mapping=(row_map if axis=='row' else column_map) or {}
            by_id={mapping.get(n,n):i for n,i in by_id.items()}
        positions[axis]=by_id
    p._name_gp_positions=positions


def name_style(p,axis,name):
    row=axis=='row';gp=p._name_gp[axis]
    i=getattr(p,'_name_gp_positions',{}).get(axis,{}).get(str(name),0)
    size=p.row_fontsize if row else p.col_fontsize
    if p._visual_options.get('row_fontsize' if row else 'col_fontsize') is None and 'fontsize' in gp:
        size=p._appearance.pt(float(gp_value(gp,'fontsize',i)))
    bold,italic=font_face(gp_value(gp,'fontface',i,'plain'))
    style=dict(size=size,color=color(gp_value(gp,'col',i,'black')),bold=bold,italic=italic)
    if 'fontfamily' in gp:style['family']=gp_value(gp,'fontfamily',i)
    return style


def maximum_fontsize(p,axis):
    row=axis=='row';size=p.row_fontsize if row else p.col_fontsize
    gp=p._name_gp[axis]
    if p._visual_options.get('row_fontsize' if row else 'col_fontsize') is None and 'fontsize' in gp:
        value=gp['fontsize'];size=p._appearance.pt(float(max(value) if _vector(value) else value))
    return size

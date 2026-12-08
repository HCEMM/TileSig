"""Physical appearance and vectorized color mapping; no plotting backend."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import ImageFont
from matplotlib.colors import to_rgb


@dataclass(frozen=True)
class Appearance:
    dpi: float = 300
    body_width_mm: float = 180
    font_family: str = 'DejaVu Sans'

    def mm(self, value):
        return float(value) * self.dpi / 25.4

    def pt(self, value):
        return float(value) * self.dpi / 72


@lru_cache(maxsize=32)
def font_path(bold=False,family='DejaVu Sans',italic=False):
    """Resolve installed TTF files consistently for raster, PDF and SVG."""
    import subprocess
    style='Bold Oblique' if bold and italic else 'Oblique' if italic else 'Bold' if bold else 'Book'
    query=family+':style='+style
    try:
        p = subprocess.run(['fc-match', '-f', '%{file}', query], capture_output=True, text=True, check=True).stdout.strip()
        if p and Path(p).is_file():
            # Serif families often call the face Italic rather than Oblique.
            # Fontconfig's exact style query may silently return the regular
            # face; request slant/weight when that happens.
            if italic and not any(k in ImageFont.truetype(p,12).getname()[1].lower() for k in ('italic','oblique')):
                fallback_query=family+':slant=italic:weight='+('bold' if bold else 'regular')
                alternate=subprocess.run(['fc-match','-f','%{file}',fallback_query],capture_output=True,text=True,check=True).stdout.strip()
                if alternate and Path(alternate).is_file():p=alternate
            return p
    except (OSError, subprocess.SubprocessError):
        pass
    name='DejaVuSans-BoldOblique.ttf' if bold and italic else 'DejaVuSans-Oblique.ttf' if italic else 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    for base in (Path('/usr/share/fonts/truetype/dejavu'), Path('C:/Windows/Fonts')):
        if (base/name).is_file():
            return str(base/name)
    # Named-palette compatibility already depends on Matplotlib. Its bundled
    # font resources also give consistent native text when fontconfig/system
    # DejaVu are unavailable; no Matplotlib plotting backend is used.
    from matplotlib import get_data_path
    bundled=Path(get_data_path())/'fonts'/'ttf'/name
    if bundled.is_file():return str(bundled)
    # Pillow resolves its platform font search; use the path it actually chose.
    return ImageFont.truetype(name, 12).path


def text_width(text,size,bold=False,family='DejaVu Sans',italic=False):
    return ImageFont.truetype(font_path(bold,family,italic), max(1, round(size))).getlength(str(text))


@lru_cache(maxsize=32)
def resolved_font_family(family):
    """Actual family name for SVG, matching the file used by PNG/PDF metrics."""
    return ImageFont.truetype(font_path(False,str(family)),12).getname()[0]


class ColorMapping:
    """Piecewise colorRamp2-like mapping with LAB or RGB interpolation.

    Values outside breaks saturate. Missing values receive na_col. Breaks are
    explicit; this object never normalizes data or infers quantile limits.
    """
    def __init__(self, breaks=None, colors=None, space='LAB', na_col=None,*,levels=None,name='',col_fun=None,full_col=None):
        from collections.abc import Mapping
        self.name=str(name);self.is_categorical=levels is not None or isinstance(colors,Mapping)
        if col_fun is not None:
            if full_col is not None:raise ValueError('full_col conflicts with col_fun')
            if breaks is not None or colors is not None or levels is not None:raise ValueError('col_fun conflicts with explicit breaks/colors/levels')
            if not isinstance(col_fun,ColorMapping):raise TypeError('col_fun must be a ColorMapping/colorRamp2 object')
            import copy
            self.__dict__.update(copy.deepcopy(col_fun.__dict__));self.name=str(name or getattr(col_fun,'name',''))
            self.na_color=np.asarray(to_rgb('#FFFFFF' if na_col is None else na_col))*255
            return
        na_col=('#FFFFFF' if self.is_categorical else 'grey') if na_col is None else na_col
        if self.is_categorical:
            levels=list(colors) if levels is None else list(levels)
            if not levels or len(set(levels))!=len(levels):raise ValueError('categorical levels must be nonempty and unique')
            colors=[colors[k] for k in levels] if isinstance(colors,Mapping) else list(colors)
            if len(colors)!=len(levels):raise ValueError('levels and colors must have equal length')
            self.levels=np.asarray(levels,dtype=object);self.breaks=self.levels.copy()
            self.colors=np.asarray([to_rgb(c) for c in colors],np.float32);self.na_color=np.asarray(to_rgb(na_col))*255
            if full_col is not None:
                if not isinstance(full_col,Mapping):raise TypeError('full_col must be a categorical color mapping')
                if any(k not in full_col for k in levels):raise ValueError('full_col must include every visible categorical level')
                self._full_colors={k:np.asarray(to_rgb(c),np.float32) for k,c in full_col.items()}
            return
        if full_col is not None:raise ValueError('full_col is only supported for categorical mappings')
        self.breaks = np.asarray(breaks, dtype=float)
        if self.breaks.ndim != 1 or len(self.breaks) < 2 or not np.all(np.isfinite(self.breaks)) or np.any(np.diff(self.breaks) <= 0):
            raise ValueError('breaks must be at least two finite, strictly increasing values')
        if len(colors) != len(self.breaks):
            raise ValueError('colors and breaks must have equal length')
        self.colors = np.array([to_rgb(c) for c in colors], dtype=np.float32)
        self.space = str(space).upper()
        if self.space not in ('LAB', 'RGB','SRGB'):
            raise ValueError('space must be LAB, RGB or sRGB')
        self.na_color = np.asarray(to_rgb(na_col))*255

    def __call__(self, values, *, bytes=False):
        if self.is_categorical:
            import pandas as pd
            v=np.asarray(values,dtype=object);flat=v.ravel();lookup=getattr(self,'_full_colors',None)
            if lookup is None:lookup=dict(zip(self.levels,self.colors))
            rows=[]
            for value in flat:
                if pd.isna(value):rows.append(self.na_color)
                elif value in lookup:rows.append(np.rint(lookup[value]*255))
                else:raise ValueError(f'unknown categorical level {value!r}')
            result=np.asarray(rows,np.uint8).reshape(v.shape+(3,))
            return result if bytes else result.astype(float)/255
        v=np.asarray(values,dtype=float)
        flat=v.ravel()
        source=self.colors
        if self.space=='LAB':
            source=cv2.cvtColor(source[None,:,:],cv2.COLOR_RGB2LAB)[0]
        elif self.space=='RGB':
            source=np.where(source<=.04045,source/12.92,((source+.055)/1.055)**2.4)
        mixed=np.stack([np.interp(flat,self.breaks,source[:,c]) for c in range(3)],axis=-1).astype(np.float32)
        if self.space=='LAB':
            mixed=cv2.cvtColor(mixed[None,:,:],cv2.COLOR_LAB2RGB)[0]
        elif self.space=='RGB':
            mixed=np.where(mixed<=.0031308,mixed*12.92,1.055*np.maximum(mixed,0)**(1/2.4)-.055)
        result=np.clip(np.rint(mixed*255),0,255).astype(np.uint8)
        result[~np.isfinite(flat)]=self.na_color.astype(np.uint8)
        result=result.reshape(v.shape+(3,))
        return result if bytes else result.astype(float)/255

    def lut(self, n=256, bgr=True):
        if self.is_categorical:
            rgb=self(self.levels,bytes=True)
            return rgb[:,::-1].copy() if bgr else rgb
        rgb=self(np.linspace(self.breaks[0],self.breaks[-1],n),bytes=True)
        return rgb[:,::-1].copy() if bgr else rgb


def colorRamp2(breaks, colors, space='LAB', na_col='grey'):
    return ColorMapping(breaks,colors,space,na_col)

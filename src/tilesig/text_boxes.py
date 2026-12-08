"""Measured, Unicode text boxes rendered directly through the native sinks."""
import math
import numpy as np
from PIL import ImageFont

from .style import Appearance,font_path,text_width
from .graphics import validate_gp,gp_value,color,font_face


def _texts(text):
    if text is None:return []
    if isinstance(text,str) or np.isscalar(text):return [str(text)]
    return [str(value) if value is not None else '' for value in text]


def _font(gp,i,a):
    size=a.pt(float(gp_value(gp,'fontsize',i,12)))
    family=str(gp_value(gp,'fontfamily',i,a.font_family))
    bold,italic=font_face(gp_value(gp,'fontface',i,'plain'))
    return size,family,bold,italic


def _text_size(text,size,family,bold,italic=False):
    font=ImageFont.truetype(font_path(bold,family,italic),max(1,round(size)))
    lines=str(text).split('\n')
    width=max((font.getlength(line) for line in lines),default=0)
    heights=[font.getbbox(line)[3]-font.getbbox(line)[1] if line else 0 for line in lines]
    height=max(heights,default=0)+max(0,len(lines)-1)*size*1.2
    return width,height


def _convert(value,a,unit):
    if unit=='px':return value
    if unit=='mm':return value/a.dpi*25.4
    if unit=='cm':return value/a.dpi*2.54
    if unit=='pt':return value/a.dpi*72
    if unit in ('in','inches'):return value/a.dpi
    raise ValueError('unit must be mm, cm, pt, px or inches')


def _max_text(text,gp,rot,unit,dpi,axis):
    if not np.isfinite([rot,dpi]).all() or dpi<=0:raise ValueError('rotation and DPI must be finite; DPI must be positive')
    gp=validate_gp(gp,{'fontsize','fontfamily','fontface','col','fill'})
    a=Appearance(dpi);theta=math.radians(rot)
    sizes=[]
    for i,item in enumerate(_texts(text)):
        size,family,bold,italic=_font(gp,i,a)
        w,h=_text_size(item,size,family,bold,italic)
        sizes.append(abs(math.cos(theta))*w+abs(math.sin(theta))*h if axis==0 else abs(math.sin(theta))*w+abs(math.cos(theta))*h)
    return _convert(max(sizes,default=0),a,unit)


def max_text_width(text,gp=None,rot=0,*,unit='mm',dpi=300):return _max_text(text,gp,rot,unit,dpi,0)
def max_text_height(text,gp=None,rot=0,*,unit='mm',dpi=300):return _max_text(text,gp,rot,unit,dpi,1)


class TextBox:
    """Flow text segments with physical font sizes and measured backgrounds.

    ``max_width`` is content width in mm; padding/line_space/text_space are
    points. A long unbreakable word can expand the content width, matching R's
    textbox intent. Per-segment colors/font sizes/bold faces are supported.
    Mixed font families in one box and R viewport objects are not supported.
    """
    def __init__(self,text,*,gp=None,background_gp=None,round_corners=False,r=.1,
                 line_space=4,text_space=4,max_width=100,padding=4,
                 first_text_from='top',add_new_line=False,word_wrap=False):
        if not np.isfinite([line_space,text_space,max_width,r]).all() or max_width<=0:raise ValueError('max_width must be positive and all sizes finite')
        if min(line_space,text_space,r)<0 or r>.5:raise ValueError('spaces must be nonnegative and r must lie in [0,.5]')
        if first_text_from not in ('top','bottom'):raise ValueError('first_text_from must be top or bottom')
        self.text=_texts(text)
        self.gp=validate_gp(gp,{'col','fontsize','fontface','fontfamily'})
        self.background_gp=validate_gp(background_gp or {'col':'black','fill':None},{'col','fill','lwd'})
        families={str(gp_value(self.gp,'fontfamily',i,'DejaVu Sans')) for i in range(max(1,len(self.text)))}
        if len(families)>1:raise ValueError('a textbox currently requires one fontfamily')
        self.font_family=next(iter(families))
        pads=np.atleast_1d(np.asarray(padding,dtype=float))
        if pads.shape not in ((1,),(2,),(4,)) or not np.isfinite(pads).all() or np.any(pads<0):raise ValueError('padding must have 1,2 or 4 nonnegative point values')
        if len(pads)==1:pads=np.repeat(pads,4)
        elif len(pads)==2:pads=np.array([pads[0],pads[1],pads[0],pads[1]])
        self.padding=pads;self.max_width=float(max_width)
        self.line_space=float(line_space);self.text_space=float(text_space)
        self.first_text_from=first_text_from;self.add_new_line=bool(add_new_line);self.word_wrap=bool(word_wrap)
        self.round_corners=bool(round_corners);self.r=float(r)

    def _layout(self,a):
        segments=[]
        for i,text in enumerate(self.text):
            size,family,bold,italic=_font(self.gp,i,a)
            # Explicit newlines are retained even when word wrapping is off.
            paragraphs=text.split('\n')
            for paragraph_id,paragraph in enumerate(paragraphs):
                words=paragraph.split() if self.word_wrap else [paragraph]
                if not words:words=['']
                for word in words:
                    segments.append([word,size,family,bold,italic,color(gp_value(self.gp,'col',i,'black')),False])
                if paragraph_id<len(paragraphs)-1:segments[-1][-1]=True
            if self.add_new_line and segments:segments[-1][-1]=True
        width_limit=max([a.mm(self.max_width)]+[text_width(s[0],s[1],s[3],s[2],s[4]) for s in segments])
        gap=a.pt(self.text_space);line_gap=a.pt(self.line_space)
        lines=[];line=[];width=0
        for segment in segments:
            w=text_width(segment[0],segment[1],segment[3],segment[2],segment[4])
            if line and (width+gap+w>width_limit or line[-1][0][-1]):
                lines.append((line,width,max(node[0][1] for node in line)));line=[];width=0
            x=width+(gap if line else 0)
            line.append((segment,x,w));width=x+w
        if line:lines.append((line,width,max(node[0][1] for node in line)))
        content_w=max((w for _,w,_ in lines),default=0)
        content_h=sum(h for _,_,h in lines)+max(0,len(lines)-1)*line_gap
        bottom,left,top,right=[a.pt(v) for v in self.padding]
        nodes=[];cursor=0
        for line,_,height in lines:
            y=cursor+height/2
            if self.first_text_from=='bottom':y=content_h-y
            for segment,x,_ in line:
                word,size,family,bold,italic,rgb,_=segment
                nodes.append((left+x,top+y,word,size,family,bold,italic,rgb))
            cursor+=height+line_gap
        return content_w+left+right,content_h+top+bottom,nodes

    def measure(self,*,dpi=300,unit='mm'):
        a=Appearance(dpi,font_family=self.font_family);w,h,_=self._layout(a)
        return _convert(w,a,unit),_convert(h,a,unit)

    def draw(self,sink,x=0,y=0,*,dpi=300):
        from .appearance import _text
        a=Appearance(dpi,font_family=self.font_family);w,h,nodes=self._layout(a)
        fill=color(gp_value(self.background_gp,'fill',0));stroke=color(gp_value(self.background_gp,'col',0,'black'))
        linewidth=a.pt(float(gp_value(self.background_gp,'lwd',0,.75)))
        if self.round_corners and self.r:
            radius=min(w,h)*self.r;points=[]
            for cx,cy,start in ((x+w-radius,y+radius,-90),(x+w-radius,y+h-radius,0),(x+radius,y+h-radius,90),(x+radius,y+radius,180)):
                points.extend((cx+radius*np.cos(t),cy+radius*np.sin(t)) for t in np.linspace(np.deg2rad(start),np.deg2rad(start+90),9))
            pts=' '.join(f'{xx},{yy}' for xx,yy in points)
            sink.write(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{linewidth}"/>')
        else:sink.write(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{linewidth}"/>')
        for xx,yy,text,size,family,bold,italic,rgb in nodes:_text(sink,x+xx,y+yy,text,size,bold=bold,italic=italic,color=rgb)
        return w,h

    def save(self,path,fmt=None,dpi=300):
        from .pdf_renderer import PdfSink
        from .api import _save_ops
        if not np.isfinite(dpi) or dpi<=0:raise ValueError('DPI must be positive and finite')
        w,h=self.measure(dpi=dpi,unit='px');pad=max(2,dpi/72)
        if (w+2*pad)*(h+2*pad)>20_000_000 or max(w,h)+2*pad>10_000:raise ValueError('textbox exceeds canvas budget; reduce DPI/text size or split the text')
        sink=PdfSink();self.draw(sink,pad,pad,dpi=dpi)
        _save_ops(sink,math.ceil(w+2*pad),math.ceil(h+2*pad),dpi,self.font_family,path,fmt)


def textbox_grob(text,**kwargs):return TextBox(text,**kwargs)

def grid_textbox(sink,text,*,x=0,y=0,dpi=300,**kwargs):
    """Draw at explicit top-left pixel coordinates instead of R viewport state."""
    box=TextBox(text,**kwargs);box.draw(sink,x,y,dpi=dpi);return box


__all__=['TextBox','textbox_grob','grid_textbox','max_text_width','max_text_height']

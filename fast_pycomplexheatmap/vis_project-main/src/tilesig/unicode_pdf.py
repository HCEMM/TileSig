"""Direct PDF sink with embedded Unicode fonts, consuming drawing primitives."""
import io
from functools import lru_cache

import numpy as np
from PIL import Image, ImageFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from .pdf_renderer import PdfSink, _IndexedImage
from .style import font_path


@lru_cache(maxsize=16)
def register_fonts(family,include_italic=False):
    regular='Heatmap-'+str(abs(hash(font_path(False,family))))
    bold=regular+'-Bold'
    pdfmetrics.registerFont(TTFont(regular,font_path(False,family)))
    pdfmetrics.registerFont(TTFont(bold,font_path(True,family)))
    if include_italic:
        italic=regular+'-Oblique';bolditalic=regular+'-BoldOblique'
        pdfmetrics.registerFont(TTFont(italic,font_path(False,family,True)))
        pdfmetrics.registerFont(TTFont(bolditalic,font_path(True,family,True)))
        return regular,bold,italic,bolditalic
    return regular,bold


@lru_cache(maxsize=256)
def _font_metrics(family,bold,italic,size):
    return ImageFont.truetype(font_path(bold,family,italic),max(1,round(size))).getmetrics()


class UnicodePdfSink(PdfSink):
    def __init__(self,page_w,page_h,dpi=300,font_family='DejaVu Sans'):
        super().__init__(page_w,page_h)
        self.dpi=dpi
        self.font_family=font_family

    def _canvas(self, output, full_w, full_h):
        scale = 72 / self.dpi
        canvas = Canvas(output, pagesize=(full_w * scale, full_h * scale),
                        pageCompression=1, invariant=1)
        canvas.scale(scale, scale)
        return canvas

    def finalize(self,output_path,full_w,full_h):
        canvas = self._canvas(str(output_path), full_w, full_h)
        for op in self._ops:
            self._draw_op(canvas, full_h, op)
        canvas.showPage()
        canvas.save()

    def _draw_op(self, c, full_h, op):
        kind=op[0]
        if kind=='polygon':
            _,points,fill,stroke,sw,alpha=op
            c.saveState()
            if fill is not None:c.setFillColorRGB(*fill)
            if stroke is not None:c.setStrokeColorRGB(*stroke)
            c.setLineWidth(sw or 0)
            if alpha is not None:c.setFillAlpha(alpha)
            shape=c.beginPath();shape.moveTo(points[0][0],full_h-points[0][1])
            for xx,yy in points[1:]:shape.lineTo(xx,full_h-yy)
            shape.close();c.drawPath(shape,stroke=int(stroke is not None),fill=int(fill is not None));c.restoreState()
        elif kind=='image':
            _,x,y,w,h,payload=op
            if isinstance(payload,_IndexedImage):
                idx=np.frombuffer(payload.indices,np.uint8).reshape(payload.height,payload.width)
                pal=np.frombuffer(bytes.fromhex(payload.palette_hex.decode('ascii')),np.uint8).reshape(-1,3)
                im=Image.fromarray(pal[idx])
            else:
                im=Image.open(io.BytesIO(payload))
            c.drawImage(ImageReader(im),x,full_h-y-h,w,h,mask='auto')
        elif kind=='rect':
            _,x,y,w,h,fill,stroke,sw,alpha=op
            c.saveState()
            if fill is not None:c.setFillColorRGB(*fill)
            if stroke is not None:c.setStrokeColorRGB(*stroke)
            c.setLineWidth(sw or 0)
            if alpha is not None:c.setFillAlpha(alpha)
            c.rect(x,full_h-y-h,w,h,stroke=int(stroke is not None),fill=int(fill is not None))
            c.restoreState()
        elif kind in ('line','lines'):
            if kind=='line':
                _,x1,y1,x2,y2,stroke,sw=op
                segments=[(x1,y1,x2,y2)]
            else:_,segments,stroke,sw=op
            if stroke is None:return
            c.setStrokeColorRGB(*stroke);c.setLineWidth(sw)
            c.lines([(a,full_h-b,d,full_h-e) for a,b,d,e in segments])
        elif kind=='circle':
            _,x,y,r,fill,stroke,sw=op
            if fill is not None:c.setFillColorRGB(*fill)
            if stroke is not None:c.setStrokeColorRGB(*stroke);c.setLineWidth(sw)
            c.circle(x,full_h-y,r,stroke=int(stroke is not None),fill=int(fill is not None))
        elif kind=='text':
            _,x,y,content,fname,size,rgb,anchor,baseline,rot=op
            family=getattr(fname,'family',None) or self.font_family
            regular,bold,italic,bolditalic=register_fonts(family,include_italic=True)
            font=(bolditalic if 'Bold' in fname else italic) if 'Oblique' in fname or 'Italic' in fname else bold if 'Bold' in fname else regular
            c.setFont(font,size)
            c.setFillColorRGB(*(rgb or (0,0,0)))
            width=pdfmetrics.stringWidth(content,font,size)
            dx=-width/2 if anchor=='middle' else -width if anchor=='end' else 0
            # Match the raster sink's Pillow anchors in the same pixel
            # coordinate system. PDF baselines increase upwards; middle
            # alignment moves the baseline below the SVG anchor.
            ascent,descent=_font_metrics(family,'Bold' in fname,'Oblique' in fname or 'Italic' in fname,size)
            alignment=str(baseline or '').lower()
            off=(ascent-descent)/2 if 'middle' in alignment else ascent if 'hanging' in alignment or 'before' in alignment else -descent if 'after' in alignment else 0
            c.saveState()
            if rot:
                angle,rx,ry=rot
                c.translate(rx,full_h-ry);c.rotate(-angle)
                c.drawString(x-rx+dx,ry-y-off,content)
            else:c.drawString(x+dx,full_h-y-off,content)
            c.restoreState()

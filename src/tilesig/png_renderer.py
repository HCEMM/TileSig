"""
Fast PNG/JPG/TIFF writer for ClusterMapPlotter.

The default raster path builds a large SVG string with every raster block
embedded as a base64 ``<image>`` and then asks ``resvg`` to parse, decode,
re-composite and re-encode the whole canvas.  For big heatmaps the embedded
images dominate the SVG (tens of MB) and ``resvg`` ends up re-doing work the
renderer already performed.

``PngComposeSink`` avoids that: it consumes the exact same SVG fragments the
renderer emits through ``f.write(...)``.  Raster fragments (``<image>``) are
decoded and pasted straight onto an in-memory cv2 canvas, while the remaining
vector fragments are parsed into drawing ops (reusing :class:`PdfSink`'s
parser) and rasterised directly with cv2/PIL at the end.

No full-canvas transparent overlay is rendered through ``resvg`` anymore, which
is the dominant fixed cost for large canvases (allocating and PNG-encoding tens
of megapixels just to draw a few labels).  The raster is never re-encoded
through resvg either.
"""

import base64
import io
import os
import re
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .pdf_renderer import PdfSink

_IMG_RE = re.compile(r'<image\b[^>]*>')
_IMG_ATTRS_RE = re.compile(r'(?<![-\w])(x|y|width|height)\s*=\s*["\']?(-?[\d.]+)')

_FONT_CANDIDATES = {
    'Helvetica': ['arial.ttf', 'Arial.ttf', 'DejaVuSans.ttf'],
    'Helvetica-Bold': ['arialbd.ttf', 'Arial_Bold.ttf', 'DejaVuSans-Bold.ttf'],
    'Helvetica-Oblique': ['ariali.ttf', 'DejaVuSans-Oblique.ttf'],
    'Helvetica-BoldOblique': ['arialbi.ttf', 'DejaVuSans-BoldOblique.ttf'],
    'Courier': ['cour.ttf', 'DejaVuSansMono.ttf'],
    'Courier-Bold': ['courbd.ttf', 'DejaVuSansMono-Bold.ttf'],
    'Times-Roman': ['times.ttf', 'DejaVuSerif.ttf'],
    'Times-Bold': ['timesbd.ttf', 'DejaVuSerif-Bold.ttf'],
}
_font_cache = {}


def _load_font(fname, size):
    key = (fname, max(1, int(round(size))))
    f = _font_cache.get(key)
    if f is not None:
        return f
    candidates = _FONT_CANDIDATES.get(fname, _FONT_CANDIDATES['Helvetica'])
    font = None
    for cand in candidates:
        try:
            font = ImageFont.truetype(cand, key[1])
            break
        except Exception:
            continue
    if font is None:
        try:
            font = ImageFont.load_default(key[1])
        except Exception:
            font = ImageFont.load_default()
    _font_cache[key] = font
    return font


class PngComposeSink(PdfSink):
    """Compose raster blocks directly and rasterise the vector overlay in-process.

    Subclasses :class:`PdfSink` to reuse its SVG-fragment parser: vector
    fragments are turned into drawing ops, raster fragments are pasted onto a
    cv2 canvas instead of being emitted into an SVG.  Call :meth:`finalize`.

    At finalize time it picks the cheaper of two strategies:

    * **direct** rasterisation of the collected ops (best when the vector
      content is sparse — e.g. no row/column names or dendrograms), which avoids
      rendering a full-canvas transparent overlay;
    * **overlay** rendering via ``resvg`` (best when there are many text/shape
      ops, where per-op drawing would be slower than one ``resvg`` pass).
    """

    # Above this many vector ops, rendering the overlay with resvg is cheaper
    # than drawing each op individually.
    DIRECT_OPS_LIMIT = 200

    def __init__(self, page_w, page_h):
        super().__init__(page_w=page_w, page_h=page_h)
        self.page_w = int(page_w)
        self.page_h = int(page_h)
        # BGR canvas, white background (matches the renderer's white <rect>).
        self._canvas = np.full((self.page_h, self.page_w, 3), 255, np.uint8)
        # Vector fragments, kept for the resvg-overlay fallback.
        self._svg = io.StringIO()

    # ── raster helpers ───────────────────────────────────────────────────

    def _paste(self, x, y, w, h, img_bgr):
        """Paste ``img_bgr`` (HxWx3) at (x, y) scaled to (w, h), clipped."""
        if img_bgr is None:
            return
        x = int(round(x))
        y = int(round(y))
        w = int(round(w))
        h = int(round(h))
        if w <= 0 or h <= 0:
            return
        if img_bgr.shape[1] != w or img_bgr.shape[0] != h:
            img_bgr = cv2.resize(img_bgr, (w, h), interpolation=cv2.INTER_NEAREST)

        cx0 = max(0, x)
        cy0 = max(0, y)
        cx1 = min(self.page_w, x + w)
        cy1 = min(self.page_h, y + h)
        if cx0 >= cx1 or cy0 >= cy1:
            return
        sx0 = cx0 - x
        sy0 = cy0 - y
        self._canvas[cy0:cy1, cx0:cx1] = img_bgr[sy0:sy0 + (cy1 - cy0),
                                                 sx0:sx0 + (cx1 - cx0)]

    def _paste_png(self, x, y, w, h, png_bytes):
        arr = cv2.imdecode(np.frombuffer(png_bytes, np.uint8), cv2.IMREAD_COLOR)
        if arr is None:
            return
        self._paste(x, y, w, h, arr)

    def write_image(self, x, y, w, h, png_bytes):
        """Direct raster write used by the rasterised heatmap path."""
        if not png_bytes:
            return
        self._paste_png(x, y, w, h, png_bytes)

    def write_raster(self, x, y, w, h, arr):
        """Raw BGR array write (no PNG round-trip) used by the heatmap path."""
        self._paste(x, y, w, h, arr)

    def write_indexed_raster(self, x, y, w, h, indices, palette_rgb):
        """Map uint8 LUT indices through the palette and paste (no RGB PNG)."""
        if indices is None:
            return
        arr = np.ascontiguousarray(indices, dtype=np.uint8)
        pal = np.ascontiguousarray(palette_rgb, dtype=np.uint8).reshape(-1, 3)
        block_bgr = np.ascontiguousarray(pal[arr][:, :, ::-1])  # RGB palette -> BGR canvas
        self._paste(x, y, w, h, block_bgr)

    # ── SVG fragment sink ────────────────────────────────────────────────

    def _handle_images(self, fragment):
        """Extract/paste every ``<image>`` in ``fragment``; return the rest."""
        for m in _IMG_RE.finditer(fragment):
            tag = m.group(0)
            vals = {}
            for a in _IMG_ATTRS_RE.finditer(tag):
                try:
                    vals[a.group(1)] = float(a.group(2))
                except ValueError:
                    pass
            i = tag.find('base64,')
            if i < 0:
                continue
            start = i + len('base64,')
            end = tag.find('"', start)
            if end < 0:
                end = tag.find("'", start)
            if end < 0:
                end = len(tag)
            try:
                png = base64.b64decode(tag[start:end])
            except Exception:
                continue
            self._paste_png(vals.get('x', 0.0), vals.get('y', 0.0),
                            vals.get('width', 0.0), vals.get('height', 0.0), png)
        return _IMG_RE.sub('', fragment)

    def write(self, fragment):
        if not fragment:
            return
        if '<image' in fragment:
            fragment = self._handle_images(fragment)
            if not fragment.strip():
                return
        # The renderer paints a full-canvas white background first; the canvas
        # is already white, so skip it (it would otherwise cover the raster).
        s = fragment.lstrip()
        if (s.startswith('<rect') and 'width="100%"' in s
                and 'height="100%"' in s and 'fill="white"' in s):
            return
        # Keep the vector fragment for the resvg-overlay fallback and parse it
        # into drawing ops for the direct-rasterisation path.
        self._svg.write(fragment)
        super().write(fragment)

    # ── vector rasterisation ─────────────────────────────────────────────

    @staticmethod
    def _bgr(rgb):
        return (int(round(rgb[2] * 255)), int(round(rgb[1] * 255)), int(round(rgb[0] * 255)))

    def _draw_ops(self):
        for op in self._ops:
            kind = op[0]
            if kind == 'polygon':
                _,points,fill,stroke,sw,alpha=op
                pts=np.rint(np.asarray(points)).astype(np.int32)
                if fill is not None:
                    if alpha is None or alpha>=1:cv2.fillPoly(self._canvas,[pts],self._bgr(fill),lineType=cv2.LINE_AA)
                    elif alpha>0:
                        x0=max(0,int(pts[:,0].min()));y0=max(0,int(pts[:,1].min()))
                        x1=min(self.page_w,int(pts[:,0].max())+1);y1=min(self.page_h,int(pts[:,1].max())+1)
                        if x1>x0 and y1>y0:
                            mask=np.zeros((y1-y0,x1-x0),np.uint8)
                            cv2.fillPoly(mask,[pts-[x0,y0]],round(alpha*255),lineType=cv2.LINE_AA)
                            a=mask[:,:,None].astype(np.uint16);dst=self._canvas[y0:y1,x0:x1].astype(np.uint16)
                            color=np.asarray(self._bgr(fill),np.uint16)
                            self._canvas[y0:y1,x0:x1]=((color*a+dst*(255-a))//255).astype(np.uint8)
                if stroke is not None:cv2.polylines(self._canvas,[pts],True,self._bgr(stroke),max(1,round(sw)),cv2.LINE_AA)
            elif kind == 'rect':
                self._draw_rect(op)
            elif kind == 'line':
                _, x1, y1, x2, y2, stroke, sw = op
                if stroke is not None:
                    if self._draw_axis_lines([(x1,y1,x2,y2)],stroke,sw):continue
                    cv2.line(self._canvas, (int(round(x1)), int(round(y1))),
                             (int(round(x2)), int(round(y2))), self._bgr(stroke),
                             max(1, int(round(sw))), cv2.LINE_AA)
            elif kind == 'lines':
                self._draw_lines(op)
            elif kind == 'circle':
                self._draw_circle(op)
            elif kind == 'text':
                self._draw_text(op)

    def _draw_circle(self,op):
        # Analytic radial coverage retains fractional centres/radii and stroke
        # widths. Work is bounded to this circle's clipped bounding rectangle.
        _,cx,cy,r,fill,stroke,sw=op
        half=sw/2 if stroke is not None else 0
        x0=max(0,int(np.floor(cx-r-half-1)));x1=min(self.page_w,int(np.ceil(cx+r+half+1)))
        y0=max(0,int(np.floor(cy-r-half-1)));y1=min(self.page_h,int(np.ceil(cy+r+half+1)))
        if x1<=x0 or y1<=y0:return
        yy,xx=np.ogrid[y0:y1,x0:x1]
        distance=np.hypot(xx+.5-cx,yy+.5-cy)
        region=self._canvas[y0:y1,x0:x1].astype(np.float64)
        def paint(rgb,coverage):
            nonlocal region
            alpha=coverage[:,:,None]
            region=region*(1-alpha)+np.asarray(self._bgr(rgb))*alpha
        if fill is not None:paint(fill,np.clip(r+.5-distance,0,1))
        if stroke is not None:
            outer=np.clip(r+half+.5-distance,0,1)
            inner=np.clip(r-half+.5-distance,0,1) if r>=half else np.zeros_like(distance)
            paint(stroke,outer-inner)
        self._canvas[y0:y1,x0:x1]=np.rint(region).astype(np.uint8)

    def _draw_rect(self, op):
        _, x, y, w, h, fill, stroke, sw, fa = op
        if fill is not None:
            x0, y0 = int(round(x)), int(round(y))
            x1, y1 = int(round(x + w)), int(round(y + h))
            if x1 > x0 and y1 > y0:
                col = self._bgr(fill)
                if fa is not None and fa < 1.0:
                    self._blend_rect(x0, y0, x1, y1, col, fa)
                else:
                    cv2.rectangle(self._canvas, (x0, y0), (x1 - 1, y1 - 1), col, -1)
        if stroke is not None:
            s = max(1, int(round(sw)))
            # SVG centres the stroke on the rectangle path, so expand the frame
            # by half the stroke width (cv2 paints the outline *inside* its
            # rectangle).  Without this a border-only rect would also eat half a
            # row/column from the bordered cell.
            half = s / 2.0
            x0, y0 = int(round(x - half)), int(round(y - half))
            x1, y1 = int(round(x + w + half)), int(round(y + h + half))
            if x1 > x0 and y1 > y0:
                col = self._bgr(stroke)
                sy1 = y1 - 1
                sx1 = x1 - 1
                # Draw the frame as four filled bars instead of
                # cv2.rectangle(..., thickness): the latter bevels the outer
                # corners, which shows up as ugly rounded corners in PNG/JPG/TIFF.
                # Top + bottom bars span the full width so the corners are square.
                cv2.rectangle(self._canvas, (x0, y0),
                              (sx1, min(y0 + s - 1, sy1)), col, -1)
                cv2.rectangle(self._canvas, (x0, max(sy1 - s + 1, y0)),
                              (sx1, sy1), col, -1)
                # Left + right bars fill the remaining height between them.
                if sy1 - s >= y0 + s:
                    cv2.rectangle(self._canvas, (x0, y0 + s),
                                  (min(x0 + s - 1, sx1), sy1 - s), col, -1)
                    cv2.rectangle(self._canvas, (max(sx1 - s + 1, x0), y0 + s),
                                  (sx1, sy1 - s), col, -1)

    def _blend_rect(self, x0, y0, x1, y1, col, alpha):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.page_w, x1); y1 = min(self.page_h, y1)
        if x0 >= x1 or y0 >= y1:
            return
        a = int(round(alpha * 255))
        region = self._canvas[y0:y1, x0:x1].astype(np.uint16)
        colarr = np.array(col, np.uint16)
        self._canvas[y0:y1, x0:x1] = (
            (colarr * a + region * (255 - a)) // 255).astype(np.uint8)

    def _draw_lines(self, op):
        _, segs, stroke, sw = op
        if stroke is None or not segs:
            return
        if self._draw_axis_lines(segs,stroke,sw):return
        pts = [(segs[0][0], segs[0][1])]
        pts.extend((s[2], s[3]) for s in segs)
        arr = np.array([[int(round(px)), int(round(py))] for px, py in pts],
                       np.int32).reshape(-1, 1, 2)
        cv2.polylines(self._canvas, [arr], False, self._bgr(stroke),
                      max(1, int(round(sw))), cv2.LINE_AA)

    def _draw_axis_lines(self,segs,stroke,sw):
        """Subpixel coverage for orthogonal paths, with bounded native tiles.

        OpenCV's integer line thickness makes a1.5px tree substantially heavier
        than the same vector/PDF stroke. Keep fractional coordinates and widths;
        diagonal paths still use OpenCV's antialiased line implementation.
        """
        if any(x1!=x2 and y1!=y2 for x1,y1,x2,y2 in segs):return False
        if sw<=0:return True
        half=sw/2;rectangles=[]
        for x1,y1,x2,y2 in segs:
            if x1==x2:rectangles.append((x1-half,min(y1,y2),x1+half,max(y1,y2)))
            else:rectangles.append((min(x1,x2),y1-half,max(x1,x2),y1+half))
        # Square joins fill the outer corner of orthogonal SVG miter paths.
        for previous,current in zip(segs,segs[1:]):
            x,y=previous[2:]
            if (x,y)==tuple(current[:2]):rectangles.append((x-half,y-half,x+half,y+half))
        x0=max(0,int(np.floor(min(r[0] for r in rectangles))))
        y0=max(0,int(np.floor(min(r[1] for r in rectangles))))
        x1=min(self.page_w,int(np.ceil(max(r[2] for r in rectangles))))
        y1=min(self.page_h,int(np.ceil(max(r[3] for r in rectangles))))
        color=np.asarray(self._bgr(stroke),np.float32)
        for top in range(y0,y1,512):
            bottom=min(y1,top+512);yy=np.arange(top,bottom,dtype=float)
            for left in range(x0,x1,512):
                right=min(x1,left+512);xx=np.arange(left,right,dtype=float)
                coverage=np.zeros((bottom-top,right-left),np.float32)
                for rx0,ry0,rx1,ry1 in rectangles:
                    if rx1<=left or rx0>=right or ry1<=top or ry0>=bottom:continue
                    cx=np.clip(np.minimum(xx+1,rx1)-np.maximum(xx,rx0),0,1)
                    cy=np.clip(np.minimum(yy+1,ry1)-np.maximum(yy,ry0),0,1)
                    np.maximum(coverage,cy[:,None]*cx[None,:],out=coverage)
                alpha=coverage[:,:,None]
                region=self._canvas[top:bottom,left:right]
                region[:]=np.rint(region.astype(np.float32)*(1-alpha)+color*alpha).astype(np.uint8)
        return True

    def _draw_text(self, op):
        _, x, y, content, fname, size, rgb, anchor, dbl, rot = op
        if not content:
            return
        family=getattr(fname,'family',None) or getattr(self,'font_family',None)
        if family is not None:
            from .style import font_path
            font = ImageFont.truetype(font_path('Bold' in fname,family,'Oblique' in fname or 'Italic' in fname), max(1, int(round(size))))
        else:
            font = _load_font(fname, size)
        col = (0, 0, 0) if rgb is None else (
            int(round(rgb[0] * 255)), int(round(rgb[1] * 255)), int(round(rgb[2] * 255)))
        ha = {'start': 'l', 'middle': 'm', 'end': 'r'}.get(str(anchor).lower(), 'l')
        d = str(dbl).lower() if dbl else ''
        if 'middle' in d:
            va = 'm'
        elif 'hanging' in d or 'before' in d:
            va = 'a'
        elif 'after' in d:
            va = 'd'
        else:
            va = 's'
        pil_anchor = ha + va

        tmp = Image.new('RGBA', (1, 1))
        bbox = ImageDraw.Draw(tmp).textbbox((0, 0), content, font=font, anchor=pil_anchor)
        tw = max(1, bbox[2] - bbox[0])
        th = max(1, bbox[3] - bbox[1])
        s = int(2 * (tw + th)) + 8
        img = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        dd = ImageDraw.Draw(img)
        c = s // 2
        dd.text((c, c), content, font=font, fill=col, anchor=pil_anchor)
        if rot is not None:
            # SVG rotate() is clockwise; PIL rotates counter-clockwise.  The
            # rotation origin equals the text anchor in every emitter, which is
            # the image centre here, so rotating about the centre keeps it fixed.
            angle = rot[0]
            img = img.rotate(-angle, resample=Image.BICUBIC, center=(c, c))

        arr = np.array(img)
        a = arr[:, :, 3:4].astype(np.uint16)
        if not a.any():
            return
        src = arr[:, :, :3].astype(np.uint16)[:, :, ::-1]  # RGB -> BGR
        px = int(round(x)) - c
        py = int(round(y)) - c
        x0 = max(0, px); y0 = max(0, py)
        x1 = min(self.page_w, px + s); y1 = min(self.page_h, py + s)
        if x0 >= x1 or y0 >= y1:
            return
        sub_a = a[y0 - py:y1 - py, x0 - px:x1 - px]
        sub_src = src[y0 - py:y1 - py, x0 - px:x1 - px]
        dst = self._canvas[y0:y1, x0:x1].astype(np.uint16)
        self._canvas[y0:y1, x0:x1] = (
            (sub_src * sub_a + dst * (255 - sub_a)) // 255).astype(np.uint8)

    # ── output ───────────────────────────────────────────────────────────

    def _composite_overlay(self):
        """Render the vector fragments with resvg (transparent) and composite."""
        from resvg_py import svg_to_bytes

        header = (
            '<svg xmlns="http://www.w3.org/2000/svg" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{self.page_w}" height="{self.page_h}" '
            f'viewBox="0 0 {self.page_w} {self.page_h}">'
        )
        svg_text = header + self._svg.getvalue() + '</svg>'
        overlay_png = svg_to_bytes(
            svg_string=svg_text, dpi=96.0, background=None,
            shape_rendering='crisp_edges', image_rendering='optimize_speed',
        )
        ov = cv2.imdecode(np.frombuffer(overlay_png, np.uint8), cv2.IMREAD_UNCHANGED)
        if ov is None:
            return
        if ov.shape[2] == 4:
            alpha = ov[:, :, 3]
            mask = alpha > 0
            if mask.any():
                src = ov[mask][:, :3].astype(np.uint16)
                a = alpha[mask][:, None].astype(np.uint16)
                dst = self._canvas[mask].astype(np.uint16)
                self._canvas[mask] = ((src * a + dst * (255 - a)) // 255).astype(np.uint8)
        else:
            self._canvas[:] = ov[:, :, :3]

    def finalize(self, output_path, full_w, full_h, fmt='png'):
        """Rasterise the collected vector content, then write the image."""
        t0 = time.time()
        if len(self._ops) > self.DIRECT_OPS_LIMIT:
            self._composite_overlay()
        else:
            self._draw_ops()

        out_dir = os.path.dirname(output_path)
        if out_dir and not os.path.exists(out_dir):
            os.makedirs(out_dir)

        if fmt in ('tiff', 'tif'):
            from PIL import Image as _Image
            rgb = cv2.cvtColor(self._canvas, cv2.COLOR_BGR2RGB)
            options = {'dpi': (self.dpi, self.dpi)} if hasattr(self, 'dpi') else {}
            _Image.fromarray(rgb).save(output_path, 'TIFF', **options)
        elif fmt in ('jpg', 'jpeg'):
            ok, enc = cv2.imencode('.jpg', self._canvas,
                                   [int(cv2.IMWRITE_JPEG_QUALITY), 95])
            with open(output_path, 'wb') as f:
                f.write(enc.tobytes())
        else:
            level = getattr(self, 'png_compression', 1)
            try:
                level = max(0, min(9, int(level)))
            except (TypeError, ValueError):
                level = 1
            ok, enc = cv2.imencode('.png', self._canvas,
                                   [int(cv2.IMWRITE_PNG_COMPRESSION), level])
            with open(output_path, 'wb') as f:
                f.write(enc.tobytes())

        return time.time() - t0


class OrderedPngSink(PngComposeSink):
    """Keep raster images and vector primitives in their actual paint order.

    The legacy composer pastes images immediately and paints vectors later.
    That optimization is unsafe when an earlier opaque background overlaps an
    image. This sink stores bounded display tiles as indexed payloads and paints
    each operation in order onto the same OpenCV canvas. It never expands an
    original source-sized matrix merely to reduce it to display resolution.
    """
    DIRECT_OPS_LIMIT = float('inf')
    write = PdfSink.write
    write_image = PdfSink.write_image
    write_indexed_raster = PdfSink.write_indexed_raster

    def _paste_png(self,x,y,w,h,png_bytes):
        arr=cv2.imdecode(np.frombuffer(png_bytes,np.uint8),cv2.IMREAD_UNCHANGED)
        if arr is None:return
        if arr.dtype==np.uint16:arr=(arr/257).round().astype(np.uint8)
        if arr.ndim==2:arr=cv2.cvtColor(arr,cv2.COLOR_GRAY2BGR)
        if arr.shape[2]!=4:
            self._paste(x,y,w,h,arr);return
        x,y,w,h=map(lambda v:int(round(v)),(x,y,w,h))
        if w<=0 or h<=0:return
        arr=cv2.resize(arr,(w,h),interpolation=cv2.INTER_NEAREST)
        x0=max(0,x);y0=max(0,y);x1=min(self.page_w,x+w);y1=min(self.page_h,y+h)
        if x1<=x0 or y1<=y0:return
        source=arr[y0-y:y1-y,x0-x:x1-x]
        alpha=source[:,:,3:4].astype(np.uint16)
        dst=self._canvas[y0:y1,x0:x1].astype(np.uint16)
        self._canvas[y0:y1,x0:x1]=((source[:,:,:3].astype(np.uint16)*alpha+dst*(255-alpha))//255).astype(np.uint8)

    def finalize(self,output_path,full_w,full_h,fmt='png'):
        elapsed=super().finalize(output_path,full_w,full_h,fmt)
        dpi=getattr(self,'dpi',None)
        if dpi is None:return elapsed
        from pathlib import Path
        import struct,zlib
        path=Path(output_path)
        if fmt=='png':
            data=path.read_bytes()
            density=max(1,round(dpi/0.0254))
            payload=struct.pack('>IIB',density,density,1)
            chunk=struct.pack('>I',9)+b'pHYs'+payload+struct.pack('>I',zlib.crc32(b'pHYs'+payload)&0xffffffff)
            result=bytearray(data[:8]);pos=8
            while pos<len(data):
                length=struct.unpack('>I',data[pos:pos+4])[0]
                kind=data[pos+4:pos+8]
                if kind!=b'pHYs':result.extend(data[pos:pos+12+length])
                if kind==b'IHDR':result.extend(chunk)
                pos+=12+length
            path.write_bytes(result)
        elif fmt in ('jpg','jpeg'):
            data=path.read_bytes()
            if data[2:4]==b'\xff\xe0' and data[6:11]==b'JFIF\x00':
                density=max(1,min(65535,round(dpi)))
                path.write_bytes(data[:13]+b'\x01'+struct.pack('>HH',density,density)+data[18:])
        return elapsed

    def _draw_ops(self):
        from .pdf_renderer import _IndexedImage
        operations=self._ops
        try:
            for op in operations:
                if op[0]=='image':
                    _,x,y,w,h,payload=op
                    if isinstance(payload,_IndexedImage):
                        indices=np.frombuffer(payload.indices,np.uint8).reshape(payload.height,payload.width)
                        palette=np.frombuffer(bytes.fromhex(payload.palette_hex.decode('ascii')),np.uint8).reshape(-1,3)
                        self._paste(x,y,w,h,palette[indices][:,:,::-1])
                    else:
                        self._paste_png(x,y,w,h,payload)
                else:
                    self._ops=[op]
                    super()._draw_ops()
        finally:
            self._ops=operations

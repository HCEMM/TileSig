"""
Native, fast PDF writer for ClusterMapPlotter.

Instead of building a huge SVG string and re-parsing it with svglib (which is
slow for large heatmaps), the `PdfSink` class consumes the exact same SVG
fragments the renderer already emits through ``f.write(...)`` and translates
them into PDF primitives directly.  The heatmap blocks are handed over as raw
PNG bytes via :meth:`PdfSink.write_image` (no base64 round-trip) and embedded
as PDF image XObjects; the colourbar, annotations, dendrograms and text stay
vector.  No reportlab/PIL image decoding is needed, so the PDF path runs at
about the same speed as the SVG path.
"""

import base64
import html
import math
import re
import zlib

import cv2
import numpy as np

_ELEMENT_RE = re.compile(
    r'<(?P<close>/?)(?P<tag>[a-zA-Z][\w-]*)(?P<attrs>[^>]*?)(?P<end>/?)>'
)
_ATTR_RE = re.compile(r'([\w:.-]+)\s*=\s*("[^"]*"|\'[^\']*\')')
_NUMBER = r'([-+]?(?:\d*\.?\d+)(?:[eE][-+]?\d+)?)'
_TRANSLATE_RE = re.compile(r'translate\(\s*'+_NUMBER+r'[\s,]+'+_NUMBER+r'\s*\)')
_ROTATE_RE = re.compile(r'rotate\(\s*'+_NUMBER+r'[\s,]+'+_NUMBER+r'[\s,]+'+_NUMBER+r'\s*\)')
_IMG_ATTRS_RE = re.compile(r'(?<![-\w])(x|y|width|height)\s*=\s*["\']?(-?[\d.]+)')

_FONT_OBJ = {
    'Helvetica': '/Helvetica',
    'Helvetica-Bold': '/Helvetica-Bold',
    'Helvetica-Oblique': '/Helvetica-Oblique',
    'Helvetica-BoldOblique': '/Helvetica-BoldOblique',
    'Courier': '/Courier',
    'Courier-Bold': '/Courier-Bold',
    'Courier-Oblique': '/Courier-Oblique',
    'Courier-BoldOblique': '/Courier-BoldOblique',
    'Times-Roman': '/Times-Roman',
    'Times-Bold': '/Times-Bold',
    'Times-Italic': '/Times-Italic',
    'Times-BoldItalic': '/Times-BoldItalic',
}

_text_width_cache = {}


def _f(x):
    """Compact float -> PDF number bytes (no locale/exponent surprises)."""
    s = '%g' % x
    if 'e' in s or 'E' in s:
        s = '%.3f' % x
    return s.encode('ascii')


def _rgb(c):
    return _f(c[0]) + b' ' + _f(c[1]) + b' ' + _f(c[2])


def _pdf_escape(s):
    """Wrap a string in PDF literal parens, escaping special chars."""
    if not s:
        return b'()'
    s = str(s).encode('latin-1', 'replace').decode('latin-1')
    s = s.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
    return ('(' + s + ')').encode('latin-1')


def _text_width(content, fname, size):
    """Approximate/measured text width in points for anchor adjustments."""
    key = (content, fname, size)
    w = _text_width_cache.get(key)
    if w is not None:
        return w
    try:
        from reportlab.pdfbase.pdfmetrics import stringWidth
        w = stringWidth(content, fname, size)
    except Exception:
        w = len(content) * size * 0.5
    _text_width_cache[key] = w
    return w


class _IndexedImage:
    """A palette (indexed-colour) image payload for a PDF XObject."""

    __slots__ = ('indices', 'palette_hex', 'width', 'height')

    def __init__(self, indices, palette_hex, width, height):
        self.indices = indices
        self.palette_hex = palette_hex
        self.width = width
        self.height = height


class _FontName(str):
    """Legacy font-name string with optional native family metadata."""
    def __new__(cls,name,family=None):
        value=super().__new__(cls,name);value.family=family;return value


class PdfSink:
    """Receives SVG fragments (via ``.write``) and buffers drawing ops for a PDF.

    The object can be passed to any renderer method that expects an ``f``
    file-like sink (e.g. ``_write_heatmap_blocks``, ``_draw_annotations``).
    Call :meth:`finalize` once all elements have been written to produce the
    actual PDF file.
    """

    _NAMED = {
        'white': (1, 1, 1),
        'black': (0, 0, 0),
        'red': (1, 0, 0),
        'gray': (0.5, 0.5, 0.5),
        'grey': (0.5, 0.5, 0.5),
        'blue': (0, 0, 1),
        'green': (0, 1, 0),
        'orange': (1, 0.65, 0),
        'yellow': (1, 1, 0),
    }

    def __init__(self, page_w=0, page_h=0):
        self._ops = []
        self._gattrs = {
            'fill': 'black',
            'stroke': None,
            'stroke-width': None,
            'font-size': None,
            'font-family': None,
            'font-weight': None,
            'font-style': None,
            'text-anchor': None,
            'dominant-baseline': None,
        }
        self._gstack = []
        self._tx = 0
        self._ty = 0
        self._tstack = []
        self._pending_text = None
        self._page_w = float(page_w)
        self._page_h = float(page_h)

    # ── helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _parse_attrs(attr_text):
        d = {}
        for m in _ATTR_RE.finditer(attr_text):
            key = m.group(1)
            val = m.group(2)
            if len(val) >= 2 and val[0] in ('"', "'") and val[-1] == val[0]:
                val = val[1:-1]
            d[key] = val
        return d

    @staticmethod
    def _color(s):
        if s is None:
            return None
        s = str(s).strip().lower()
        if s in ('none', 'transparent', ''):
            return None
        if s in PdfSink._NAMED:
            return PdfSink._NAMED[s]
        if s.startswith('#'):
            if len(s) == 7:
                try:
                    return tuple(int(s[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
                except ValueError:
                    return None
            if len(s) == 4:
                try:
                    return tuple(int(c * 2, 16) / 255.0 for c in s[1:])
                except ValueError:
                    return None
            return None
        m = re.match(r'rgb\(\s*([^)]+)\s*\)', s)
        if m:
            out = []
            for p in m.group(1).split(','):
                p = p.strip()
                try:
                    if p.endswith('%'):
                        out.append(float(p[:-1]) / 100.0)
                    else:
                        v = float(p)
                        out.append(v / 255.0 if v > 1 else v)
                except ValueError:
                    out.append(0.0)
            if len(out) == 3:
                return (out[0], out[1], out[2])
        # Native callback fragments can use any SVG/CSS named color. The small
        # hot-path table above stays intact; resolve other standard names only
        # here so PNG and PDF do not silently drop a valid SVG fill/stroke.
        from matplotlib.colors import CSS4_COLORS
        value = CSS4_COLORS.get(s)
        if value is not None:
            return tuple(int(value[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
        return None

    def _get(self, key):
        return self._gattrs.get(key)

    def _fill_attr(self, attrs, key):
        if attrs.get(key) is not None:
            return attrs[key]
        return self._get(key)

    def _push_attrs(self, attrs):
        self._gstack.append(dict(self._gattrs))
        for k, v in attrs.items():
            if k in self._gattrs:
                self._gattrs[k] = v
        self._tstack.append((self._tx, self._ty))
        tr = attrs.get('transform')
        if tr:
            m = _TRANSLATE_RE.match(tr)
            if m:
                self._tx += float(m.group(1))
                self._ty += float(m.group(2))

    def _pop_attrs(self):
        if self._gstack:
            self._gattrs = self._gstack.pop()
        if self._tstack:
            self._tx, self._ty = self._tstack.pop()

    def _stroke_width(self, attrs):
        sw = self._fill_attr(attrs, 'stroke-width')
        if sw is None:
            return 1.0
        try:
            return float(sw)
        except (TypeError, ValueError):
            return 1.0

    def _stroke_color(self,attrs):
        # SVG width zero means invisible, while PDF width zero is a hairline.
        return self._color(self._fill_attr(attrs,'stroke')) if self._stroke_width(attrs)>0 else None

    def _font_name(self, attrs):
        family = self._fill_attr(attrs, 'font-family') or 'Arial'
        low = family.lower()
        if 'mono' in low or 'courier' in low:
            fname = 'Courier'
        elif 'times' in low or 'serif' in low:
            fname = 'Times-Roman'
        else:
            fname = 'Helvetica'
        weight = str(self._fill_attr(attrs, 'font-weight') or '').lower()
        if weight in ('bold', '700'):
            fname = {
                'Helvetica': 'Helvetica-Bold',
                'Courier': 'Courier-Bold',
                'Times-Roman': 'Times-Bold',
            }[fname]
        if str(self._fill_attr(attrs,'font-style') or '').lower() in ('italic','oblique'):
            fname={'Helvetica':'Helvetica-Oblique','Helvetica-Bold':'Helvetica-BoldOblique','Courier':'Courier-Oblique','Courier-Bold':'Courier-BoldOblique','Times-Roman':'Times-Italic','Times-Bold':'Times-BoldItalic'}[fname]
        return fname

    def _append_op(self, op):
        self._ops.append(op)

    # ── element emitters ────────────────────────────────────────────────

    def _emit_rect(self, attrs):
        x = float(attrs.get('x', 0)) + self._tx
        y = float(attrs.get('y', 0)) + self._ty
        w = attrs.get('width', '0')
        h = attrs.get('height', '0')
        if str(w).strip() == '100%':
            w = self._page_w
        if str(h).strip() == '100%':
            h = self._page_h
        w = float(w)
        h = float(h)
        fill = self._color(self._fill_attr(attrs, 'fill'))
        stroke = self._stroke_color(attrs)
        sw = self._stroke_width(attrs)
        fa = None
        if attrs.get('fill-opacity') is not None:
            try:
                fa = float(attrs['fill-opacity'])
            except (TypeError, ValueError):
                fa = None
        self._append_op(('rect', x, y, w, h, fill, stroke, sw, fa))

    def _emit_line(self, attrs):
        x1 = float(attrs.get('x1', 0)) + self._tx
        y1 = float(attrs.get('y1', 0)) + self._ty
        x2 = float(attrs.get('x2', 0)) + self._tx
        y2 = float(attrs.get('y2', 0)) + self._ty
        stroke = self._stroke_color(attrs)
        sw = self._stroke_width(attrs)
        if stroke is not None:
            self._append_op(('line', x1, y1, x2, y2, stroke, sw))

    def _emit_polyline(self, attrs):
        pts = attrs.get('points', '')
        coords = []
        for pair in pts.split():
            try:
                px, py = pair.split(',')
                coords.append((float(px) + self._tx, float(py) + self._ty))
            except (ValueError, TypeError):
                continue
        if len(coords) < 2:
            return
        stroke = self._stroke_color(attrs)
        sw = self._stroke_width(attrs)
        if stroke is not None:
            segs = []
            for i in range(len(coords) - 1):
                x0, y0 = coords[i]
                x1, y1 = coords[i + 1]
                segs.append((x0, y0, x1, y1))
            self._append_op(('lines', segs, stroke, sw))

    def _emit_circle(self, attrs):
        cx = float(attrs.get('cx', 0)) + self._tx
        cy = float(attrs.get('cy', 0)) + self._ty
        r = float(attrs.get('r', 0))
        fill = self._color(self._fill_attr(attrs, 'fill'))
        stroke=self._stroke_color(attrs)
        sw=self._stroke_width(attrs)
        if r>0 and (fill is not None or stroke is not None):
            self._append_op(('circle', cx, cy, r, fill, stroke, sw))

    def _emit_image_fast(self, fragment):
        """Fast path for a single ``<image .../>`` fragment with a big base64 data URI.

        The general regex parser is O(fragment-size) per element because the
        non-greedy attribute scan probes the whole base64 payload.  Rasterised
        heatmaps emit many MB-sized image fragments, so we parse those with
        dedicated linear helpers instead.  The base64 payload is decoded to raw
        PNG bytes (embedded into the PDF at :meth:`finalize`).
        """
        gt = fragment.find('>')
        body = fragment[:gt] if gt >= 0 else fragment
        vals = {}
        for m in _IMG_ATTRS_RE.finditer(body):
            vals[m.group(1)] = float(m.group(2))
        x = vals.get('x', 0.0) + self._tx
        y = vals.get('y', 0.0) + self._ty
        w = vals.get('width', 0.0)
        h = vals.get('height', 0.0)
        i = body.find('base64,')
        if i < 0:
            return
        start = i + len('base64,')
        end = body.find('"', start)
        if end < 0:
            end = len(body)
        try:
            png = base64.b64decode(body[start:end])
        except Exception:
            return
        if not png:
            return
        self._append_op(('image', x, y, w, h, png))

    def _emit_image(self, attrs):
        x = float(attrs.get('x', 0)) + self._tx
        y = float(attrs.get('y', 0)) + self._ty
        w = float(attrs.get('width', 0))
        h = float(attrs.get('height', 0))
        href = attrs.get('xlink:href') or attrs.get('href')
        if not href or not href.startswith('data:image/'):
            return
        try:
            png = base64.b64decode(href.split(',', 1)[1])
        except Exception:
            return
        if not png:
            return
        self._append_op(('image', x, y, w, h, png))

    def _emit_text(self, attrs, content):
        x = float(attrs.get('x', 0)) + self._tx
        y = float(attrs.get('y', 0)) + self._ty
        size = self._fill_attr(attrs, 'font-size')
        try:
            size = float(size) if size is not None else 12.0
        except (TypeError, ValueError):
            size = 12.0
        fname = self._font_name(attrs)
        # Only explicit text families override the sink's common family.
        if attrs.get('font-family'):
            fname = _FontName(fname,html.unescape(attrs['font-family']))
        rgb = self._color(self._fill_attr(attrs, 'fill'))
        anchor = self._fill_attr(attrs, 'text-anchor') or 'start'
        dbl = self._fill_attr(attrs, 'dominant-baseline')
        rot = None
        tr = attrs.get('transform')
        if tr:
            m = _ROTATE_RE.match(tr)
            if m:
                rot = (float(m.group(1)), float(m.group(2))+self._tx, float(m.group(3))+self._ty)
        content = html.unescape(content) if content else ''
        self._append_op(('text', x, y, content, fname, size, rgb, anchor, dbl, rot))

    # ── public API ──────────────────────────────────────────────────────

    def write_image(self, x, y, w, h, png_bytes):
        """Direct image write used by the rasterised heatmap path (no base64)."""
        if not png_bytes:
            return
        self._append_op(('image', float(x)+self._tx, float(y)+self._ty, float(w), float(h), bytes(png_bytes)))

    def write_indexed_raster(self, x, y, w, h, indices, palette_rgb):
        """Embed a uint8 index array as a PDF ``/Indexed`` image.

        Uses one byte per pixel instead of three and stores the palette once,
        so the heatmap compresses roughly 3x faster and yields a smaller PDF.
        """
        if indices is None:
            return
        arr = np.ascontiguousarray(indices, dtype=np.uint8)
        ah, aw = arr.shape[:2]
        pal = np.ascontiguousarray(palette_rgb, dtype=np.uint8).reshape(-1, 3)
        if pal.shape[0] < 256:
            pal = np.vstack([pal, np.zeros((256 - pal.shape[0], 3), np.uint8)])
        palette_hex = pal[:256].tobytes().hex().encode('ascii')
        self._append_op(('image', float(x)+self._tx, float(y)+self._ty, float(w), float(h),
                          _IndexedImage(arr.tobytes(), palette_hex, aw, ah)))

    def write(self, fragment):
        if not fragment:
            return
        stripped = fragment.lstrip()
        if stripped.startswith('<image'):
            self._emit_image_fast(fragment)
            return
        text_parts = []
        last_end = 0
        for m in _ELEMENT_RE.finditer(fragment):
            gap = fragment[last_end:m.start()]
            last_end = m.end()
            is_close = m.group('close') == '/'
            tag = m.group('tag')
            attrs = self._parse_attrs(m.group('attrs'))

            if self._pending_text is not None:
                text_parts.append(gap)

            if is_close:
                if self._pending_text is not None and tag == 'text':
                    self._emit_text(self._pending_text, ''.join(text_parts))
                    self._pending_text = None
                    text_parts = []
                elif tag == 'g':
                    self._pop_attrs()
                continue

            if tag == 'text':
                self._pending_text = attrs
                text_parts = []
            elif tag == 'g':
                self._push_attrs(attrs)
            elif tag == 'svg':
                try:
                    self._page_w = float(attrs.get('width', self._page_w))
                    self._page_h = float(attrs.get('height', self._page_h))
                except (TypeError, ValueError):
                    pass
            elif tag == 'rect':
                self._emit_rect(attrs)
            elif tag == 'line':
                self._emit_line(attrs)
            elif tag == 'polyline':
                self._emit_polyline(attrs)
            elif tag == 'polygon':
                coords=[]
                for pair in attrs.get('points','').split():
                    px,py=map(float,pair.split(','))
                    coords.append((px+self._tx,py+self._ty))
                if len(coords)>=3:
                    fill=self._color(self._fill_attr(attrs,'fill'))
                    stroke=self._stroke_color(attrs)
                    alpha=attrs.get('fill-opacity')
                    if fill is not None or stroke is not None:self._append_op(('polygon',coords,fill,stroke,self._stroke_width(attrs),None if alpha is None else float(alpha)))
            elif tag == 'circle':
                self._emit_circle(attrs)
            elif tag == 'image':
                self._emit_image(attrs)

    # ── raw PDF writer ──────────────────────────────────────────────────

    @staticmethod
    def _png_to_rgb(png_bytes):
        """Decode PNG bytes to (rgb_bytes, width, height)."""
        arr = cv2.imdecode(np.frombuffer(png_bytes, np.uint8), cv2.IMREAD_COLOR)
        if arr is None:
            return b'\x00\x00\x00', 1, 1
        h, w = arr.shape[:2]
        rgb = cv2.cvtColor(arr, cv2.COLOR_BGR2RGB)
        return rgb.tobytes(), w, h

    def finalize(self, output_path, full_w, full_h):
        """Create the PDF file at ``output_path`` sized ``full_w`` x ``full_h``."""
        W = float(full_w)
        H = float(full_h)

        # ---- scan resources used by the ops ----
        fonts = []
        font_idx = {}
        alphas = [1.0]
        alpha_idx = {1.0: 0}
        images = []
        img_idx = {}
        for op in self._ops:
            if op[0] == 'text':
                fn = op[4]
                if fn not in font_idx:
                    font_idx[fn] = len(fonts)
                    fonts.append(fn)
            elif op[0] == 'rect':
                fa = op[8]
                if fa is not None and fa not in alpha_idx:
                    alpha_idx[fa] = len(alphas)
                    alphas.append(fa)
            elif op[0] == 'image':
                img_idx[id(op)] = len(images)
                images.append(op)

        # ---- build content stream ----
        buf = []
        cur_alpha = 0

        def set_alpha(i):
            nonlocal cur_alpha
            if i != cur_alpha:
                buf.append(b'/GS%d gs\n' % i)
                cur_alpha = i

        for op in self._ops:
            kind = op[0]
            if kind == 'polygon':
                _,points,fill,stroke,sw,alpha=op
                if fill is not None:buf.append(_rgb(fill)+b' rg ')
                if stroke is not None:buf.append(_rgb(stroke)+b' RG '+_f(sw)+b' w ')
                buf.append(_f(points[0][0])+b' '+_f(H-points[0][1])+b' m ')
                for px,py in points[1:]:buf.append(_f(px)+b' '+_f(H-py)+b' l ')
                buf.append(b'h '+(b'B' if fill is not None and stroke is not None else b'f' if fill is not None else b'S')+b'\n')
                continue
            if kind == 'rect':
                _, x, y, w, h, fill, stroke, sw, fa = op
                yp = H - (y + h)
                if fa is not None:
                    set_alpha(alpha_idx[fa])
                do_fill = fill is not None
                do_stroke = stroke is not None
                if do_fill:
                    buf.append(_rgb(fill) + b' rg ')
                if do_stroke:
                    buf.append(_rgb(stroke) + b' RG ')
                    buf.append(_f(sw) + b' w ')
                buf.append(_f(x) + b' ' + _f(yp) + b' ' + _f(w) + b' ' + _f(h) + b' re ')
                if do_fill and do_stroke:
                    buf.append(b'B\n')
                elif do_fill:
                    buf.append(b'f\n')
                else:
                    buf.append(b'S\n')
                if fa is not None:
                    set_alpha(0)
            elif kind == 'line':
                _, x1, y1, x2, y2, stroke, sw = op
                if stroke is not None:
                    buf.append(_rgb(stroke) + b' RG ')
                    buf.append(_f(sw) + b' w ')
                    buf.append(_f(x1) + b' ' + _f(H - y1) + b' m ')
                    buf.append(_f(x2) + b' ' + _f(H - y2) + b' l S\n')
            elif kind == 'lines':
                _, segs, stroke, sw = op
                if stroke is not None:
                    buf.append(_rgb(stroke) + b' RG ')
                    buf.append(_f(sw) + b' w ')
                    x0, y0, _, _ = segs[0]
                    buf.append(_f(x0) + b' ' + _f(H - y0) + b' m ')
                    for (px, py, qx, qy) in segs:
                        buf.append(_f(qx) + b' ' + _f(H - qy) + b' l ')
                    buf.append(b'S\n')
            elif kind == 'circle':
                _, cx, cy, r, fill, stroke, sw = op
                if fill is not None or stroke is not None:
                    if fill is not None:buf.append(_rgb(fill) + b' rg ')
                    if stroke is not None:buf.append(_rgb(stroke)+b' RG '+_f(sw)+b' w ')
                    cy = H - cy
                    k = r * 0.5522847498
                    buf.append(_f(cx + r) + b' ' + _f(cy) + b' m ')
                    buf.append(_f(cx + r) + b' ' + _f(cy + k) + b' ' + _f(cx + k) + b' ' + _f(cy + r) + b' ' + _f(cx) + b' ' + _f(cy + r) + b' c ')
                    buf.append(_f(cx - k) + b' ' + _f(cy + r) + b' ' + _f(cx - r) + b' ' + _f(cy + k) + b' ' + _f(cx - r) + b' ' + _f(cy) + b' c ')
                    buf.append(_f(cx - r) + b' ' + _f(cy - k) + b' ' + _f(cx - k) + b' ' + _f(cy - r) + b' ' + _f(cx) + b' ' + _f(cy - r) + b' c ')
                    buf.append(_f(cx + k) + b' ' + _f(cy - r) + b' ' + _f(cx + r) + b' ' + _f(cy - k) + b' ' + _f(cx + r) + b' ' + _f(cy) + b' c h '+(b'B' if fill is not None and stroke is not None else b'f' if fill is not None else b'S')+b'\n')
            elif kind == 'image':
                _, x, y, w, h, png = op
                idx = img_idx[id(op)]
                yp = H - (y + h)
                buf.append(b'q ' + _f(w) + b' 0 0 ' + _f(h) + b' ' + _f(x) + b' ' + _f(yp) + b' cm /Im%d Do Q\n' % (idx + 1))
            elif kind == 'text':
                _, x, y, content, fname, size, rgb, anchor, dbl, rot = op
                if not content:
                    continue
                fidx = font_idx[fname] + 1
                if rgb is not None:
                    buf.append(_rgb(rgb) + b' rg ')
                else:
                    buf.append(b'0 0 0 rg ')
                off = 0.0
                if dbl:
                    d = str(dbl).lower()
                    if 'middle' in d:
                        off = 0.35 * size
                    elif 'hanging' in d:
                        off = 0.8 * size
                    elif 'after' in d:
                        off = 0.2 * size
                wpx = _text_width(content, fname, size)
                if anchor == 'end':
                    dx = -wpx
                elif anchor == 'middle':
                    dx = -wpx / 2.0
                else:
                    dx = 0.0
                esc = _pdf_escape(content)
                if rot:
                    angle, rcx, rcy = rot
                    rad = math.radians(angle)
                    ca = math.cos(rad)
                    sa = math.sin(rad)
                    a = ca
                    b = -sa
                    c = sa
                    d = ca
                    e = rcx + ca * dx - sa * off
                    f = H - rcy - sa * dx - ca * off
                    buf.append(b'BT /F%d %s Tf %s %s %s %s %s %s Tm %s Tj ET\n' % (
                        fidx, _f(size), _f(a), _f(b), _f(c), _f(d), _f(e), _f(f), esc))
                else:
                    yp = H - (y + off)
                    buf.append(b'BT /F%d %s Tf %s %s Td %s Tj ET\n' % (
                        fidx, _f(size), _f(x + dx), _f(yp), esc))

        content_bytes = b''.join(buf)
        content_z = zlib.compress(content_bytes, 6)

        # ---- assemble the PDF document ----
        n_fonts = len(fonts)
        n_imgs = len(images)
        n_gs = len(alphas)
        img_start = 4 + n_fonts
        gs_start = img_start + n_imgs
        n_objects = 4 + n_fonts + n_imgs + n_gs

        font_res = b' '.join(
            b'/F%d %d 0 R' % (i + 1, 5 + i) for i in range(n_fonts))
        img_res = b' '.join(
            b'/Im%d %d 0 R' % (i + 1, img_start + i + 1) for i in range(n_imgs))
        gs_res = b' '.join(
            b'/GS%d %d 0 R' % (i, gs_start + i + 1) for i in range(n_gs))

        resources = b'<< '
        if font_res:
            resources += b'/Font << ' + font_res + b' >> '
        if img_res:
            resources += b'/XObject << ' + img_res + b' >> '
        if gs_res:
            resources += b'/ExtGState << ' + gs_res + b' >> '
        resources += b'>>'

        objs = []
        objs.append(b'<< /Type /Catalog /Pages 2 0 R >>')
        objs.append(b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>')
        objs.append(b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %s %s] /Resources %s /Contents 4 0 R >>' % (_f(W), _f(H), resources))
        objs.append(b'<< /Length %d /Filter /FlateDecode >>\nstream\n%s\nendstream' % (len(content_z), content_z))
        for fn in fonts:
            objs.append(b'<< /Type /Font /Subtype /Type1 /BaseFont %s /Encoding /WinAnsiEncoding >>' % _FONT_OBJ[fn].encode('ascii'))
        for op in images:
            _, x, y, w, h, payload = op
            if isinstance(payload, _IndexedImage):
                data = zlib.compress(payload.indices, 6)
                cs = b'[/Indexed /DeviceRGB 255 <' + payload.palette_hex + b'>]'
                objs.append(
                    b'<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace %s '
                    b'/BitsPerComponent 8 /Filter /FlateDecode /Length %d >>\nstream\n%s\nendstream'
                    % (payload.width, payload.height, cs, len(data), data))
                continue
            rgb, pw, ph = self._png_to_rgb(payload)
            data = zlib.compress(rgb, 6)
            objs.append(
                b'<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB '
                b'/BitsPerComponent 8 /Filter /FlateDecode /Length %d >>\nstream\n%s\nendstream'
                % (pw, ph, len(data), data))
        for a in alphas:
            objs.append(b'<< /Type /ExtGState /ca %s >>' % _f(a))

        out = [b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n']
        offsets = []
        for i, obj in enumerate(objs):
            offsets.append(sum(len(p) for p in out))
            out.append(b'%d 0 obj\n' % (i + 1))
            out.append(obj)
            out.append(b'\nendobj\n')
        xref_pos = sum(len(p) for p in out)
        out.append(b'xref\n0 %d\n' % (n_objects + 1))
        out.append(b'0000000000 65535 f \n')
        for off in offsets:
            out.append(b'%010d 00000 n \n' % off)
        out.append(b'trailer\n<< /Size %d /Root 1 0 R >>\n' % (n_objects + 1))
        out.append(b'startxref\n%d\n%%%%EOF\n' % xref_pos)

        with open(output_path, 'wb') as fh:
            fh.write(b''.join(out))

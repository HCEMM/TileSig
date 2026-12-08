"""Native diagnostic panels against independent raster reference captures.

These utilities never start R or replace the heatmap engine. Capture a reference
in the original system separately; supply its image and (optionally) displayed
IDs/values. A diagnostic with only an image makes no numerical parity claim.
"""
import json
from pathlib import Path
from xml.sax.saxutils import escape
import cv2
import numpy as np
from .api import Heatmap, _save_ops, _ops_svg, _vector_file_writer
from .compatibility import pheatmap


class HeatmapComparison:
    """Independent reference + native plot, with inspectable comparison results.

    ``reference_data`` keys: source (provenance string), rows, columns and values
    in the reference's *display order*. ID comparison is exact; values compare
    positionally with rtol/atol. Missing evidence is None, never inferred True.
    Both panels retain their own size; no resampling/image error threshold is
    used to declare equivalence. PNG/SVG/PDF use the existing native sinks.
    """
    def __init__(self,heatmap,reference,*,kind,reference_data=None,rtol=1e-5,atol=1e-7):
        if reference is None:raise ValueError('reference image is required; capture it independently in the original system')
        path=Path(reference)
        try:self._reference_bytes=path.read_bytes()
        except OSError as exc:raise ValueError(f'cannot decode reference image: {path}') from exc
        self._reference=cv2.imdecode(np.frombuffer(self._reference_bytes,np.uint8),cv2.IMREAD_COLOR)
        if self._reference is None:raise ValueError(f'cannot decode reference image: {path}')
        # Normalize an independently decoded image to PNG for SVG/PDF embedding.
        ok,encoded=cv2.imencode('.png',self._reference)
        if not ok:raise ValueError('cannot encode reference image')
        self._reference_bytes=encoded.tobytes()
        if not np.isfinite([rtol,atol]).all() or min(rtol,atol)<0:raise ValueError('rtol/atol must be finite nonnegative')
        self.heatmap=heatmap;self.kind=kind
        heatmap._compute_clustering()
        reference_data=dict(reference_data or {})
        unknown=set(reference_data)-{'source','rows','columns','values'}
        if unknown:raise ValueError('unknown reference metadata: '+', '.join(sorted(unknown)))
        rows=list(map(str,heatmap.row_names));columns=list(map(str,heatmap.col_names))
        actual=np.asarray(heatmap._matrix_sorted)
        report={'kind':kind,'reference_path':str(path),'reference_source':str(reference_data.get('source','user-supplied image; provenance not verified')),
                'reference_image_shape':list(self._reference.shape[:2]),'native_rows':rows,'native_columns':columns,
                'native_shape':list(actual.shape),'rows_equal':None,'columns_equal':None,'values_equal':None,
                'max_value_abs_error':None,'rtol':float(rtol),'atol':float(atol),'full_R_parity':False,
                'note':'Independent image comparison; supplied provenance is not authenticated. No pixel-perfect or full R semantics claim.'}
        for key,native in [('rows',rows),('columns',columns)]:
            if key in reference_data:report[key+'_equal']=list(map(str,reference_data[key]))==native
        if 'values' in reference_data:
            expected=np.asarray(reference_data['values'],dtype=float)
            report['values_equal']=bool(expected.shape==actual.shape and np.allclose(expected,actual,rtol=rtol,atol=atol,equal_nan=True))
            if expected.shape==actual.shape:
                finite=np.isfinite(actual)&np.isfinite(expected)
                report['max_value_abs_error']=float(np.max(np.abs(actual[finite]-expected[finite]))) if finite.any() else None
        self.report=report

    def _scene(self,*,writer=None):
        from .appearance import compute_layout,draw_body
        from .pdf_renderer import PdfSink
        if self.heatmap.style!='complexheatmap':raise ValueError('comparison panels require the native complexheatmap style')
        layout=compute_layout(self.heatmap)
        if layout is None:raise ValueError('comparison needs nonempty native input')
        h,w=self._reference.shape[:2];gap=20;header=32
        width=int(np.ceil(w+gap+layout['full_w']));height=int(np.ceil(header+max(h,layout['full_h'])))
        if width*height>self.heatmap.max_canvas_pixels or max(width,height)>self.heatmap.max_canvas_dimension:raise ValueError('comparison canvas exceeds pixel budget; reduce reference size or heatmap DPI')
        def draw_scene(sink):
            sink.write(f'<rect x="0" y="0" width="{width}" height="{height}" fill="white"/>')
            sink.write('<text x="4" y="22" font-size="16">Independent reference</text>')
            sink.write(f'<text x="{w+gap+4}" y="22" font-size="16">Native {escape(self.kind)}</text>')
            sink.write_image(0,header,w,h,self._reference_bytes)
            sink.write(f'<g transform="translate({w+gap},{header})">')
            draw_body(self.heatmap,sink,layout)
            sink.write('</g>')

        sink=PdfSink()
        if writer is None:
            draw_scene(sink)
        else:
            p=self.heatmap
            writer(width,height,p.dpi,p._appearance.font_family,draw_scene)
        return sink,width,height

    def save(self,path,fmt=None):
        """Export the labeled side-by-side panel through native PNG/SVG/PDF sinks."""
        p=self.heatmap
        fmt=(fmt or Path(path).suffix.lstrip('.') or 'svg').lower()
        if fmt in ('pdf','svg') and (p.rasterized is False or getattr(p,'_dot_heatmap',False)):
            self._scene(writer=_vector_file_writer(fmt,path))
            return
        sink,w,h=self._scene()
        _save_ops(sink,w,h,p.dpi,p._appearance.font_family,path,fmt)

    def save_report(self,path):
        """Save numerical/order comparisons separately from the visual panel."""
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(self.report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

    def _repr_svg_(self):
        sink,w,h=self._scene();p=self.heatmap
        return _ops_svg(sink,w,h,p.dpi,p._appearance.font_family)


def _legacy_heatmap(matrix,kwargs):
    """Map common stats/gplots controls; all other options are native Heatmap controls."""
    kwargs=dict(kwargs)
    scale=kwargs.pop('scale',None)
    # The explicit scale contract is shared with the native pheatmap wrapper.
    if scale not in (None,'none','row','column'):raise ValueError('scale must be none, row or column')
    aliases={'Rowv':'cluster_rows','Colv':'cluster_cols','labRow':'labels_row','labCol':'labels_col',
             'col':'color','main':'main'}
    translated={}
    for old,new in aliases.items():
        if old in kwargs:
            if new in kwargs and old!=new:raise TypeError(f'{old} and {new} both supplied')
            translated[new]=kwargs.pop(old)
    for old,new in [('cexRow','fontsize_row'),('cexCol','fontsize_col')]:
        if old in kwargs:translated[new]=12*float(kwargs.pop(old))
    return pheatmap(matrix,scale=scale,**translated,**kwargs)


def compare_heatmap(matrix,*,reference=None,reference_data=None,output_path=None,rtol=1e-5,atol=1e-7,**kwargs):
    """Compare a native stats-style translation to an independent reference image.

    Common explicit Rowv/Colv, scale, col, labRow/labCol, cexRow/cexCol, main
    controls are translated. Remaining kwargs are validated native Heatmap
    options. R closures/expressions/device settings are not interpreted.
    """
    if reference is None:raise ValueError('reference image is required')
    result=HeatmapComparison(_legacy_heatmap(matrix,kwargs),reference,kind='heatmap',reference_data=reference_data,rtol=rtol,atol=atol)
    if output_path is not None:result.save(output_path)
    return result


def compare_heatmap2(matrix,*,reference=None,reference_data=None,output_path=None,rtol=1e-5,atol=1e-7,**kwargs):
    """gplots-style comparison; same explicit common controls as compare_heatmap.

    R trace/density/add.expr/layout/device semantics are outside this Python
    diagnostic. Supply an original heatmap.2 image; the native side keeps the
    project's own renderer and numerical defaults. Explicitly select scale and
    clustering when comparing to a system with different defaults.
    """
    if reference is None:raise ValueError('reference image is required')
    result=HeatmapComparison(_legacy_heatmap(matrix,kwargs),reference,kind='heatmap.2',reference_data=reference_data,rtol=rtol,atol=atol)
    if output_path is not None:result.save(output_path)
    return result


def compare_pheatmap(matrix,*,reference=None,reference_data=None,output_path=None,rtol=1e-5,atol=1e-7,**kwargs):
    """Compare the real native pheatmap wrapper to an independent raster capture."""
    if reference is None:raise ValueError('reference image is required')
    result=HeatmapComparison(pheatmap(matrix,**kwargs),reference,kind='pheatmap',reference_data=reference_data,rtol=rtol,atol=atol)
    if output_path is not None:result.save(output_path)
    return result


__all__=['HeatmapComparison','compare_heatmap','compare_heatmap2','compare_pheatmap']

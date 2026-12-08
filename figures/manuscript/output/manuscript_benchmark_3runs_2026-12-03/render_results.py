"""Update only values and plot marks in the supplied manuscript artwork.

Final mode requires 126 actual observations: 18 synthetic, 12 export and
12 RNA settings, each measured in three fresh processes. Layout rehearsal
uses the archived single observations without inventing replication.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.util
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape as xml_escape
from zipfile import ZipFile

import numpy as np
from openpyxl import load_workbook  # Typed read-only verification; never authoring.
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARTWORK = HERE / "source_artwork"
BACKUP = HERE / 'source_backup'
PACKAGES = ('TileSig', 'PyComplexHeatmap', 'R ComplexHeatmap')
SIZES = (10, 100, 1000, 2500, 5000, 10000)
RNA_SIZES = (2400, 10000, 50000, 71752)
COLORS = {'TileSig':'#377eb8','PyComplexHeatmap':'#e41a1c','R ComplexHeatmap':'#4daf4a'}
SVG = 'http://www.w3.org/2000/svg'
NS = {'s':SVG}
ET.register_namespace('', SVG)
ET.register_namespace('inkscape','http://www.inkscape.org/namespaces/inkscape')
ET.register_namespace('sodipodi','http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd')
FILES = ('PDF/04_Table_1_Benchmark.pdf','SVG/04_Table_1_Benchmark.svg',
         'PDF/07_Figure_S3_Benchmarks.pdf','SVG/07_Figure_S3_Benchmarks.svg',
         'PDF/08_Table_S1_PDF_SVG_export.pdf','SVG/08_Table_S1_PDF_SVG_export.svg',
         'TileSig_Benchmark_Tables.xlsx')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')


def distribution(values):
    values = np.asarray(list(values), dtype=float)
    if not values.size or not np.isfinite(values).all():
        raise ValueError('A distribution requires finite observed values')
    a,b,c,d,e = np.quantile(values,[0,.25,.5,.75,1],method='linear')
    return dict(n=len(values),min=float(a),q1=float(b),median=float(c),q3=float(d),max=float(e))


def summarize_group(rows, expected=3):
    if len(rows) != expected or {r['repeat'] for r in rows} != set(range(1,expected+1)):
        raise ValueError(f'Expected unique repeats 1..{expected}; found {[r["repeat"] for r in rows]}')
    if not all(r['status'] in ('complete','guard_stop') for r in rows):
        raise ValueError('Failed/incomplete observations cannot enter a final summary')
    completed = [r for r in rows if r['status']=='complete']
    result = dict(attempted=len(rows),completed=len(completed))
    for metric in ('time_s','rss_gib','file_mib','ward_s'):
        eligible = rows if metric=='rss_gib' else completed
        values = [r[metric] for r in eligible if r.get(metric) is not None]
        result[metric] = distribution(values) if values else None
    return result


def key(row):
    return (row['family'],row['package'],int(row['size']),row['format'],row['body'])


def expected_keys():
    return ({('synthetic',p,n,'PNG','full_input') for p in PACKAGES for n in SIZES}
            | {('rna',p,n,'PNG','full_input') for p in PACKAGES for n in RNA_SIZES}
            | {('export',p,10000,f,b) for p in PACKAGES for f in ('PDF','SVG') for b in ('BlockMean','Full vector')})


def normalize_summary(payload, expected=3):
    rows = payload['runs'] if isinstance(payload,dict) else payload
    groups = {}
    for row in rows:
        groups.setdefault(key(row),[]).append(row)
        if row['status']=='guard_stop' and (row.get('time_s') is not None or row.get('file_mib') is not None):
            raise ValueError('Guard stops must not contain completed time/file-size metrics')
    if set(groups)!=expected_keys():
        raise ValueError(f'Setting mismatch: missing={expected_keys()-set(groups)}, extra={set(groups)-expected_keys()}')
    result={k:summarize_group(v,expected) for k,v in groups.items()}
    if expected==3 and any(0<g['completed']<3 for g in result.values()):
        raise ValueError('Mixed completion in a three-attempt setting needs explicit censoring review before final artwork')
    return result


def text_value(element):
    return ''.join(element.itertext()).strip()


def matrix(element):
    raw=element.get('transform','matrix(1,0,0,1,0,0)')
    if not raw.startswith('matrix('):
        raise ValueError(f'Expected local matrix, got {raw}')
    return list(map(float,re.findall(r'[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?',raw)))


def replace_text(element, value, *, bold=None, dx=0.,dy=0.,right=False):
    child=next((e for e in element if e.tag.endswith('tspan')),element)
    old=text_value(element)
    style=child.get('style',element.get('style',''))
    size_match=re.search(r'font-size:([\d.]+)',style)
    size=float(size_match.group(1)) if size_match else 10.
    is_bold=bool(re.search(r'font-weight:(?:bold|700)',style))
    mat=matrix(element) if element.get('transform','').startswith('matrix(') else None
    if right and mat:
        old_width=pdfmetrics.stringWidth(old,'Arial-Bold' if is_bold else 'Arial',size)*mat[0]
        new_width=pdfmetrics.stringWidth(value,'Arial-Bold' if bold else 'Arial',size)*mat[0]
        dx += old_width-new_width
    if mat and (dx or dy):
        mat[4]+=dx;mat[5]+=dy
        element.set('transform','matrix('+','.join(f'{v:.8g}' for v in mat)+')')
    for sub in list(child):child.remove(sub)
    child.text=value
    child.attrib.pop('dx',None)
    if bold is not None:
        if re.search(r'font-weight:[^;]+',style):
            style=re.sub(r'font-weight:[^;]+','font-weight:bold' if bold else 'font-weight:normal',style)
        else:style+=';font-weight:'+('bold' if bold else 'normal')
        child.set('style',style)


def workbook_snapshot(path):
    wb=load_workbook(path,data_only=False)
    result={}
    for s in wb:
        result[s.title]=dict(dimensions=[s.max_row,s.max_column],merges=[str(v) for v in s.merged_cells.ranges],
            columns={k:dict(width=v.width,hidden=v.hidden,min=v.min,max=v.max) for k,v in s.column_dimensions.items()},
            rows={str(k):dict(height=v.height,hidden=v.hidden) for k,v in s.row_dimensions.items()},
            margins=dict(left=s.page_margins.left,right=s.page_margins.right,top=s.page_margins.top,bottom=s.page_margins.bottom),
            cells={c.coordinate:dict(value=c.value,type=c.data_type,font=dict(name=c.font.name,size=c.font.sz,bold=c.font.bold),
                   number_format=c.number_format,style_id=c.style_id) for row in s for c in row if c.value is not None})
    return result


def snapshot(artwork_dir: Path):
    BACKUP.mkdir(exist_ok=True)
    manifest={}
    for relative in FILES:
        src=artwork_dir/relative;dst=BACKUP/relative
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.exists() and sha(dst)!=sha(src):
            raise ValueError(f'Source artwork changed since snapshot: {src}')
        if not dst.exists():shutil.copy2(src,dst)
        manifest[relative]=dict(sha256=sha(dst),bytes=dst.stat().st_size)
    schema=dict(files=manifest,workbook=workbook_snapshot(BACKUP/'TileSig_Benchmark_Tables.xlsx'),svg={})
    for relative in FILES:
        if relative.endswith('.svg'):
            root=ET.parse(BACKUP/relative).getroot()
            schema['svg'][relative]=dict(root_attributes=root.attrib,text=[dict(id=e.get('id'),text=text_value(e),attributes=e.attrib)
                for e in root.iter() if e.tag.endswith('text')],groups={e.get('id'):e.attrib for e in root.iter() if e.tag.endswith('g') and e.get('transform')})
    save_json(HERE/'schema_snapshot.json',schema)
    return schema


def archived_runs():
    sys.path.insert(0,str(ROOT/'output/manuscript_figure_3_benchmark_2026-11-27'))
    import guide_benchmark_data as old
    rows=[]
    for r in old.load_synthetic().to_dict('records'):
        rows.append(dict(family='synthetic',package=r['package'],size=int(r['side']),format='PNG',body='full_input',repeat=1,
                         status='complete',time_s=r['loaded_to_png_s'],rss_gib=r['rss_gib'],file_mib=r['png_mib'],ward_s=None))
    for r in old.load_exports().to_dict('records'):
        good=r['completed']>0
        rows.append(dict(family='export',package=r['package'],size=10000,format=r['format'],body='Full vector' if r['body']=='Full vector' else 'BlockMean',repeat=1,
                         status='complete' if good else 'guard_stop',time_s=r['export_s'] if good else None,rss_gib=r['rss_gib'],
                         file_mib=r['file_mib'] if good else None,ward_s=None))
    fetal=old.load_fetal()[0]
    for r in fetal[fetal.engine.isin(['native_tiled','pycomplex','r'])].to_dict('records'):
        rows.append(dict(family='rna',package=r['package'],size=int(r['columns']),format='PNG',body='full_input',repeat=1,
                         status='complete',time_s=r['loaded_to_png_s'],rss_gib=r['rss_gib'],file_mib=r['png_mib'],ward_s=r['ward_and_reorder_s']))
    return rows


def val(summary,family,package,size,metric,fmt='PNG',body='full_input'):
    return summary[(family,package,size,fmt,body)][metric]


def table_rows(summary,supplement=False):
    specs=([('export',10000,'PDF','BlockMean',m,2) for m in ['time_s','rss_gib','file_mib']]
         + [('export',10000,'SVG','BlockMean',m,2) for m in ['time_s','rss_gib','file_mib']]
         + [('export',10000,f,'Full vector','time_s',2) for f in ['PDF','SVG']]) if supplement else (
           [('synthetic',10000,'PNG','full_input','time_s',3),('synthetic',10000,'PNG','full_input','rss_gib',2),
            ('synthetic',10000,'PNG','full_input','file_mib',2),('rna',71752,'PNG','full_input','time_s',2),
            ('rna',71752,'PNG','full_input','rss_gib',2)])
    rows=[]
    for family,size,fmt,body,metric,precision in specs:
        values=[val(summary,family,p,size,metric,fmt,body) for p in PACKAGES]
        nums=[v['median'] if v else None for v in values]
        best=min(v for v in nums if v is not None)
        cells=[]
        for i,v in enumerate(nums):
            text='Stopped†' if v is None else f'{v:.{precision}f}'
            if i and v is not None:text+=' ('+format(v/nums[0],'.2g')+'×)'
            cells.append(dict(value=v,text=text,bold=v==best,fold=None if i==0 or v is None else v/nums[0]))
        rows.append(dict(family=family,size=size,format=fmt,body=body,metric=metric,precision=precision,cells=cells))
    return rows


REPLACE_NOTES = {
 '10,000 × 10,000 · full input · one run per package':'10,000 × 10,000 · full input · medians of 3 runs',
 'Fetal lung RNA uses one run per package, including computing and applying within-split Ward order.':'Fetal lung RNA: medians of 3 completed runs, including computing and applying within-split Ward order.',
 'PDF/SVG: one run per setting, except TileSig full vector (three: median time, highest RSS).':'Three attempts per setting. Completed values are medians; RAM is the median of per-run peaks.',
 'PDF and SVG used one run per setting. TileSig full-vector results use three runs, with median time and highest RSS.':'Three attempts per setting. Completed values are medians; RAM is the median of per-run peaks.',
 'Six square float32 normal matrices. One seed and one run per size and package.':'Six square float32 normal matrices; one seed; three runs per size/package.',
 'Y-axes are logarithmic. Peak RSS is sampled during the PNG rendering phase.':'Log y. Boxes: median/IQR; whiskers: min–max (n = 3). Peak RSS sampled during rendering.',
 'Y-axes are logarithmic. Each point is one completed run.':'Log y-axes. Boxes: median/IQR; whiskers: min–max (n = 3).',
 'Crosses show RSS at the 55 GB full-vector guard, which also counted the temporary output.':'Boxes: median/IQR; whiskers: min–max (3 attempts). Crosses: observed RSS at the 55 GB guard.',
}


def notes(root):
    for e in root.iter():
        if e.tag.endswith('text') and text_value(e) in REPLACE_NOTES:
            replace_text(e,REPLACE_NOTES[text_value(e)])


def watermark(root):
    width=float(root.get('viewBox','0 0 '+root.get('width')+' '+root.get('height')).split()[2])
    e=ET.SubElement(root,'{'+SVG+'}text',dict(x=str(width/2),y='52',style='font-family:Arial;font-size:12px;font-weight:bold;fill:#b32025;text-anchor:middle'))
    e.text='LAYOUT REHEARSAL — ARCHIVED SINGLE RUNS — NOT NEW MEASUREMENTS'


def update_table(summary,supplement,outdir,layout=False):
    name='08_Table_S1_PDF_SVG_export' if supplement else '04_Table_1_Benchmark'
    root=ET.parse(BACKUP/'SVG'/f'{name}.svg').getroot()
    targets=[e for e in root.iter() if e.tag.endswith('text') and re.fullmatch(r'(?:[\d,.]+(?: \([\d.e+]+×\))?|Stopped†)',text_value(e))]
    rows=table_rows(summary,supplement)
    assert len(targets)==3*len(rows),(name,len(targets))
    for e,cell in zip(targets,(c for r in rows for c in r['cells'])):
        replace_text(e,cell['text'],bold=cell['bold'],right=True)
    notes(root)
    if layout:watermark(root)
    write_svg(root,outdir/(name+'.svg'))
    return rows


def write_svg(root,path):
    path.parent.mkdir(parents=True,exist_ok=True)
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)


def box(parent,center,stats,mapper,color,orientation='vertical'):
    """Linear-quantile IQR box; whiskers reach actual minimum and maximum."""
    lo,q1,med,q3,hi=[mapper(stats[k]) for k in ['min','q1','median','q3','max']]
    x,y=center;w=2.2
    g=ET.SubElement(parent,'{'+SVG+'}g',{'class':'three-run-boxplot','data-n':str(stats['n'])})
    common={'stroke':color,'stroke-width':'0.85','fill':'none'}
    if orientation=='vertical':
        line=lambda xa,ya,xb,yb:ET.SubElement(g,'{'+SVG+'}line',dict(x1=str(xa),y1=str(ya),x2=str(xb),y2=str(yb),**common))
        line(x,lo,x,hi);line(x-w*.65,lo,x+w*.65,lo);line(x-w*.65,hi,x+w*.65,hi)
        ET.SubElement(g,'{'+SVG+'}rect',dict(x=str(x-w),y=str(min(q1,q3)),width=str(2*w),height=str(abs(q3-q1)),fill='white',stroke=color,**{'stroke-width':'0.85'}))
        line(x-w,med,x+w,med)
    else:
        line=lambda xa,ya,xb,yb:ET.SubElement(g,'{'+SVG+'}line',dict(x1=str(xa),y1=str(ya),x2=str(xb),y2=str(yb),**common))
        line(lo,y,hi,y);line(lo,y-w*.65,lo,y+w*.65);line(hi,y-w*.65,hi,y+w*.65)
        ET.SubElement(g,'{'+SVG+'}rect',dict(x=str(min(q1,q3)),y=str(y-w),width=str(abs(q3-q1)),height=str(2*w),fill='white',stroke=color,**{'stroke-width':'0.85'}))
        line(med,y-w,med,y+w)
    return g


def fitted_map(values,coordinates,log=True):
    x=np.log10(values) if log else np.asarray(values)
    a,b=np.polyfit(x,np.asarray(coordinates),1)
    if np.max(np.abs(a*x+b-coordinates))>.035:
        raise ValueError('Template plot coordinate calibration failed')
    return lambda v:float(a*(math.log10(v) if log else v)+b)


def update_scaling(root,summary,old,prefix,family,sizes,metrics):
    panel=next(e for e in root.iter() if e.get('id')==prefix+'-g1')
    parents={c:p for p in panel.iter() for c in p}
    markers=[e for e in panel.iter() if e.tag.endswith('path') and parents[e] is not panel
             and any('fill:'+c in e.get('style','').lower() for c in COLORS.values())]
    assert len(markers)==len(sizes)*9,(prefix,len(markers))
    all_text=[e for e in panel.iter() if e.tag.endswith('text')]
    numerical_labels=[e for e in all_text if re.fullmatch(r'\d[\d,.]*',text_value(e)) and text_value(e) not in ['0','0.01','0.1','1','10','100','1000','2,400','10,000','50,000','71,752']]
    # Labels in the source are the three series maxima for each metric.
    assert len(numerical_labels)==9,(prefix,[text_value(e) for e in numerical_labels])
    for mi,metric in enumerate(metrics):
        chunk=markers[mi*3*len(sizes):(mi+1)*3*len(sizes)]
        oldvals=[];oldys=[]
        for pi,p in enumerate(PACKAGES):
            for n,m in zip(sizes,chunk[pi*len(sizes):(pi+1)*len(sizes)]):
                oldvals.append(val(old,family,p,n,metric)['median']);oldys.append(matrix(m)[5])
        mapping=fitted_map(oldvals,oldys)
        for pi,p in enumerate(PACKAGES):
            group=chunk[pi*len(sizes):(pi+1)*len(sizes)]
            xs=[matrix(m)[4] for m in group]
            old_values=[val(old,family,p,n,metric)['median'] for n in sizes]
            new_stats=[val(summary,family,p,n,metric) for n in sizes]
            old_peak=int(np.argmax(old_values));new_peak=int(np.argmax([s['median'] for s in new_stats]))
            label=numerical_labels[mi*3+pi]
            replace_text(label,f'{new_stats[new_peak]["median"]:.{3 if metric in ("time_s","file_mib") else 2}f}',
                         dx=xs[new_peak]-xs[old_peak],dy=mapping(new_stats[new_peak]['median'])-matrix(group[old_peak])[5])
            for m,x,stats in zip(group,xs,new_stats):
                par=parents[m];par.remove(m);box(par,(x,0),stats,mapping,COLORS[p])
            # Identify the corresponding source line by its first x coordinate.
            lines=[e for e in panel if e.tag.endswith('path') and 'fill:none;' in e.get('style','')
                   and 'stroke:'+COLORS[p] in e.get('style','').lower() and 'stroke-width:1.35' in e.get('style','')]
            line=next(e for e in lines if abs(float(re.findall(r'[-+]?\d*\.?\d+',e.get('d'))[0])*4/3-xs[0])<.05)
            tr=matrix(line)
            line.set('d','M '+' L '.join(f'{(x-tr[4])/tr[0]:.7f},{(mapping(s["median"])-tr[5])/tr[3]:.7f}' for x,s in zip(xs,new_stats)))


def update_exports(root,summary,old):
    panel=next(e for e in root.iter() if e.get('id')=='s3b-g1')
    # Match the completed-export legend to the requested boxplot marks.
    # Keep the original symbol centre, transform and adjacent legend text.
    legend=next(e for e in panel if e.get('id')=='s3b-path166')
    glyph=ET.SubElement(panel,'{'+SVG+'}g',{
        'id':'s3b-completed-boxplot-legend','class':'boxplot-legend',
        'transform':legend.get('transform')})
    x,y=31.638661,368.23045
    style={'stroke':'#545454','stroke-width':'0.85','fill':'none'}
    def legend_line(x1,y1,x2,y2):
        ET.SubElement(glyph,'{'+SVG+'}line',dict(x1=str(x1),y1=str(y1),x2=str(x2),y2=str(y2),**style))
    legend_line(x-4,y,x+4,y)
    legend_line(x-4,y-1.3,x-4,y+1.3)
    legend_line(x+4,y-1.3,x+4,y+1.3)
    ET.SubElement(glyph,'{'+SVG+'}rect',dict(x=str(x-2),y=str(y-1.8),width='4',height='3.6',
        fill='white',stroke='#545454',**{'stroke-width':'0.85'}))
    legend_line(x,y-1.8,x,y+1.8)
    panel.remove(legend)
    # The current Inkscape SVG includes two manually placed duplicate IDs;
    # match each observation geometrically rather than assuming old numbering.
    markers=[e for e in panel if e.tag.endswith('path') and any('fill:'+c in e.get('style','').lower() for c in COLORS.values())]
    def center(e):
        nums=list(map(float,re.findall(r'[-+]?(?:\d*\.\d+|\d+)(?:e[-+]?\d+)?',e.get('d'))))
        x,y=nums[:2]
        cross=' c ' not in e.get('d')
        if cross:x+=2.7;y+=2.7
        else:y+=2.7 # Circles begin at their bottom edge in source PDF coordinates.
        if e.get('transform'):
            a,b,c,d,tx,ty=matrix(e);x,y=a*x+c*y+tx,b*x+d*y+ty
        else:
            # Untransformed edited circles begin at their top edge.
            y-=6.3
        return x,y
    # Calibrate x directly from the documented, unchanged axis domains.
    for fi,fmt in enumerate(('PDF','SVG')):
        row_y=[597.16535-(322.34216-fi*156.73052-j*16.81694)*4/3 for j in range(6)]
        for mi,metric in enumerate(('time_s','rss_gib','file_mib')):
            lo,hi=((.55,1550),(0,56),(1.5,7400))[mi]
            left=(182.46615+mi*141.67368)*4/3;right=left+101.92351*4/3
            mapping=(lambda v,l=left,r=right,a=lo,b=hi:l+(math.log10(v)-math.log10(a))/(math.log10(b)-math.log10(a))*(r-l)) if mi!=1 else (lambda v,l=left,r=right:v/56*(r-l)+l)
            for j in range(6):
                p=PACKAGES[j%3];body='BlockMean' if j<3 else 'Full vector'
                before=val(old,'export',p,10000,metric,fmt,body)
                after=val(summary,'export',p,10000,metric,fmt,body)
                if before is None:
                    if after is not None:raise ValueError('Export completion changed; review template missing-value policy')
                    continue
                target=(mapping(before['median']),row_y[j])
                matches=sorted(((math.hypot(center(e)[0]-target[0],center(e)[1]-target[1]),e) for e in markers),key=lambda q:q[0])
                distance,e=matches[0]
                if distance>5:raise ValueError(f'Cannot match export mark {fmt}/{metric}/{p}/{body}: distance={distance}')
                markers.remove(e);panel.remove(e)
                box(panel,(0,row_y[j]),after,mapping,COLORS[p],orientation='horizontal')
                if summary[('export',p,10000,fmt,body)]['completed']==0:
                    x=mapping(after['median']);y=row_y[j]
                    ET.SubElement(panel,'{'+SVG+'}path',dict(d=f'M {x-2.5},{y-2.5} L {x+2.5},{y+2.5} M {x-2.5},{y+2.5} L {x+2.5},{y-2.5}',
                        stroke=COLORS[p],fill='none',**{'stroke-width':'1.4'}))
                # Value labels: nearest to the old mark, avoiding tick labels.
                candidates=[]
                for label in panel:
                    if not label.tag.endswith('text') or not re.fullmatch(r'\d[\d,.]*',text_value(label)):continue
                    if not label.get('transform','').startswith('matrix('):continue
                    mat=matrix(label)
                    if abs(mat[5]-target[1])<7 and abs(mat[4]-target[0])<80:candidates.append((abs(mat[4]-target[0]),label))
                if not candidates:raise ValueError(f'Missing export value label {fmt}/{metric}/{j}')
                label=min(candidates,key=lambda v:v[0])[1]
                replace_text(label,f'{after["median"]:,.2f}',dx=mapping(after['median'])-target[0])
    if markers:
        raise ValueError(f'Unmatched original export marks remain: {[m.get("id") for m in markers]}')


def update_s3(summary,old,outdir,layout=False):
    root=ET.parse(BACKUP/'SVG/07_Figure_S3_Benchmarks.svg').getroot()
    update_scaling(root,summary,old,'s3a','synthetic',SIZES,('time_s','rss_gib','file_mib'))
    update_scaling(root,summary,old,'s3c','rna',RNA_SIZES,('time_s','ward_s','rss_gib'))
    update_exports(root,summary,old)
    notes(root)
    if layout:watermark(root)
    write_svg(root,outdir/'07_Figure_S3_Benchmarks.svg')


def fold_number_format(ratio):
    """Match SVG's two-significant-digit value without rounding the formula.

    E-0 omits a positive exponent's plus sign and leading zero, keeping the
    scientific display inside the supplied narrow fold-ratio columns.
    """
    label=format(ratio,'.2g')
    if 'e' in label.lower():
        return '"("0.0E-0"×)"'
    decimals=len(label.partition('.')[2]) if '.' in label else 0
    return '"("0'+('.'+'0'*decimals if decimals else '')+'"×)"'


def workbook_patch(rows_main,rows_supp):
    patches={'Table 1':{},'Table S1':{}}
    for sheet,rows,positions in [('Table 1',rows_main,[8,9,10,12,13]),('Table S1',rows_supp,list(range(8,16)))]:
        cells=patches[sheet]
        for row,number in zip(rows,positions):
            for col,cell in zip(['D','E','G'],row['cells']):
                cells[col+str(number)]=dict(value=cell['value'] if cell['value'] is not None else 'Stopped†',bold=cell['bold'],number_format='0.'+'0'*row['precision'])
            for col,numcol,cell in zip(['F','H'],['E','G'],row['cells'][1:]):
                if cell['fold'] is None:cells[col+str(number)]={'value':None}
                else:
                    cells[col+str(number)]=dict(formula=f'={numcol}{number}/D{number}',cached=cell['fold'],
                                              number_format=fold_number_format(cell['fold']))
    baseline=workbook_snapshot(BACKUP/'TileSig_Benchmark_Tables.xlsx')
    for sheet,info in baseline.items():
        for cell,record in info['cells'].items():
            if isinstance(record['value'],str) and record['value'] in REPLACE_NOTES:
                patches[sheet][cell]={'value':REPLACE_NOTES[record['value']]}
    return {'sheets':patches}


def export_pdf(svg,pdf):
    """Use installed librsvg/Cairo directly; no snap wrapper or new dependency."""
    class Rectangle(ctypes.Structure):
        _fields_=[('x',ctypes.c_double),('y',ctypes.c_double),('width',ctypes.c_double),('height',ctypes.c_double)]
    rsvg=ctypes.CDLL(ctypes.util.find_library('rsvg-2'))
    cairo=ctypes.CDLL(ctypes.util.find_library('cairo'))
    gobject=ctypes.CDLL(ctypes.util.find_library('gobject-2.0'))
    ptr=ctypes.c_void_p;double=ctypes.c_double
    rsvg.rsvg_handle_new_from_file.argtypes=[ctypes.c_char_p,ctypes.POINTER(ptr)];rsvg.rsvg_handle_new_from_file.restype=ptr
    rsvg.rsvg_handle_get_intrinsic_size_in_pixels.argtypes=[ptr,ctypes.POINTER(double),ctypes.POINTER(double)]
    rsvg.rsvg_handle_render_document.argtypes=[ptr,ptr,ctypes.POINTER(Rectangle),ctypes.POINTER(ptr)]
    cairo.cairo_pdf_surface_create.argtypes=[ctypes.c_char_p,double,double];cairo.cairo_pdf_surface_create.restype=ptr
    cairo.cairo_create.argtypes=[ptr];cairo.cairo_create.restype=ptr
    cairo.cairo_scale.argtypes=[ptr,double,double]
    for name in ['cairo_destroy','cairo_surface_finish','cairo_surface_destroy']:
        getattr(cairo,name).argtypes=[ptr]
    gobject.g_object_unref.argtypes=[ptr]
    error=ptr();handle=rsvg.rsvg_handle_new_from_file(str(svg).encode(),ctypes.byref(error))
    if not handle:raise RuntimeError('librsvg could not open SVG')
    width,height=double(),double()
    if not rsvg.rsvg_handle_get_intrinsic_size_in_pixels(handle,ctypes.byref(width),ctypes.byref(height)):
        raise RuntimeError('SVG has no intrinsic pixel size')
    # The supplied PDFs have a slightly larger, rounded MediaBox than the
    # SVG's physical dimensions. Preserve that canvas without rescaling the
    # SVG elements: the extra fractional point stays at the bottom/right.
    from pypdf import PdfReader
    page_box=PdfReader(BACKUP/'PDF'/pdf.name).pages[0].mediabox
    page_width,page_height=float(page_box.width),float(page_box.height)
    surface=cairo.cairo_pdf_surface_create(str(pdf).encode(),page_width,page_height)
    context=cairo.cairo_create(surface);cairo.cairo_scale(context,.75,.75)
    viewport=Rectangle(0,0,width.value,height.value)
    okay=rsvg.rsvg_handle_render_document(handle,context,ctypes.byref(viewport),ctypes.byref(error))
    cairo.cairo_destroy(context);cairo.cairo_surface_finish(surface);cairo.cairo_surface_destroy(surface)
    gobject.g_object_unref(handle)
    if not okay:raise RuntimeError('librsvg failed to render PDF')


def preserved_workbook(patch,destination):
    """Narrow OOXML edit after Artifact Tool's no-op roundtrip altered layout.

    All original ZIP members survive byte-for-byte except the two cell-data
    worksheet parts and styles.xml when a changed value needs a new number
    format or minimum-value emphasis. Row/column definitions and margins are
    preserved verbatim within those worksheet parts.
    """
    source=BACKUP/'TileSig_Benchmark_Tables.xlsx'
    with ZipFile(source) as archive:parts={name:archive.read(name) for name in archive.namelist()};infos=archive.infolist()
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    style=parts['xl/styles.xml'].decode()
    fonts_block=re.search(r'<fonts\b[^>]*>(.*?)</fonts>',style,re.S)
    fonts=re.findall(r'<font(?:\s[^>]*)?>.*?</font>',fonts_block.group(1),re.S)
    xfs_block=re.search(r'<cellXfs\b[^>]*>(.*?)</cellXfs>',style,re.S)
    xfs=re.findall(r'<xf\b[^>]*(?:/>|>.*?</xf>)',xfs_block.group(1),re.S)
    number_formats={}
    for e in ET.fromstring(style).findall('s:numFmts/s:numFmt',ns):number_formats[e.get('formatCode')]=int(e.get('numFmtId'))
    new_formats=[];new_xfs=[];new_fonts=[]
    def format_id(code):
        if code not in number_formats:
            value=max([163,*number_formats.values()])+1
            number_formats[code]=value;new_formats.append(f'<numFmt numFmtId="{value}" formatCode="{xml_escape(code, {chr(34):"&quot;"})}"/>')
        return number_formats[code]
    def style_id(original,change):
        xf=xfs[original]
        if 'number_format' in change:
            value=format_id(change['number_format'])
            xf=re.sub(r'numFmtId="\d+"',f'numFmtId="{value}"',xf)
            if 'applyNumberFormat=' in xf:xf=re.sub(r'applyNumberFormat="[^"]*"','applyNumberFormat="1"',xf)
            else:xf=xf.replace('<xf ','<xf applyNumberFormat="1" ',1)
        if 'bold' in change:
            old=int(re.search(r'fontId="(\d+)"',xf).group(1));font=fonts[old]
            font=re.sub(r'<b(?:\s[^>]*)?/>|<b(?:\s[^>]*)?>.*?</b>','',font,flags=re.S)
            if change['bold']:font=font.replace('</font>','<b/></font>')
            if font not in fonts:fonts.append(font);new_fonts.append(font)
            xf=re.sub(r'fontId="\d+"',f'fontId="{fonts.index(font)}"',xf)
        if xf in xfs:return xfs.index(xf)
        xfs.append(xf);new_xfs.append(xf);return len(xfs)-1
    for si,(sheet,cells) in enumerate(patch['sheets'].items(),1):
        name=f'xl/worksheets/sheet{si}.xml';xml=parts[name].decode()
        for address,change in cells.items():
            pattern=rf'<c\b(?=[^>]*\br="{address}")[^>]*(?:/>|>.*?</c>)'
            matched=re.search(pattern,xml,re.S)
            if not matched:raise ValueError(f'Original workbook cell missing: {sheet}!{address}')
            opening=re.match(r'<c\b[^>]*>',matched.group()).group() if not matched.group().endswith('/>') else matched.group()[:-2]+'>'
            old_style=re.search(r'\bs="(\d+)"',opening);style_number=style_id(int(old_style.group(1)) if old_style else 0,change)
            opening=re.sub(r'\s+t="[^"]*"','',opening)
            opening=re.sub(r'\s+s="[^"]*"','',opening).replace('>',f' s="{style_number}">')
            if 'formula' in change:
                content='<f>'+xml_escape(change['formula'].removeprefix('='))+'</f><v>'+repr(change['cached'])+'</v>'
            elif change['value'] is None:content=''
            elif isinstance(change['value'],(int,float)):content='<v>'+repr(change['value'])+'</v>'
            else:
                opening=opening[:-1]+' t="inlineStr">';content='<is><t>'+xml_escape(change['value'])+'</t></is>'
            updated=opening+content+'</c>'
            xml=xml[:matched.start()]+updated+xml[matched.end():]
        parts[name]=xml.encode()
    def append_block(xml,tag,new,count):
        if not new:return xml
        pattern=rf'<{tag}\b[^>]*>(.*?)</{tag}>'
        match=re.search(pattern,xml,re.S)
        if not match:
            return xml.replace('<fonts ',f'<{tag} count="{count}">'+''.join(new)+f'</{tag}><fonts ',1)
        opening=match.group().partition('>')[0]+'>'
        opening=re.sub(r'count="\d+"',f'count="{count}"',opening)
        return xml[:match.start()]+opening+match.group(1)+''.join(new)+f'</{tag}>'+xml[match.end():]
    style=append_block(style,'numFmts',new_formats,len(number_formats))
    style=append_block(style,'fonts',new_fonts,len(fonts))
    style=append_block(style,'cellXfs',new_xfs,len(xfs))
    parts['xl/styles.xml']=style.encode()
    with ZipFile(destination,'w') as archive:
        for info in infos:archive.writestr(info,parts[info.filename])
    before=workbook_snapshot(source);after=workbook_snapshot(destination)
    for sheet in before:
        for item in ['dimensions','merges','columns','rows','margins']:
            if before[sheet][item]!=after[sheet][item]:raise ValueError(f'Workbook layout changed: {sheet}/{item}')
    with ZipFile(source) as a,ZipFile(destination) as b:
        changed=[n for n in a.namelist() if a.read(n)!=b.read(n)]
    save_json(destination.with_suffix('.preservation.json'),{'changed_parts':changed,'layout_preserved':True,'sheets':list(after),
              'reason':'Artifact Tool no-op roundtrip changed column widths, row dimensions and page margins; narrow OOXML preserves supplied template.'})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',action='store_true')
    parser.add_argument("--artwork-dir", type=Path, default=ARTWORK,
                        help="directory containing the original SVG, PDF and workbook templates")
    parser.add_argument('--layout-test',action='store_true')
    parser.add_argument('--input',type=Path,default=HERE/'data/all_runs.json')
    args=parser.parse_args()
    for name,file in [('Arial','Arial.ttf'),('Arial-Bold','Arial_Bold.ttf')]:
        pdfmetrics.registerFont(TTFont(name,'/usr/share/fonts/truetype/msttcorefonts/'+file))
    snapshot(args.artwork_dir.expanduser())
    if args.snapshot:return
    old=normalize_summary(archived_runs(),expected=1)
    summary=old if args.layout_test else normalize_summary(json.loads(args.input.read_text()))
    outdir=HERE/('layout_test' if args.layout_test else 'final')
    outdir.mkdir(exist_ok=True)
    a=update_table(summary,False,outdir,args.layout_test);b=update_table(summary,True,outdir,args.layout_test)
    update_s3(summary,old,outdir,args.layout_test)
    patch=workbook_patch(a,b)
    if args.layout_test:
        for sheet in patch['sheets']:
            patch['sheets'][sheet]['B2']={'value':'LAYOUT ONLY: archived single observations, not new measurements'}
    save_json(outdir/'workbook_patch.json',patch)
    workbook_name='LAYOUT_ONLY_archived_single_runs.xlsx' if args.layout_test else 'TileSig_Benchmark_Tables_3runs.xlsx'
    preserved_workbook(patch,outdir/workbook_name)
    save_json(outdir/'summary.json',{'layout_only':args.layout_test,'settings':[dict(key=list(k),**v) for k,v in summary.items()]})
    for svg in outdir.glob('*.svg'):
        export_pdf(svg,svg.with_suffix('.pdf'))
    print(json.dumps({'status':'layout-only rehearsal' if args.layout_test else 'rendered actual measurements','output':str(outdir)}))


if __name__=='__main__':main()

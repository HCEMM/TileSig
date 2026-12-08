"""Analysis of saved evidence only; reporting never launches workers."""
import argparse
from collections import Counter,defaultdict
import csv
import html
import json
from pathlib import Path

import numpy as np

from benchmarks.synthetic.data import canonical_engine,expand,identity

LABELS={'tilesig':'TileSig','pycomplexheatmap':'PyComplexHeatmap','r_complexheatmap':'R ComplexHeatmap'}
COLORS={'tilesig':'#e41a1c','pycomplexheatmap':'#377eb8','r_complexheatmap':'#4daf4a'}
MARKERS={'tilesig':'o','pycomplexheatmap':'s','r_complexheatmap':'^'}
STYLES={'tilesig':'-','pycomplexheatmap':'--','r_complexheatmap':':'}
METRICS=['loaded_to_png_s','render_png_s','read_to_png_s','clustering_s','sampled_tree_rss_lifetime_mib','sampled_tree_rss_measured_mib','png_bytes']
TIME_LABELS={
    'loaded_to_png_s':'From loaded data to PNG (s)',
    'render_png_s':'Draw to PNG (s)',
    'read_to_png_s':'Read to PNG (s)',
    'clustering_s':'Clustering (s)',
}
CASE_FIELDS=['shape','family','requested_dtype','mode','feature_level','annotation_count','body_px','task','parameters']


def time_metric(mode, has_loaded_time):
    if mode == 'clustering_only':
        return 'clustering_s'
    if has_loaded_time:
        return 'loaded_to_png_s'
    return 'read_to_png_s' if mode == 'read_to_png' else 'render_png_s'


def csv_write(path,rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for row in rows:w.writerow({k:json.dumps(v,sort_keys=True) if isinstance(v,(dict,list)) else v for k,v in row.items()})


def summarize(records):
    cases={};groups=defaultdict(list)
    for row in records:
        fields={k:row.get(k) for k in CASE_FIELDS}
        previous=cases.setdefault(row['case_id'],fields)
        if previous!=fields:raise ValueError('case_id refers to incompatible tasks')
        groups[(row['case_id'],canonical_engine(row['engine']))].append(row)
    out=[]
    for (case,engine),rows in groups.items():
        first=rows[0];counts=Counter(r['status'] for r in rows)
        successes=[r for r in rows if r['status']=='success']
        attempted=sum(r.get('attempted',r['status'] not in ('not_attempted','unsupported','preflight_rejected','missing_dependency','missing_input')) for r in rows)
        r={k:first.get(k) for k in ['case_id','profile']+CASE_FIELDS}
        r.update(engine=engine,planned_n=len(rows),attempted_n=attempted,success_n=len(successes),
                 success_rate=len(successes)/len(rows),dataset_n=len({x['dataset_seed'] for x in successes}),
                 planned_seed_n=len({x['dataset_seed'] for x in rows}),planned_repeat_ids=sorted({x['repeat_id'] for x in rows}),
                 status_counts=dict(counts))
        for metric in METRICS:
            x=np.array([v[metric] for v in successes if v.get(metric) is not None],dtype=float)
            r[metric+'_n']=len(x)
            for stat,v in zip(['median','q1','q3','min','max'],[np.median(x),*np.percentile(x,[25,75]),x.min(),x.max()] if len(x) else [None]*5):r[metric+'_'+stat]=float(v) if v is not None else None
        out.append(r)
    return out


def cluster_interval(rows,seed,draws=2000):
    groups=defaultdict(list)
    for row in rows:groups[row['dataset_seed']].append(row['ratio'])
    if len(groups)<3:return None,None
    groups=list(groups.values());rng=np.random.default_rng(seed)
    medians=[np.median(np.concatenate([groups[j] for j in rng.integers(0,len(groups),len(groups))])) for _ in range(draws)]
    return tuple(float(v) for v in np.percentile(medians,[2.5,97.5]))


def paired_speedups(records,seed=7301):
    loaded_cases = {row['case_id'] for row in records
                    if row['status'] == 'success' and row.get('loaded_to_png_s') is not None}
    pairs=defaultdict(dict)
    for row in records:
        if row['status']!='success':continue
        metric = time_metric(row['mode'], row['case_id'] in loaded_cases)
        if not row.get(metric) or row[metric]<=0:continue
        key=(row['case_id'],row['input_id'],row['dataset_seed'],row['repeat_id'])
        engine = canonical_engine(row['engine'])
        if engine in pairs[key]:raise ValueError('duplicate engine in paired observation')
        pairs[key][engine]=row
    groups=defaultdict(list)
    for key,rows in pairs.items():
        native=rows.get('tilesig')
        if native is None:continue
        metric = time_metric(native['mode'], native['case_id'] in loaded_cases)
        for ref,row in rows.items():
            if ref=='tilesig':continue
            groups[(key[0],ref,metric)].append(dict(dataset_seed=key[2],ratio=row[metric]/native[metric],reference_s=row[metric],tilesig_s=native[metric]))
    result=[]
    for (case,ref,metric),values in groups.items():
        low,high=cluster_interval(values,seed)
        result.append(dict(case_id=case,reference=ref,timing_metric=metric,pair_n=len(values),dataset_n=len({v['dataset_seed'] for v in values}),
             median_paired_ratio=float(np.median([v['ratio'] for v in values])),
             ratio_of_paired_medians=float(np.median([v['reference_s'] for v in values])/np.median([v['tilesig_s'] for v in values])),
             ci95_low=low,ci95_high=high,bootstrap_seed=seed,bootstrap_draws=2000,
             interval_note='95% percentile bootstrap; resample dataset-seed clusters, retain technical repeats' if low is not None else 'unavailable: fewer than 3 independent dataset seeds',
             direction='reference time / TileSig time; >1 favours TileSig'))
    return result


def facet_key(row):
    return identity({k:row.get(k) for k in ['profile','family','requested_dtype','mode','feature_level','annotation_count','body_px','task','parameters']})[:12]


def plots(summary,speedups,dest,smoke,profile='smoke', *, font_family='DejaVu Sans',
          sample_interval_s=None, median_only=False):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({'font.family':font_family,'font.size':10,'axes.titlesize':12,'axes.labelsize':10,
                         'xtick.labelsize':9,'ytick.labelsize':9,'legend.fontsize':9,'svg.fonttype':'none',
                         'pdf.fonttype':42,
                         'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.6,'savefig.facecolor':'white'})
    dest.mkdir(parents=True,exist_ok=True);groups=defaultdict(list)
    for row in summary:groups[facet_key(row)].append(row)
    artifacts=[];spec=[]
    for facet,rows in groups.items():
        metric = time_metric(rows[0]['mode'], any(row.get('loaded_to_png_s_n') for row in rows))
        time_label = TIME_LABELS[metric]
        fixed_order_series = profile == 'requested_sizes' and rows[0]['task'] == 'full_input'
        if fixed_order_series and metric == 'render_png_s':
            # The frozen fixed-order workflow has no pre-render transform.
            time_label = TIME_LABELS['loaded_to_png_s']
        memory_metric = 'sampled_tree_rss_measured_mib' if fixed_order_series else 'sampled_tree_rss_lifetime_mib'
        memory_label = 'Sampled peak RSS (MiB)' if fixed_order_series else 'Sampled lifetime tree RSS (MiB)'
        memory_median = memory_metric + '_median'
        heading=f"{rows[0]['family']} · {rows[0]['task']} · {rows[0]['feature_level']} · {rows[0]['requested_dtype']}"
        note='One dataset seed, one repeat per size; no inferential intervals' if smoke else 'Median and IQR over successful runs; failures retained in the status table'
        title_prefix=('Technical smoke: ' if profile=='smoke' else 'Preliminary size series: ') if smoke else ''
        if median_only:
            note = f"Median of {rows[0]['planned_n']} fresh runs per size and package."
        handles=[Line2D([],[],color=COLORS[e],marker=MARKERS[e],linestyle=STYLES[e],label=LABELS[e]) for e in LABELS]
        def save(fig,stem,title,caption=None):
            if fixed_order_series and 'memory' in stem:
                interval = f' every {1000 * sample_interval_s:g} ms' if sample_interval_s else ''
                rss_note = f'Process-tree RSS sampled{interval} during PNG work.'
                caption = f'{note} {rss_note}' if median_only else f'One seed and repeat per size. {rss_note}'
            fig.suptitle(title_prefix+title,x=.18,ha='left',y=.99,fontsize=13)
            fig.text(.18,.935,heading,fontsize=9,color='#555555')
            fig.legend(handles=handles,loc='lower left',bbox_to_anchor=(.165,.025),ncol=3,frameon=False)
            fig.text(.18,.012,caption or note,fontsize=8,color='#555555')
            fig.subplots_adjust(left=.18,right=.97,bottom=.24,top=.85,wspace=.35,hspace=.6)
            for ax in fig.axes:ax.grid(axis='y',which='major',color='#e8e8e5',linewidth=.5);ax.set_axisbelow(True)
            for fmt in ['png','svg','pdf']:fig.savefig(dest/f'{facet}_{stem}.{fmt}',dpi=200)
            # Private QA render (not copied into the website).
            from PIL import Image
            with Image.open(dest/f'{facet}_{stem}.png') as im:im.convert('L').save(dest/f'{facet}_{stem}_qa_gray.png')
            artifacts.append(dict(stem=f'{facet}_{stem}',title=title,facet=facet))
            spec.append(dict(stem=f'{facet}_{stem}',source='benchmark_summary.csv',claim=title,visual_form=stem,
                width_inches=fig.get_figwidth(),height_inches=fig.get_figheight(),palette=COLORS,
                series_order=list(LABELS),axis_scale='linear',uncertainty=caption or note,formats=['png','svg','pdf']))
            plt.close(fig)
        def curve(ax,field,ylabel):
            for engine in LABELS:
                values=sorted([r for r in rows if r['engine']==engine],key=lambda r:(int(np.prod(r['shape'])),r['shape']))
                # A failed measurement breaks the line. Never interpolate through it.
                xs=[int(np.prod(r['shape'])) for r in values]
                ys=[r.get(field+'_median') if r.get(field+'_median') is not None and r[field+'_median']>0 else np.nan for r in values]
                unique=len(xs)==len(set(xs))
                ax.plot(xs,ys,color=COLORS[engine],marker=MARKERS[engine],linestyle=STYLES[engine] if unique else 'None',label=LABELS[engine],markersize=5,linewidth=1.4)
                for r,x,y in zip(values,xs,ys):
                    if np.isfinite(y) and not median_only:
                        q1,q3=r.get(field+'_q1'),r.get(field+'_q3')
                        if q1 is not None and q3 is not None:ax.vlines(x,max(q1,np.finfo(float).tiny),q3,color=COLORS[engine],linewidth=1)
            ax.set_xscale('linear');ax.set_yscale('linear');ax.set_xlim(left=0);ax.set_ylim(bottom=0)
            ax.set_xlabel('Input matrix elements');ax.set_ylabel(ylabel)
        fields=[(metric,time_label,'time_scaling','Time versus input size'),
                (memory_metric,memory_label,'memory_scaling','Memory versus input size'),
                ('png_bytes','PNG bytes','file_scaling','PNG size versus input size')]
        for field,ylabel,stem,title in fields:
            if not any(r.get(field+'_median') is not None for r in rows):continue
            fig,ax=plt.subplots(figsize=(8,5));curve(ax,field,ylabel);save(fig,stem,title)
        # Separate horizontal dot plots facilitate exact category comparisons.
        shapes=sorted({tuple(r['shape']) for r in rows},key=lambda s:(s[0]*s[1],s))
        for field,ylabel,stem,title in fields[:2]:
            fig,ax=plt.subplots(figsize=(8,max(4.8,len(shapes)*.3+2)))
            for ei,engine in enumerate(LABELS):
                for r in rows:
                    if r['engine']!=engine or r.get(field+'_median') is None:continue
                    value=r[field+'_median'];y=shapes.index(tuple(r['shape']))+(ei-1)*.16
                    ax.scatter(value,y,color=COLORS[engine],marker=MARKERS[engine],s=30)
                    if not median_only:
                        ax.hlines(y,r[field+'_q1'],r[field+'_q3'],color=COLORS[engine],linewidth=1)
            axis_label = ylabel if field == metric else ylabel + ' · lower is better'
            ax.set_yticks(range(len(shapes)),[' × '.join(f'{n:,}' for n in shape) for shape in shapes]);ax.set_xlabel(axis_label);ax.set_xscale('linear');ax.set_xlim(left=0);ax.invert_yaxis()
            save(fig,stem.replace('scaling','dots'),title.replace('versus input size','by matrix shape'))
        fig,axes=plt.subplots(1,2,figsize=(10,5));curve(axes[0],metric,time_label);curve(axes[1],memory_metric,memory_label);save(fig,'time_memory_panels','Time and memory across matrix sizes')
        fig,ax=plt.subplots(figsize=(8,5))
        min_cells=min(int(np.prod(r['shape'])) for r in rows)
        max_cells=max(int(np.prod(r['shape'])) for r in rows)
        for engine in LABELS:
            values=[r for r in rows if r['engine']==engine and r.get(metric+'_median') and r.get(memory_median)]
            for r in values:
                area=28+88*(int(np.prod(r['shape']))-min_cells)/max(1,max_cells-min_cells)
                ax.scatter(r[metric+'_median'],r[memory_median],s=area,color=COLORS[engine],marker=MARKERS[engine],alpha=.9)
            if values:
                r=max(values,key=lambda r:np.prod(r['shape']))
                ax.annotate(' × '.join(str(v) for v in r['shape']),(r[metric+'_median'],r[memory_median]),xytext=(5,12),textcoords='offset points',fontsize=8)
        ax.set_xscale('linear');ax.set_yscale('linear');ax.margins(.25);ax.set_xlim(left=0);ax.set_ylim(bottom=0)
        ax.set_xlabel(time_label);ax.set_ylabel(memory_label)
        ax.text(.02,.98,'Point area increases linearly with input matrix elements',transform=ax.transAxes,va='top',fontsize=8)
        save(fig,'time_memory_size','Time, memory and input size')
        fig,ax=plt.subplots(figsize=(8,5))
        for ei,engine in enumerate(LABELS):
            values=sorted([r for r in rows if r['engine']==engine],key=lambda r:np.prod(r['shape']))
            ax.plot([r['success_rate']*100 for r in values],[shapes.index(tuple(r['shape']))+(ei-1)*.16 for r in values],linestyle='None',marker=MARKERS[engine],color=COLORS[engine],markersize=6)
        ax.set_xlim(-4,104);ax.set_xticks([0,25,50,75,100]);ax.set_yticks(range(len(shapes)),[' × '.join(f'{v:,}' for v in s) for s in shapes]);ax.invert_yaxis();ax.set_xlabel('Successful / planned runs (%)')
        save(fig,'success','Completion under configured limits')
        paired=[r for r in speedups if r['case_id'] in {x['case_id'] for x in rows}]
        if paired:
            fig,ax=plt.subplots(figsize=(8,5));lookup={r['case_id']:r for r in rows}
            for ei,engine in enumerate(['pycomplexheatmap','r_complexheatmap']):
                for r in paired:
                    if r['reference']!=engine:continue
                    y=shapes.index(tuple(lookup[r['case_id']]['shape']))+(ei-.5)*.18
                    ax.scatter(r['median_paired_ratio'],y,color=COLORS[engine],marker=MARKERS[engine],s=35)
                    if r['ci95_low'] is not None:ax.hlines(y,r['ci95_low'],r['ci95_high'],color=COLORS[engine])
            ax.axvline(1,color='#666666',linewidth=.8);ax.set_xscale('linear');ax.set_xlim(left=0);ax.set_yticks(range(len(shapes)),[' × '.join(str(v) for v in s) for s in shapes]);ax.invert_yaxis()
            ax.set_xlabel('Reference / TileSig time · >1 favours TileSig')
            ratio_note = ('Median of ratios across the matched runs; one shared dataset seed.' if median_only else
                          (None if smoke else 'Median of paired ratios; 95% bootstrap of dataset-seed clusters when ≥3 seeds'))
            save(fig,'paired_speedup','Paired runtime ratios',ratio_note)
    (dest/'visual_spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    return artifacts


def format_value(x,unit):
    if x is None:return '—'
    return f'{x:.3f}' if unit=='s' else f'{x:.1f}'


def html_table(summary, *, profile=None):
    rows=[]
    loaded_cases = {row.get('case_id') for row in summary if row.get('loaded_to_png_s_n')}
    metrics = {time_metric(row['mode'], row.get('case_id') in loaded_cases) for row in summary}
    timing_label = TIME_LABELS[next(iter(metrics))] if len(metrics) == 1 else 'Primary time (s)'
    fixed_order_series = profile == 'requested_sizes' and all(row.get('task') == 'full_input' for row in summary)
    if fixed_order_series and metrics == {'render_png_s'}:
        timing_label = TIME_LABELS['loaded_to_png_s']
    memory_metric = 'sampled_tree_rss_measured_mib' if fixed_order_series else 'sampled_tree_rss_lifetime_mib'
    memory_label = 'Sampled peak RSS (MiB)' if fixed_order_series else 'Sampled tree RSS (MiB)'
    detail_fields=['mode','task','requested_dtype','feature_level','annotation_count','body_px']
    varying=any(len({json.dumps(r.get(k),sort_keys=True) for r in summary})>1 for k in detail_fields)
    for r in sorted(summary,key=lambda r:(r['family'],np.prod(r['shape']),list(LABELS).index(r['engine']))):
        metric = time_metric(r['mode'], r.get('case_id') in loaded_cases)
        values=[' × '.join(f'{x:,}' for x in r['shape']),r['family'],LABELS[r['engine']]]
        if varying:values += [f"{r['mode']} / {r['task']}",f"{r['requested_dtype']} / {r['feature_level']} / {r['annotation_count']} tracks / {' × '.join(str(v) for v in r['body_px'])} px"]
        failures=', '.join(f'{status}: {count}' for status,count in r.get('status_counts',{}).items() if status!='success')
        values += [
            f"{r['success_n']}/{r['planned_n']}"+(f' ({failures})' if failures else ''),format_value(r[metric+'_median'],'s'),
            format_value(r.get(memory_metric+'_median'),'MiB'),
            format_value(r['png_bytes_median']/1024 if r['png_bytes_median'] is not None else None,'KiB')]
        rows.append('<tr>'+''.join(f'<td>{html.escape(str(v))}</td>' for v in values)+'</tr>')
    headers=['Matrix','Family','Library']+(['Timing / task','Dtype / features / body'] if varying else [])+['Success/planned',timing_label,memory_label,'PNG (KiB)']
    caption='' if varying or not summary else '<caption>'+html.escape(' / '.join(str(summary[0].get(k)) for k in detail_fields))+'</caption>'
    return '<div style="overflow-x:auto"><table class="synthetic-table">'+caption+'<thead><tr>'+''.join(f'<th>{v}</th>' for v in headers)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'


def build(directory, *, presentation_only=False):
    directory=Path(directory)
    state=json.loads((directory/'checkpoint.json').read_text());cfg=json.loads((directory/'benchmark_config.json').read_text())
    records=[]
    for run in expand(cfg,historical_ids=True):
        records.append(state['runs'].get(run['run_id'],{**run,'status':'not_attempted','error':'not yet attempted'}))
    summary=summarize(records);paired=paired_speedups(records,cfg['bootstrap_seed'])
    if not presentation_only:
        csv_write(directory/'benchmark_runs.csv',records)
        csv_write(directory/'benchmark_failures.csv',[r for r in records if r['status']!='success'])
    csv_write(directory/'benchmark_summary.csv',summary)
    csv_write(directory/'benchmark_speedups.csv',paired)
    preliminary=len(cfg['dataset_seeds'])<3
    artifacts=plots(summary,paired,directory/'figures',preliminary,cfg['profile'],sample_interval_s=cfg['sample_interval_s'])
    (directory/'table.html').write_text(html_table(summary, profile=cfg['profile']))
    report=dict(profile=cfg['profile'],planned_runs=len(records),status_counts=dict(Counter(r['status'] for r in records)),
                artifacts=artifacts,summary=summary,paired_speedups=paired,
                interpretation='Preliminary measurements with one dataset seed and one repeat at each size/library; no inferential intervals or general ranking conclusion.' if preliminary else 'Inspect failed/planned denominators alongside successful-run timing. Independent units are dataset seeds.',
                note='Loaded-data-to-PNG time includes ordering and block means when enabled, drawing, encoding and file close. Sampled process-tree RSS can miss peaks. Full-input native pixel mappings may differ. Historical read-to-PNG time includes binary reading.')
    (directory/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'planned_runs':len(records),'status_counts':report['status_counts'],'figures':len(artifacts)}))
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--presentation-only',action='store_true',help='refresh reports and plots while preserving the raw runs and failures CSV files')
    args=p.parse_args()
    build(args.directory,presentation_only=args.presentation_only)

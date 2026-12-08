"""Native images and reproduction conditions in a passive inspectable archive."""
from pathlib import Path
import json
import tempfile
import time
from .bundle_io import positive,write_json,digest,publish,verify_bundle
from ._bundle_metadata import Metadata,collect_panel,versions,rss,threads


def export_bundle(plot,path,*,formats=('png','pdf','svg'),include_data=False,
                  max_data_bytes=256*1024**2,max_metadata_bytes=32*1024**2,
                  source_metadata=None,overwrite=False):
    """Export existing native artifacts and metadata; numeric matrices are opt-in.

    This records reproduction requirements, not automatic executable restoration.
    Source-backed inputs must remain open; normal prepared-plot lifetime applies.
    """
    from .renderer import ClusterMapPlotter
    from .api import HeatmapList
    if not isinstance(plot,(ClusterMapPlotter,HeatmapList)):raise TypeError('plot must be a native heatmap or HeatmapList')
    path=Path(path)
    if path.suffix.lower()!='.zip':raise ValueError('bundle destination must end in .zip')
    if not isinstance(include_data,bool) or not isinstance(overwrite,bool):raise TypeError('include_data and overwrite must be boolean')
    positive(max_data_bytes,'max_data_bytes');positive(max_metadata_bytes,'max_metadata_bytes')
    if isinstance(formats,str):raise TypeError('formats must be a sequence')
    formats=tuple(formats)
    if not formats or len(set(formats))!=len(formats) or any(f not in ('png','pdf','svg') for f in formats):raise ValueError('formats must be unique png/pdf/svg names')
    if path.exists() and not overwrite:raise FileExistsError(path)
    if source_metadata is not None:
        if not isinstance(source_metadata,dict):raise TypeError('source_metadata must be a JSON mapping')
        json.dumps(source_metadata,allow_nan=False)
    if include_data:
        from ._bundle_data import early_preflight
        early_preflight(plot.heatmaps if isinstance(plot,HeatmapList) else [plot],max_data_bytes)
    path.parent.mkdir(parents=True,exist_ok=True)
    wall=time.perf_counter();cpu=time.process_time();prepared_before=(plot._matrix_sorted is not None) if isinstance(plot,ClusterMapPlotter) else None
    meta=Metadata();budget=[max_metadata_bytes];resources={'formats':{},'rss_scope':'process lifetime high-water RSS; not an export delta or GPU memory',
        'prepared_before_export':prepared_before,'thread_environment':threads()}
    with tempfile.TemporaryDirectory(prefix='.heatmap-bundle-',dir=path.parent) as directory:
        stage=Path(directory);(stage/'images').mkdir()
        # Preparation/layout uses existing code, including composition alignment.
        if isinstance(plot,HeatmapList):
            plot._scene(render=False);views=plot._composed_views
            sources=[s if isinstance(s,ClusterMapPlotter) else views[i] for i,s in enumerate(plot.heatmaps)]
        else:
            from .appearance import compute_layout
            if plot.style=='complexheatmap':compute_layout(plot)
            else:plot._compute_clustering()
            views=[plot];sources=[plot]
        if include_data:
            from ._bundle_data import preflight_data,write_data
            resources['numeric_data']=preflight_data(views,sources,max_data_bytes)
        panels=[]
        for i,(view,source) in enumerate(zip(views,sources)):
            prefix=f'panels/{i:04d}';panels.append({'index':i,'name':view.heatmap_name,'path':prefix})
            content=collect_panel(view,source,meta,include_data=include_data)
            content['source']['caller_metadata']=source_metadata
            for name,value in content.items():write_json(stage/prefix/(name+'.json'),value,budget)
            if include_data:write_data(stage/prefix,view,source,max_data_bytes)
        for fmt in formats:
            start=time.perf_counter();plot.save(stage/'images'/('heatmap.'+fmt),fmt=fmt)
            actual_views=plot._composed_views if isinstance(plot,HeatmapList) else [plot]
            resources['formats'][fmt]={'wall_seconds':time.perf_counter()-start,'panels':[
                {'render_report':meta.safe(p.render_report,'render_report'),
                 'memory_report':meta.safe(getattr(p,'memory_report',None),'memory_report')} for p in actual_views]}
        resources.update(wall_seconds=time.perf_counter()-wall,cpu_seconds=time.process_time()-cpu,peak_rss_bytes=rss(),
                         timing_scope='preparation, panel metadata, optional matrices and native saves; excludes environment metadata, manifest and final ZIP compression/publication')
        write_json(stage/'resources.json',resources,budget);write_json(stage/'versions.json',versions(),budget)
        requirements=list(dict.fromkeys(meta.requirements))
        if not include_data:requirements.append('numeric data omitted; provide the original data and preprocessing')
        requirements.append('original constructor/annotation/specialized inputs and matching runtime are required for reconstruction')
        manifest={'schema_version':1,'data_included':include_data,'panels':panels,
                  'composition':None if not isinstance(plot,HeatmapList) else {'direction':plot.direction,'layout':plot.layout,'gap_mm':plot.gap_mm},
                  'reproduction':{'automatic_reconstruction':False,'requirements':requirements,
                    'data_scope':'retained cleaned pre-transform and displayed numeric state; not original external dataset',
                    'prepared_state':'existing native lifetime; no new cache/invalidation or content-identity guarantee'},
                  'files':{p.relative_to(stage).as_posix():{'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(stage.rglob('*')) if p.is_file()}}
        readme=('Native heatmap reproduction bundle, schema 1.\n\n'
            'Images are the original native exports. JSON files record actual configuration, display order, palette, transformations, algorithms, installed versions and resources.\n'
            'This archive is passive: no pickle, executable callback or automatic plot loader. verify_bundle checks integrity, not authorship or scientific validity.\n'
            'Reconstruction requires the original constructor, compatible dependencies/fonts, external data and any runtime annotation/callback/specialized inputs listed in manifest.json.\n'
            'Optional data/*.npy retain numeric state with IDs in order.json; they are not the complete original dataset. Load with numpy.load(...,allow_pickle=False).\n'
            'Composition display order and component algorithm order are recorded separately. Lossy compression is explicit.\n')
        (stage/'README.md').write_text(readme,encoding='utf-8')
        manifest['files']['README.md']={'bytes':(stage/'README.md').stat().st_size,'sha256':digest(stage/'README.md')}
        write_json(stage/'manifest.json',manifest,budget)
        publish(stage,path,overwrite)
    return path

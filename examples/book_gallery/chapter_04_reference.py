"""Live-signature composition contracts, written from the native Python API."""
from dataclasses import fields
from pathlib import Path
import inspect
import re

ROOT=Path(__file__).resolve().parents[2]

CALLS={
'HeatmapList':('Compose heatmaps and annotation collections.',{
 'heatmaps':'One or more Heatmap/ClusterMapPlotter or HeatmapAnnotation objects. Same-direction nested lists are flattened; the new outer constructor supplies the composition settings.',
 'direction':'horizontal shares row IDs; vertical shares column IDs. Opposite-direction nested lists raise ValueError.',
 'gap_mm':'Finite nonnegative scalar millimetres, or one value per adjacent component boundary (N-1 values). No relative-unit interpretation.',
 'layout':'aligned shares outer names/hierarchy/titles and packs legends outside the group; independent retains per-component presentation while still aligning shared IDs and body geometry.',
 'main_heatmap':'None chooses the first actual heatmap. Otherwise a unique heatmap name or zero-based component index, counting annotations; selecting an annotation is invalid. A supplied name is stored as its resolved integer index.',
 'row_title':'Overall single-line string on the left, rotated vertically; None or empty disables. Separate from child row/slice titles.',
 'column_title':'Overall single-line string above the group; None or empty disables. Separate from child column/slice titles.',
 'row_title_gp':'Scalar col, fontsize (positive finite pt), fontface and fontfamily. Default black, 13.2 pt, plain, reference family. Vectors and unsupported keys are rejected.',
 'column_title_gp':'Same scalar properties as row_title_gp; default size 14.4 pt. Supported faces: plain/normal, bold, italic/oblique, bold.italic and native numeric equivalents.',
 'padding_mm':'Finite nonnegative scalar or four values in top/right/bottom/left order. Additional outer page margins after all measured content. Default zero preserves the original geometry.'}),
'HeatmapList.save':('Save a native composition; returns None.',{
 'output_path':'Path-like destination; missing parent directories are created.',
 'fmt':'None infers format from suffix (or SVG when no suffix); explicit png, svg, pdf, jpg/jpeg or tif/tiff is supported.',
 'options':'Optional constructor composition settings. They configure a new temporary composition view; the supplied group settings remain intact. Unknown options raise TypeError.'}),
'add_heatmap':('Return a newly constructed horizontal HeatmapList with default composition settings. Use a list operator or constructor to preserve/set other settings.',{
 'left':'Heatmap, annotation collection or compatible horizontal HeatmapList.',
 'right':'Another compatible component/list. A fresh constructor validates flattened contents.'}),
'draw':('Without a path, return native SVG text for supported plot objects. With a path, delegate to save and return the supplied object.',{
 'obj':'HeatmapList, heatmap, annotation collection, Legend or PackedLegends. Unsupported objects retain the existing pass-through return behaviour.',
 'output_path':'None returns SVG text for supported native plot objects; otherwise a path-like save destination.',
 'kwargs':'With a path, forwarded to save. Without a path, HeatmapList accepts only its explicit composition settings; other objects reject nonempty kwargs. This is not a numerical clustering-options layer.'}),
'prepare':('Resolve the supplied object in place and return that same object.',{
 'obj':'HeatmapList or supported heatmap. Resolves data preparation, ordering and layout without drawing file output; may allocate native preparation state.'}),
'make_layout':('Return a copied layout dictionary after preparation.',{
 'obj':'For a HeatmapList the result contains full_w and full_h in pixels. A single heatmap has its richer native component layout.'}),
'heatmap_names':('Return component names as a new list of strings.',{
 'obj':'HeatmapList, individual heatmap or annotation collection. An annotation collection name joins its track names with " / ". Names need not be unique until a named operation requires it.'}),
'get_heatmap':('Return an independent copy of one component.',{
 'obj':'HeatmapList to select from.', 'name':'Exactly one matching component name; unknown or repeated names raise ValueError. Attached tracks are not list components.'}),
'subset_heatmap_list':('Return a copied nonempty composition with retained settings.',{
 'obj':'HeatmapList. Selection resolves against source IDs rather than final displayed positions.',
 'heatmaps':'None keeps all; otherwise nonempty zero-based positions, unique names, slice or boolean mask selecting whole components. Duplicate/unknown selections raise an error.',
 'rows':'Horizontal: shared-row selector, with positions in current reference df. Vertical: independent-row selector, with positions in each retained child df. IDs, zero-based positions, slices or boolean masks. An explicit constructor permutation has already changed df order; prefer IDs in that case.',
 'columns':'Vertical: shared-column selector (positions in current reference df). Horizontal: independent-column selector (positions in each retained child df). A selector on an annotation incompatible with its orientation is rejected.'}),
'copy_all':('Return an independent data/annotation/configuration copy; callable objects are retained.',{
 'obj':'HeatmapList or supported heatmap. List controls, selected reference, titles and padding are preserved; prepared layout is regenerated as needed.'}),
'rename_heatmap_list':('Return a copied list with renamed heatmap components.',{
 'obj':'HeatmapList containing heatmaps. Annotation components raise TypeError; use rename_annotations for their tracks.',
 'names':'One unique name per component. Length mismatch or duplicate names raises ValueError. A selected reference remains bound to its component position.'}),
're_size':('Return a copy with new physical cell-body dimensions.',{
 'obj':'Heatmap or HeatmapList. Annotation collections require resize_annotation.',
 'width':'None keeps current body width; otherwise positive finite size in unit.',
 'height':'None keeps current body height; otherwise positive finite size in unit.',
 'unit':'mm, pt or px. Pixel requests convert using the requested/current DPI.',
 'dpi':'None keeps current DPI; otherwise positive finite pixels per inch. A composed scene uses its reference DPI consistently.',
 'heatmap':'List only: None resizes all heatmap children; otherwise one unique heatmap name. It cannot target an annotation collection. Shared-axis size still follows the selected reference.'}),
'get_component':('Return a component box dictionary with x_px, y_px, width_px, height_px, width_mm and height_mm.',{
 'obj':'Heatmap or HeatmapList; prepares it before measuring.',
 'name':'List key such as "0/heatmap_body" or unique-name alias "Air/heatmap_body". Overall title keys are "row_title" and "column_title" when present. A missing key raises KeyError.'}),
'draw_component':('Extract a measured component from one heatmap into a separate native scene. A whole HeatmapList raises ValueError; first select a named child.',{
 'obj':'One heatmap, for example group["Air"]. The extracted child uses its own geometry and configuration.', 'name':'Single-heatmap component key, for example "heatmap_body", "row_dend" or "heatmap_legend".',
 'output_path':'None returns SVG text; otherwise save the extracted scene and return the native function result.',
 'fmt':'None infers the output type; explicit native export format when saving.'}),
'width':('Return the complete measured page width, not only the matrix body.',{
 'obj':'Heatmap or HeatmapList.', 'unit':'mm, pt or px.'}),
'height':('Return the complete measured page height, not only the matrix body.',{
 'obj':'Heatmap or HeatmapList.', 'unit':'mm, pt or px.'}),
'ht_size':('Return measured page dimensions in millimetres, after resolving the scene.',{
 'obj':'HeatmapList or supported native plot object.'}),
'heatmap_summary':('Return a lightweight structural dictionary; it is not a complete serialization of every option.',{
 'obj':'For a list, returns direction, names and child summaries. Individual heatmap summaries include name, shape, prepared state and DPI. Annotation summaries include track names and observation count.'}),
'ht_opt':('Get/set copied context-local visual defaults. ht_global_opt is the same callable.',{
 'name':'None returns a copied dictionary of stored overrides. A key returns its stored value or None; this is not the fully resolved HeatmapConfig.',
 'RESET':'True clears stored overrides before applying settings. Restore a snapshot with ht_opt(RESET=True, **previous).',
 'settings':'Supported visual keys listed below. Explicit heatmap settings win. Numerical settings and unknown/constructor-alias keys raise ValueError. Existing constructed objects are not restyled.'}),
'resize_annotation':('Return a copied annotation with the requested total band thickness.',{
 'object':'Annotation collection or supported annotation object.', 'size':'Positive finite total thickness in millimetres; divided equally across all bands, not proportionally across previously unequal bands.'}),
'annotation_size':('Return width_mm and height_mm of the annotation data band.',{
 'object':'Annotation collection or supported annotation object.', 'dpi':'Positive export/layout resolution used by the annotation adapter.',
 'length_mm':'Shared item-axis length in millimetres. Reported band thickness excludes annotation names/axes/outer page clearance.'}),
}
for axis in ('row','column'):
    for kind in ('order','dend'):
        result = ('For an uncompressed Heatmap or SourceHeatmap, positions are zero-based in the supplied input, including after filtering. A compressed axis uses display positions.'
                  if kind == 'order' else 'For a single heatmap, return its linkage data when a tree was prepared.')
        CALLS[axis+'_'+kind]=('Return the displayed axis order' if kind=='order' else 'Return copied native linkage arrays or None',{
            'obj':result + ' HeatmapList: returns one reference result on the shared axis, or a dictionary by unique heatmap name on the independent axis. Queries prepare the composition.',
            'name':'None returns the default shared result or independent-axis dictionary. A unique heatmap name selects an independent-axis result. On the shared axis the result still uses reference-original input positions/linkage leaf indices; it does not switch reference.'})


def reference():
    import tilesig as ts
    from tilesig.options import _allowed
    text=['# Composition function reference','',
        'These contracts describe the current TileSig Python interface. Lengths explicitly use mm, pt or px. Numerical preparation remains configured on the child Heatmap objects. The guide uses fixed-seed synthetic data.','',
        '## Constructors, operations and query functions','']
    inventory={}
    for name,(description,contracts) in CALLS.items():
        value=ts
        for part in name.split('.'):value=getattr(value,part)
        signature=inspect.signature(value)
        names=[n for n in signature.parameters if n!='self']
        assert set(names)==set(contracts),(name,names,contracts)
        inventory[name]=names
        text.extend(['### '+name,'','```python',name+str(signature),'```','',description,'',
            '| Parameter | Default | Accepted values and behaviour |','|---|---|---|'])
        for key in names:
            default=signature.parameters[key].default
            default='Required / variadic' if default is inspect.Parameter.empty else '`'+repr(default)+'`'
            text.append('| `'+key+'` | '+default+' | '+contracts[key].replace('|','&#124;')+' |')
        text.append('')
    text.extend(['## Public composition state and operators','',
        '| Attribute or operation | Meaning |','|---|---|',
        '| `heatmaps` | Flat component sequence, retaining the supplied component objects. Prefer construction, copying or selection over direct mutation. |',
        '| `direction`, `layout`, `gap_mm` | Validated arrangement, presentation and physical-clearance settings. A gap sequence has N-1 entries. |',
        '| `main_heatmap` | None for automatic first-heatmap reference; explicit selections are stored as a zero-based component index. |',
        '| `row_title`, `column_title`, `row_title_gp`, `column_title_gp`, `padding_mm` | Validated overall title and physical-margin settings. Prefer a constructor or temporary draw/save override when changing them. |',
        '| `aligned_names` | Displayed shared IDs after prepare/render/query. Resolve again after a supported structural operation. Treat as read-only result state. |',
        '| `len(group)` | Number of components, including independent annotation collections. |',
        '| `heatmap + heatmap`, `group + component` | Horizontal construction for two heatmaps; an existing group retains its direction and settings when appending. |',
        '| `heatmap &#124; heatmap`, `group &#124; component` | Vertical composition. Same-direction nested lists flatten; opposite-direction nested lists are rejected. |',
        '| `group["name"]` | Independent copy of exactly one uniquely named component. |',
        '| `group[components]` | Copied list selecting whole components. |',
        '| `group[rows, components]` | Horizontal: shared rows and whole components. |',
        '| `group[components, columns]` | Vertical: whole components and shared columns. |',
        '| Gap-vector selection | New neighbouring components receive the sum of original intervening gaps, including reversed selection order. |',
        '| Reference selection | A retained explicit reference follows its new component position. Removing it restores automatic first-remaining-heatmap selection. |',
        '| Appending to a vector-gap group | Existing gaps persist; every added boundary gets 4 mm. Reconstruct to give an explicit new gap vector. |','',
        'The selected reference supplies shared ordering, slices, shared slice gaps, shared body size and DPI. Other axes remain independent. Component IDs must match exactly on the shared axis. Independent dictionary queries exclude annotations and require unique heatmap names. On an annotation-only list, shared queries use its annotation adapter and independent queries return an empty dictionary.','',
        '## Supported global visual-option keys','',
        'The following is the complete current ht_opt settings inventory. Factory defaults come from HeatmapConfig; None resolves through the native appearance profile. ht_opt() itself reports only stored overrides. Full graphical dictionaries and native field contracts are also described in the [single-heatmap reference](SINGLE_HEATMAP_REFERENCE.md).','',
        '| Key | Factory default | Unit or accepted contract |','|---|---|---|'])
    contracts={}
    for line in (ROOT/'docs/CONFIGURATION_REFERENCE.md').read_text().splitlines():
        match=re.match(r'\| `([^`]+)` \| (.*?) \| (.*?) \|',line)
        if match:contracts[match[1]]=match[3]
    defaults={f.name:f.default for f in fields(ts.HeatmapConfig)}
    overrides={
        'style':'complexheatmap (native physical profile) or legacy; numerical defaults remain separate.',
        'cmap':'Numeric palette name, colour sequence or continuous ColorMapping. The native default is garnet. Append _r to reverse a built-in name.',
        'z_score_size':'Retained legacy scoring-colourbar geometry zoom; does not switch numerical z-scoring on/off or set the value range.',
        'row_dendro':'Boolean visibility of the row hierarchy; does not itself disable row clustering.',
        'col_dendro':'Boolean visibility of the column hierarchy; does not itself disable column clustering.',
        'discrete_palette':'Named palette or colour sequence for categorical annotations lacking explicit colour mappings.',
        'heatmap_name':'Default legend/heatmap name string; an explicit name argument overrides it.',
        'legend_max_width_mm':'None or positive mm limit for native legend packing.',
        'legend_max_height_mm':'None or positive mm limit for native legend packing.',
        'autoscale_max_width':'Positive maximum automatically derived body width in pixels when autoscale is enabled; default 10000.',
        'row_title':'None selects automatic slice titles; empty suppresses; scalar string/TextBox gives a whole-axis title; sequence gives one title per resolved row slice.',
        'column_title':'Column counterpart of row_title, including automatic slice names and explicit scalar/vector/native TextBox titles.',
        'heatmap_element_border_color':'Native colour name, hex string or RGB colour for cell outlines when heatmap_element_border is enabled.',
        'label_policy':'auto thins dense name bands; all requests every source name. Reserve sufficient body size for legibility.',
        'na_col':'Native colour for retained missing matrix values; completely empty axes may be removed during ordinary numerical preparation.',
        'rasterized':'None resolves to True in the native profile; False emits ordinary cells as vector primitives for SVG/PDF. PNG remains a raster file.',
        'show_colnames':'None resolves through the native profile (names visible); boolean controls column-name visibility.',
        'show_rownames':'None resolves through the native profile (names visible); boolean controls row-name visibility.',
    }
    for key in sorted(_allowed):
        assert key in contracts or key in overrides,key
        value=defaults.get(key,None)
        contract=overrides.get(key,contracts.get(key))
        text.append('| `'+key+'` | `'+repr(value).replace('|','&#124;')+'` | '+contract+' |')
    inventory['ht_opt.settings']=sorted(_allowed)
    text.extend(['','## Failure and ownership boundaries','',
        'Unknown keywords, opposite-direction nesting, invalid orientation, missing/mismatched shared IDs, duplicate IDs and ambiguous name queries fail clearly. Lengths must be finite and nonnegative; fixed body dimensions and annotation thicknesses must be positive. Group title graphical parameters are scalar; title strings are single-line. Full output pixel budgets are checked after overall titles and padding.','',
        'Composition makes private drawing views and retains child objects for independent export. prepare resolves state on its input; copy/rename/selection/resize operations return copies. Temporary draw/save composition overrides keep the original group settings. An explicit draw path returns the supplied object; save returns None. SVG text is returned only without a destination.','',
        'Absolute annotation sizes are preserved during automatic body alignment. Manually match collection totals with resize_annotation when useful. There is no automatic proportional track stretching, general nested two-direction grid, implicit data join or annotation-only split keyword.',''])
    return '\n'.join(text),inventory

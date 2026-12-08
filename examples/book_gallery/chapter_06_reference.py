"""Live-signature contracts for TileSig component decoration."""
import inspect

OBJ='One native Heatmap/ClusterMapPlotter in complexheatmap style, or HeatmapList. Group child targets require decorate_component with an explicit prefix.'
FUN='Callable accepting one DrawingContext; return value ignored. Registration appends it in order. It runs during each export, not a measurement query. Keep drawing deterministic and avoid mutating the plot inside it.'
SLICE='None for the full target, or a zero-based nonnegative integer in displayed slice order; NumPy integers accepted, booleans/fractions rejected. A missing/empty/out-of-range final target raises during drawing.'
NAME='Exact key from list_components. For a list, use a numeric child prefix (0/heatmap_body) or a unique child name (Response/heatmap_body). Name prefixes bind to the current child position at registration. Unprefixed group keys support only unsliced overlays.'
CALLS={
    'decorate_component':('Append a callback for a measured component and return the same object.',{
        'obj':OBJ,'name':NAME,'fun':FUN,'row_slice':SLICE+' Only valid for body or a row-oriented region.','column_slice':SLICE+' Only valid for body or a column-oriented region.'}),
    'decorate_heatmap_body':('Append an overlay to the body or selected tile; return the same object.',{
        'obj':OBJ,'fun':FUN,'row_slice':SLICE,'column_slice':SLICE}),
    'decorate_annotation':('Append an overlay for a named annotation band; return the same object.',{
        'obj':OBJ,'name':'A side-qualified key such as top_annotation:Trace or right_annotation:Group, or an unambiguous short annotation label. Missing/ambiguous names fail during drawing. For compositions prefer decorate_component with a child-qualified key.','fun':FUN,'slice':SLICE+' Top/bottom follow columns; left/right follow rows.'}),
}
for name,kind in [('decorate_dend','tree'),('decorate_dimnames','visible name envelope'),('decorate_title','title envelope')]:
    CALLS[name]=('Append an overlay to the selected '+kind+'; return the same object.',{
        'obj':OBJ,'fun':FUN,'which':'Exactly row or column; default column. Unknown axes fail immediately.',
        'slice':SLICE+' Names use the selected visible glyphs. Titles require an existing corresponding slice title; a scalar whole-axis title on a split axis is not slice-selectable.' if kind!='tree' else SLICE})
for axis in ['row','column']:
    for suffix,base in [('dend','decorate_dend'),('names','decorate_dimnames'),('title','decorate_title')]:
        CALLS['decorate_'+axis+'_'+suffix]=('Axis-specific alias of '+base+' with which='+repr(axis)+'; returns the same object.',{
            'obj':OBJ,'fun':FUN,'slice':SLICE})

CALLS['DrawingContext']=('Frozen physical context passed to callbacks. Normally use the supplied instance rather than constructing one. Local positions start normalized, with origin at top-left.',{
    'sink':'Native primitive writer with write(text). The callback normally uses the drawing methods instead of writing raw sink data.',
    'x':'Page x coordinate of box origin, in canvas pixels.','y':'Page y coordinate of box origin, in canvas pixels.',
    'width':'Physical box width in canvas pixels.','height':'Physical box height in canvas pixels.'})
CALLS['DrawingContext.rect']=('Draw a rectangle; return None. Positions/sizes use local fractions, or data units after scaled. Scaled rectangles require finite nonnegative width/height and map upward y correctly.',{
    'x':'Left coordinate; on scaled contexts the lower x endpoint.','y':'Top coordinate in a normalized context; on a scaled context the lower numeric y endpoint.',
    'width':'Width in local fractions or scaled x units. The default 1 is one local unit, not an automatic full-domain width.',
    'height':'Height in local fractions or scaled y units. The default 1 is one local unit.',
    'fill':'Native colour or none. Opaque fill can cover cells.','stroke':'Outline colour or none.','stroke_width':'Canvas pixel width of outline.'})
CALLS['DrawingContext.line']=('Draw one line segment; return None.',{
    'x1':'Start x in local fractions or scaled data units.','y1':'Start y in local fractions or scaled data units.',
    'x2':'End x in local fractions or scaled data units.','y2':'End y in local fractions or scaled data units.',
    'color':'Native stroke colour.','width':'Canvas pixel stroke width.'})
CALLS['DrawingContext.text']=('Draw plain escaped Unicode text; return None. No inline markup/math parser.',{
    'text':'Printed value, converted to string.','x':'Horizontal anchor in local fractions or scaled units. Defaults remain literal 0.5 after scaling.',
    'y':'Vertical text centre in local fractions or scaled units. Defaults remain literal 0.5 after scaling.',
    'fontsize':'Canvas pixels; convert pt with pt*dpi/72.','color':'Native text colour.','anchor':'start, middle or end horizontal anchoring.'})
CALLS['DrawingContext.circle']=('Draw a filled circle; return None. Scaling changes the centre coordinates, not the radius convention.',{
    'x':'Centre x in local fractions or scaled units.','y':'Centre y in local fractions or scaled units.',
    'radius':'Fraction of min(physical width, physical height), including on a scaled context.','fill':'Native fill colour.'})
CALLS['DrawingContext.inset']=('Return a new smaller frozen context; original unchanged. Insets use fractions of the current physical box, even on a scaled context. Domains are retained.',{
    'left':'Finite nonnegative real fraction. left+right must be less than 1.','right':'Finite nonnegative real fraction.',
    'top':'Finite nonnegative real fraction. top+bottom must be less than 1.','bottom':'Finite nonnegative real fraction.'})
CALLS['DrawingContext.scaled']=('Return a new frozen context mapping explicit numeric positions into the same physical box. Calling again replaces domains. No automatic clipping, range inference or matrix transformation.',{
    'xlim':'Exactly two finite strictly increasing numeric endpoints with finite span. x grows rightwards.',
    'ylim':'Exactly two finite strictly increasing numeric endpoints with finite span.',
    'y_up':'Boolean (including NumPy bool). True maps larger y upwards; False maps larger y downwards. A plain context without scaled always increases y downwards.'})
CALLS.update({
    'list_components':('Prepare without executing callbacks, then return a list of component keys. Hidden components can have zero extent. Annotation short aliases exist only when unique; built-in keys keep priority.',{'obj':OBJ}),
    'get_component':('Prepare and return a dictionary: x_px, y_px, width_px, height_px, width_mm and height_mm. Position is in the complete parent page. Missing keys raise KeyError.',{'obj':OBJ,'name':'Exact component key; lists accept measured numeric/name-qualified keys.'}),
    'component_position':('Prepare and return (page_x, page_y) for a normalized point inside a component. It does not adopt any scaled callback domain. Finite fractions outside [0,1] extrapolate.',{
        'obj':OBJ,'name':'Exact measured component key.','x':'Finite normalized horizontal position.','y':'Finite normalized vertical position, increasing downwards.','unit':'mm, pt or px.'}),
    'ht_size':('Prepare and return {width_mm, height_mm} for the complete page, including titles, legends and padding.',{'obj':OBJ}),
    'prepare':('Resolve clustering/layout without executing decoration callbacks. Return the same object.',{'obj':OBJ}),
    'make_layout':('Resolve layout without executing decoration callbacks. Return a copied native layout dictionary; full_w/full_h are complete page pixels. Internal keys are diagnostic, not mutable layout controls.',{'obj':OBJ}),
    'draw_component':('Draw only the selected component of one heatmap plus callbacks registered for that exact key. With no path return SVG text; with a path save and return None. Body has no added padding; other supported components add 1 mm per side. The page crop limits external marks.',{
        'obj':'One native heatmap. HeatmapList is rejected; select/copy a child before standalone export.',
        'name':'heatmap_body, row_names, column_names, row_title, column_title, row_dend, column_dend, or a measured automatic legend key. Annotation bands have their own native export. Missing/zero-area/unsupported targets fail.',
        'output_path':'None or destination path-like; parent directories created.',
        'fmt':'None infers suffix, default svg without suffix. Native png/svg/pdf; retained jpg/jpeg/tif/tiff also accepted. Ignored when output_path=None (returns SVG).'}),
    'copy_all':('Return an independent data/configuration copy retaining registered callbacks. Function callbacks retain their Python closure state; external mutable variables are not isolated by copying the plot.',{'obj':OBJ}),
    'draw':('Without a path return SVG text for a native plot. With a path save and return the supplied object. Each draw/export executes the relevant callbacks.',{
        'obj':OBJ,'output_path':'None or destination path-like.','kwargs':'With a path forwarded to obj.save (e.g. fmt). Without a path only HeatmapList accepts temporary composition settings. Temporary configured groups retain registered callbacks.'}),
    're_size':('Return a copied view with changed physical body dimensions and/or DPI; retain callbacks. It changes body size, not the complete page size.',{
        'obj':OBJ,'width':'None keeps body width, otherwise positive finite size in unit.','height':'None keeps body height, otherwise positive finite size in unit.',
        'unit':'mm, pt or px. Pixel inputs use the new DPI when dpi is provided.','dpi':'None preserves source; otherwise positive finite rendering DPI.',
        'heatmap':'None resizes all matrix children in a list; otherwise one unique child heatmap name. Does not resize independent annotation bands.'}),
})
for name,axis in [('component_width','width'),('component_height','height')]:
    CALLS[name]=('Prepare and return the component '+axis+' in the requested unit, without running callbacks.',{
        'obj':OBJ,'name':'Exact component key; hidden components can return zero.','unit':'mm, pt or px.'})
for name,axis in [('row_order','row'),('column_order','column')]:
    CALLS[name]=('Return source '+axis+' indices in final displayed order. A single heatmap returns a copied integer array; a composition query may return named results or a selected child array.',{
        'obj':OBJ,'name':'None for one heatmap or the list query default; otherwise a child name accepted by the composition query. A single heatmap rejects non-None.'})
CALLS['column_dend']=('Return a copy of the actual column linkage, or None when absent. Query after preparing before deriving displayed leaf groups.',{
    'obj':OBJ,'name':'None for one heatmap or list default; otherwise select a composition child. Single heatmaps reject non-None.'})


def reference():
    import tilesig as ts
    text=['# Component decoration function reference','',
        'TileSig registers explicit drawing operations on native plot objects. All signatures below are checked against the current public API when this document is generated. Decoration does not modify matrix values, clustering or saved files from earlier exports.','',
        'Physical heatmap geometry uses millimetres unless a unit is explicit. DrawingContext box attributes, stroke widths and text sizes are canvas pixels. Default local coordinates increase rightwards/downwards; scaled data coordinates use their declared domains.','']
    inventory={}
    for name,(description,contracts) in CALLS.items():
        value=ts
        for part in name.split('.'):value=getattr(value,part)
        signature=inspect.signature(value);names=[key for key in signature.parameters if key!='self']
        assert set(names)==set(contracts),(name,names,contracts)
        inventory[name]=names
        text.extend(['## '+name,'','```python',name+str(signature),'```','',description,'',
            '| Parameter | Default | Accepted values and behaviour |','|---|---|---|'])
        for key in names:
            default=signature.parameters[key].default
            default='Required / variadic' if default is inspect.Parameter.empty else '`'+repr(default)+'`'
            text.append('| `'+key+'` | '+default+' | '+contracts[key].replace('|','&#124;')+' |')
        text.append('')
    text.extend(['## State, ownership and failure timing','',
        '| State / rule | Meaning |','|---|---|',
        '| Context sink and physical box | sink, x, y, width and height are frozen context attributes. Use methods to draw; obtain a new context with inset/scaled. |',
        '| Scaled context domains | xlim, ylim and y_up describe the local value transform. The physical box attributes remain pixels. Font/stroke sizes and circle radius keep their original conventions. |',
        '| Registration | Helpers append in order and return the original object. Later opaque marks can cover earlier marks or data. There is no automatic semantic legend. |',
        '| Callback ownership | Plot copies retain function callbacks and their closures. Use deterministic functions; external counters/random state can otherwise change results between formats. |',
        '| Final structure | Register group overlays after list construction, appending/subsetting and renaming. A resolved child-name prefix is bound to its child position. New structural lists need explicit final registration. |',
        '| Slice geometry | Uses final order, breaks and individual gap widths. Body slices use cell regions; names use visible glyph envelopes; titles use their own slice metadata. |',
        '| Annotation names | Side-qualified keys are explicit. A unique short alias is optional; duplicate labels remove that alias. Built-in keys retain priority. |',
        '| Measurement | prepare, make_layout, size, position and component queries do not execute decoration callbacks. A later actual draw can still report a bad target. |',
        '| Errors | Noncallable callbacks, invalid axes and invalid selector types fail at registration. Unknown/zero-area targets, wrong-axis or out-of-range slices and missing slice labels/titles fail during drawing. Callback exceptions propagate. |',
        '| Extents | No automatic clipping to the selected box, no automatic canvas expansion and no inference of an annotation plotting range/padding. Reserve real bands/margins; define numeric domains explicitly. Component export crops to its page. |',
        '| Export | Native PNG/SVG/PDF replay overlays; existing files are unchanged until overwritten. draw_component replays callbacks for its exact selected key, leaving unrelated callbacks unexecuted. |',''])
    return '\n'.join(text),inventory

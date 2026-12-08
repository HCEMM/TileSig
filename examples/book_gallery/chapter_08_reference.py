"""Live native contracts for the independent TileSig set-overlap chapter."""
import inspect
import re

MAKE={
'data':'Nonempty name-to-iterable mapping of finite sets, or element-by-set DataFrame/2D array. Mapping elements are deduplicated and sorted. DataFrame IDs/set names must be unique; numeric/bool columns containing only 0/1 after dropping missing values are retained, missing values become zero, other columns are excluded. With intervals=True use a name-to-range-DataFrame mapping.',
'mode':'distinct (default): selected bits present and zero bits absent. intersect: all selected bits present, zero bits ignored. union: at least one selected bit present, zero bits ignored. Only distinct partitions the supplied population.',
 'top_n_sets':'None or infinity keeps all eligible sets; positive integer selects the largest measured sets after min_set_size filtering, with stable ties and original set order. Selection changes queries and recomputes counts.',
 'min_set_size':'Minimum measured set size, inclusive; default 0. Uses value_fun units when supplied, otherwise element count or interval coverage.',
 'universal_set':'None or finite iterable of known IDs. Both clips the source and supplies all-zero rows. In interval mode a compatible range DataFrame clips coordinates and defines known outside ranges. Takes precedence over complement_size.',
 'complement_size':'None or finite nonnegative supplied outside measure; integer for unweighted finite sets. If different from observed outside measure, extraction of outside IDs and set recomputation fail because identities are unknown. Does not create synthetic members.',
 'set_on_rows':'Boolean stored bit-matrix orientation; True: sets on rows, queries on columns. Source membership always remains element-by-set. UpSet has a separate orientation option.',
 'value_fun':'None counts distinct IDs. Callable(ids) returns one finite nonnegative scalar, possibly fractional. It may receive an empty list, whose measure should be zero. Interval mode instead passes reduced canonical range DataFrames and defaults to their total width. Use consistent additive units if partition totals/fractions are intended.',
 'intervals':'False for finite IDs. True dispatches to native interval construction; range inputs require chrom/start/end or explicit start/end unnamed ranges.',
 'coordinates':'zero_based_half_open by default; one_based_closed converts input starts. Interval-only policy. Returned/extracted coordinates are canonical zero-based half-open.',
 'strand_policy':'ignore by default; separate keeps +, -, * in independent lanes. Interval-only; wildcard is a separate lane, not an overlap wildcard.',
 'chrom_order':'None uses native validated ordering/metadata; otherwise complete unique chromosome order. Interval-only. No remote lookup.',
 'assembly':'None or explicit checked assembly label. Interval-only; inconsistent declared labels fail. No reference download or coordinate lift.'}
UPSET={
 'm':'CombinationMatrix or finite-set input passed to make_comb_mat with default measure/mode. Build the combination object first for custom modes, universes, weights or intervals. Empty query selections fail.',
 'comb_order':'None orders by decreasing degree then binary bits; otherwise a complete zero-based query permutation after comb_select and set_select. Names are not accepted here; derive positions from comb_name.',
 'set_order':'None orders by decreasing set size with stable ties; otherwise complete zero-based set permutation after selections. For source order use range(len(set_name(m))).',
 'comb_col':'Native scalar colour, cycling sequence or complete query-code-to-colour mapping. Binds active dots, connectors and default combination bars to source query identities before display ordering.',
 'set_on_rows':'True puts sets on rows even when m was transposed. Set False explicitly for combination rows. Custom annotations must be constructed from the matching orientation.',
 'pt_size':'None scales diameter from cell geometry with a native minimum. Positive finite explicit diameter in millimetres must fit every cell or export raises; it is not a radius or value encoding.',
 'lwd':'None derives connector width from dot radius; otherwise positive finite width in points.',
 'bg_col':'None leaves the light native field visible. Native scalar colour, cycling sequence or complete set-ID mapping paints set bands below connectors/dots. Binding follows source set identities.',
 'bg_pt_col':'Native colour for inactive dots; default #cccccc. An all-zero query has only inactive dots, but its count bar can be nonzero.',
 'queries':'None or ordered sequence of dictionaries using sets OR combinations, plus optional exact/color/label. sets accepts one complete string or iterable of existing names; exact=True matches exactly those active bits, otherwise includes them. combinations accepts supported source selectors. Later overlapping queries win; default highlight red. Labels are stored only, not an automatic legend.',
 'comb_select':'None or query selector (codes, zero-based positions, slice, bool mask). Applied after set_select and before display order; retains source membership for selected queries.',
 'set_select':'None or selector for existing source sets. Calls subset_sets, recomputing bit meanings/counts; fails if outside identities are unknown.',
 'kwargs':'Supported Heatmap constructor options: dimensions, names/labels, annotations, splits/gaps, cell_fun and an added layer_fun. UpSet draws native marks first, then the custom layer. It owns its binary palette/range, disables clustering/z-score and rejects mean compression. Explicit top_annotation/right_annotation=None suppresses those defaults. Supplying left_annotation suppresses an unspecified right default and defaults row labels to the right. No arbitrary unknown options.'}

CALLS={
'make_comb_mat':('Build and return a new CombinationMatrix with retained membership, codes, measures and policies.',MAKE),
'list_to_matrix':('Return a sorted element-by-set int8 DataFrame, retaining named-set insertion order.',{'data':'Nonempty mapping of set names to finite iterables; duplicates collapse within sets.','universal_set':'None uses the input union; otherwise sorted distinct universe both clips sets and adds known outside IDs.'}),
'matrix_to_list':('Return a copied dictionary of set-name to element-ID lists from accepted binary columns.',{'data':MAKE['data']}),
'full_comb_code':('Return all nonzero query strings, ordered by decreasing degree/bits; optional zero code last.',{'n':'Positive integer number of sets, at most 20; enumeration grows as 2**n.','complement':'Boolean; include the all-zero code when True.'}),
'comb_name':('Return copied query-code list, or readable expressions using the stored mode.',{'m':'CombinationMatrix.','readable':'False returns bit strings. True uses selected positive names plus excluded names in distinct mode, & for intersect, | for union. Non-distinct zero code has an empty readable expression; use the bit code to identify outside.'}),
'comb_size':('Return copied pandas Series indexed by query code, optionally filtered by degree.',{'m':'CombinationMatrix.','degree':'None/all, one integer degree or sequence of degrees. Degree zero identifies outside.'}),
'order_comb_mat':('Return a zero-based NumPy permutation for degree/bits or measured set size.',{'m':'CombinationMatrix.','decreasing':'Boolean; True descending, False ascending. Set-size ties stay stable.','on':'comb_set sorts by degree then bits, not query size. set sorts by set size; use argsort on comb_size for query size ordering.'}),
'extract_comb':('Return IDs for a present finite query, or a reduced canonical range DataFrame in interval mode. Absent valid queries return an empty result.',{'m':'CombinationMatrix retaining source membership.','code':'Complete 0/1 string with one bit per set. Extraction follows mode. Unknown outside identities raise, rather than returning invented IDs.'}),
'normalize_comb_mat':('Return one aligned object for one input, or a list for multiple inputs. Queries are evaluated against retained sources; union queries involving newly empty sets can still be nonzero.',{'matrices':'Variadic CombinationMatrix objects or one list/tuple; same orientation and mode required. Set names align in sorted native order, missing sets are empty. Selected-away queries can reappear because source membership is retained.','full_comb_sets':'False uses the union of supplied query names; True enumerates all nonzero queries for at most 20 aligned sets.','complement_set':'Boolean; include the zero query. With full_comb_sets=False, existing zero queries are retained even when this flag is False. With full_comb_sets=True, nonzero enumeration omits outside unless this flag is explicitly True.'}),
'comb_summary':('Return independent structured metadata: set/query names, sizes, degrees, mode/orientation, membership shape, complement status and interval policy.',{'m':'CombinationMatrix; mutable metadata are copied.'}),
'format_comb_mat':('Return bounded human-readable text; str(m) uses this formatter.',{'m':'CombinationMatrix.','max_combinations':'Nonnegative integer maximum query rows to print; default 8. Full sizes remain in comb_size.'}),
'CombinationMatrix':('Low-level explicit container; prefer make_comb_mat for validated source/count consistency. Direct constructor does not recompute supplied measures.',{
 'membership':'Element-by-set DataFrame copied into the object; caller owns binary validation when using this low-level constructor.',
 'codes':'Ordered iterable of binary query strings with one bit per membership column.',
 'counts':'Measures matching codes; copied into the container. Low-level caller must keep lengths/semantics consistent.',
 'mode':MAKE['mode'],'set_on_rows':MAKE['set_on_rows'],
 'unknown_complement':'Boolean provenance flag; True means outside identities cannot be extracted/recomputed.',
 'value_fun':MAKE['value_fun']}),
'CombinationMatrix.transpose':('Return an independent combination object with toggled bit orientation, preserving membership, measures and interval metadata.',{}),
'CombinationMatrix.subset_sets':('Recompute queries from selected/reordered existing sets on retained membership. Unknown complement identities or duplicate selected sets fail.',{'names':'Nonempty existing-name/position/slice/bool selector. Source elements losing all selected sets become known outside. To add an empty set, construct a new source zero column or mapping entry.'}),
'UpSet':('Return an ordinary native Heatmap with identity-bound membership marks, query metadata and count summaries. Source data are copied.',UPSET),
'upset_source_matrix':('Return a deep independent copy of the supplied combination provenance, preserving original bit identities after display-only editing.',{'plot':'A native UpSet heatmap; another plot kind raises TypeError. plot.df describes the displayed bit field, while this helper returns source semantics.'}),
'Heatmap.save':('Export the resolved native plot, annotations and custom drawing; return None.',{'output_path':'Destination path-like; parent folders are created.','fmt':'None infers suffix. Native png/svg/pdf, plus existing jpg/jpeg/tif/tiff. Plot DPI is configured at construction.'}),
'copy_all':('Return an independent native data/configuration copy retaining specialized metadata and callbacks.',{'obj':'Native heatmap or HeatmapList. Callback closures can still reference external mutable state; keep them deterministic.'}),
'subset_heatmap':('Return a display subset with retained source query sizes and provenance. Use CombinationMatrix.subset_sets and reconstruct UpSet to redefine queries.',{'obj':'Native UpSet heatmap.','rows':'None/all, slice, bool mask, zero-based positions or unique source IDs; nonempty. Meaning follows displayed orientation.','columns':'Same forms for the displayed column axis. Display-only hiding of set rows does not recalculate query counts.'}),
'rename_heatmap':('Return a native copy with renamed display identities and bound colours/sizes/query highlights. Original combination source remains provenance.',{'obj':'Native heatmap.','name':'None keeps name; otherwise replacement plot name.','rows':'None, complete unique new ID sequence, or complete old-to-new mapping.','columns':'Same for column IDs.'}),
'prepare':('Resolve native data order and layout without exporting, returning the same object.',{'obj':'Native heatmap or HeatmapList.'}),
'draw':('Without a path return native SVG text; with a path save then return the supplied object.',{'obj':'Native heatmap or HeatmapList.','output_path':'None or destination path-like.','kwargs':'With path forwarded to save, e.g. fmt. Without a path only HeatmapList accepts supported temporary composition settings.'})}
for name,description in [('set_name','Return source set names as a copied Python list.'),('set_size','Return measured whole-set sizes as a pandas Series, independent of the selected query subset.'),('comb_degree','Return a pandas Series giving number of selected bits per query.'),('complement_size','Return selected zero-query measure, or zero if no outside query is present.')]:
    CALLS[name]=(description,{'m':'CombinationMatrix.'})
for name,size in [('upset_top_annotation','height_mm'),('upset_right_annotation','width_mm'),('upset_left_annotation','width_mm')]:
    contracts={
        'm':'CombinationMatrix with the orientation intended for the plot. Top summarizes queries when sets are rows, otherwise sets; side helpers do the opposite.',
        'gp':'None uses black. Native fill/col/lwd drawing dictionary. A non-scalar fill sequence or mapping binds colours per source item; col is outline colour, not fill.',
        size:'None uses 30 mm for query summaries and 20 mm for set summaries. Otherwise positive finite band thickness in millimetres.',
        'show_annotation_name':'Boolean label visibility.',
        'annotation_name_gp':'None/native text style; fontsize points, col, fontface/fontfamily per collection contract.',
        'annotation_name_offset':'Nonnegative label distance in millimetres.',
        'annotation_name_rot':'None/native default or finite angle in degrees.',
        'annotation_name_side':'None/native default; top helper uses left/right, side helpers top/bottom. Reserves text space through ordinary collection layout.',
        'axis_param':'None or native axis dictionary: side, at, labels, labels_rot, gp, direction, facing. Left helper defaults direction=reverse; explicit normal restores an increasing Cartesian scale.',
        'kwargs':'Native bar options below; unknown options fail. Collection-only settings such as annotation_height belong to a separately constructed HeatmapAnnotation.'}
    CALLS[name]=('Return an ordinary annotation collection with one identity-bound size bar; it does not export until attached or saved. Counts are captured from m at construction.',contracts)
interval={key:value for key,value in MAKE.items() if key!='intervals'}
interval['data']='Nonempty mapping to compatible chrom/start/end DataFrames, or explicit unnamed start/end frames. Overlapping/adjacent input ranges reduce within chromosome/strand lanes; touching endpoints alone give no overlap.'
interval['max_segments']='Positive integer atomic-segment budget; default 1,000,000. Raising it is explicit.'
interval['max_membership_bytes']='Positive integer dense membership work budget in bytes; default 268,435,456. The endpoint sweep never expands to one entry per base.'
CALLS['make_interval_comb_mat']=('Build interval combination coverage through native endpoint sweep, returning a CombinationMatrix with canonical range provenance.',interval)

BAR_OPTIONS={
'colors':'Scalar colour, series-colour mapping or sequence. Use gp.fill or colors, not conflicting values.',
'bar_width':'Relative along-item thickness in (0,1], default .6.',
'ylim':'None/automatic or finite increasing numeric pair in measurement units.',
'baseline':'Finite scalar or min/max; zero by default. Nonzero baseline with stacked multiseries bars requires beside=True.',
'axis':'Boolean, True by default. axis_param configures visible axis.',
'border':'Boolean frame, False by default in UpSet helpers.',
'add_numbers':'Optional boolean alias overriding show_values.',
'show_values':'Boolean numeric labels; default False.',
'numbers_format':'None, Python numeric format specification or callable(value)->text.',
'numbers_gp':'Text style including fontsize in points and col/fontface/fontfamily.',
'numbers_rot':'Finite label angle in degrees.',
'numbers_offset':'Nonnegative label distance in millimetres; None uses native auto placement.',
'extend':'Finite nonnegative proportional axis-range extension or None.',
'background':'Boolean or native colour; True adds light grid context. Conflicts with background_color.',
'background_color':'Native band background colour when background is absent.',
'item_colors':'Per-source-item colours for a single bar series, bound to item IDs.',
'beside':'Boolean multiseries placement; helper data have only one series.',
'attach':'Boolean stack attachment setting; helper data have only one series.',
'show_legend':'Bar legend option; helper collection suppresses its legend by default.',
'which':'Optional row/column orientation, must agree with helper side.',
'height':'Native pixel thickness override; prefer helper height_mm/width_mm for physical sizes.',
'width':'Direct row-bar millimetre thickness; prefer helper width_mm and avoid conflicting height.',
'fontsize':'Native annotation fallback text size in points.',
'label':'Optional bar label override.'}


def reference():
    import tilesig as ts
    text=['# Set-overlap function reference','',
        'CombinationMatrix stores source membership separately from query bits and query measures. Construct validated objects with make_comb_mat or make_interval_comb_mat, then pass them to UpSet. All exports use the native rendering pipeline.','']
    inventory={}
    for name,(description,contracts) in CALLS.items():
        obj=ts
        for part in name.split('.'):obj=getattr(obj,part)
        signature=inspect.signature(obj);names=[k for k in signature.parameters if k!='self']
        assert set(names)==set(contracts),(name,names,list(contracts))
        inventory[name]=names
        printed=re.sub(r'<function (\w+) at 0x[0-9a-fA-F]+>',r'\1',str(signature))
        text.extend(['## '+name,'','```python',name+printed,'```','',description,'','| Parameter | Default | Accepted values and behaviour |','|---|---|---|'])
        for key in names:
            default=signature.parameters[key].default
            default='Required / variadic' if default is inspect.Parameter.empty else '`'+repr(default)+'`'
            text.append('| `'+key+'` | '+default+' | '+contracts[key].replace('|','&#124;')+' |')
        text.append('')
    text.extend(['## Forwarded size-bar options','','All three UpSet annotation helpers forward these native bar options. Physical helper dimensions and annotation-name settings are explicit parameters above. The side is fixed by the helper.','','| Option | Values and units |','|---|---|'])
    for name,value in BAR_OPTIONS.items():text.append('| `'+name+'` | '+value+' |')
    inventory['upset_annotations.forwarded_options']=list(BAR_OPTIONS)
    text.extend(['','## Attributes and indexing','','| Property / operation | Contract |','|---|---|',
        '| m.membership | Copied element-by-set source DataFrame. Treat as read-only; changing it manually invalidates stored counts. Interval row IDs refer to atomic source segments. |',
        '| m.matrix / np.asarray(m) | Copied zero-one query-bit matrix in stored orientation; values are selection bits, not measures. |',
        '| m.shape / len(m) | Oriented bit-matrix shape; len is its first dimension, not always number of queries. |',
        '| m.set_names / m.combination_names / m.counts | Convenience counterparts of set_name, comb_name and comb_size. |',
        '| m.mode / m.set_on_rows / m.T | Stored query rule/orientation; T returns transpose(). Treat rule/orientation metadata as read-only except through constructors/transpose. |',
        '| m[index] | Select combinations regardless of orientation: slice, positions (including valid negatives), boolean mask or code list. Query source membership remains. |',
        '| m[set_axis, query_axis] | Two-axis indexing follows orientation. Set selector must equal the original complete axis in original order; otherwise use subset_sets to recompute. Unknown names fail; indexing does not insert new empty sets/queries. |',
        '| plot.df | Displayed query-bit DataFrame with source IDs before final display-order resolution. No element-level records are stored here. |',
        '| plot.combination_matrix | Retained supplied source provenance. Use upset_source_matrix for an independent copy; display renaming/subsetting does not redefine its query semantics. |',
        '| plot.combination_sizes | Query measures aligned to displayed source query IDs (columns when sets are rows, rows otherwise); final display permutation can be queried after prepare. |',
        '| plot.upset_colors / plot.upset_queries | ID-bound colour dictionary and resolved query metadata. Highlights describe selected bit patterns, including overlapping-mode patterns. Query labels do not infer a key. |',
        '| Limits | distinct stores observed patterns and supports many sets; full query enumeration for intersect/union/normalization is capped at 20. Ordinary drawing does not mean-compress query bits. No outside identities are synthesized. |','',
        'Native annotation primitives, numeric companions, legends, object operations and drawing contexts retain their preceding chapter contracts. See the [annotation reference](ANNOTATION_REFERENCE.md), [composition reference](COMPOSITION_REFERENCE.md), and [decoration reference](DECORATION_REFERENCE.md).',''])
    return '\n'.join(text),inventory

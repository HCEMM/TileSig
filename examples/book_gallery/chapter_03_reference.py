"""Resolve annotation signatures and explicit/inherited option contracts."""
from pathlib import Path
import inspect
import json
import re

HERE=Path(__file__).resolve().parent
CONTRACTS={
'x':'Annotation data; items in rows. Series/DataFrame IDs bind sources; unnamed arrays/lists are positional. Family-specific scalar/series/sample-vector forms are explained below.',
'df':'Indexed metadata DataFrame or convertible tabular input; collection columns become named tracks.',
'col':'Continuous ColorMapping or categorical colour dictionary; collection form maps track names to mappings.',
'which':'row or column; orientation must agree with side and attached axis.',
'side':'top/bottom for column observations; left/right for row observations; omitted follows orientation.',
'na_col':'Colour for missing simple-cell values; independent of a category legend.',
'show_legend':'Boolean or collection-specific per-track sequence/name mapping; explicit bar legends default off.',
'show_annotation_name':'Boolean, per-track sequence or name mapping controlling printed headings.',
'border':'Band outline flag; collections also accept per-track booleans/name mapping.',
'annotation_name_gp':'Heading col/fontsize(pt)/fontface/fontfamily dictionary; vectors address tracks.',
'annotation_name_rot':'Finite heading rotation in degrees; scalar or track-wise vector.',
'annotation_name_offset':'Finite nonnegative heading offset in millimetres.',
'annotation_legend_param':'Known track-name to legend-keyword dictionary mapping.',
'simple_anno_size':'Positive mm thickness for simple bands; not a point/distribution band-size override.',
'annotation_height':'Column collection per-track mm sizes, scalar/sequence/name mapping; incompatible with row orientation.',
'annotation_width':'Row collection per-track mm sizes, scalar/sequence/name mapping; incompatible with column orientation.',
'gap':'Collection track gaps or linked-panel gaps in mm; horizon gap separates item slots. TextBox/other class units follow its own table.',
'annotation_label':'Printed headings as scalar, sequence or track-name mapping; internal track names remain stable.',
'annotation_name_side':'Row headings top/bottom; column headings left/right, scalar or per-track values.',
'height':'Collection: positive total mm thickness. Direct modern track: nonnegative canvas pixels, None uses native sizing. TextBox does not use this option.',
'width':'Collection: total row mm thickness. Modern row-track alias: positive mm and conflicts with native height, where supported.',
'gp':'Explicit family graphical parameters; accepted col/fill/lwd/text properties and units are explained per family.',
'annotation_name_align':'Boolean; align the name positions of the active tracks in a collection.',
'discrete_palette':'Native named/list palette for unmapped simple categories; explicit category mappings remain preferable for stable meaning.',
'fontsize':'Direct track font size in canvas pixels; None uses native sizing. gp fontsize is physical points instead.',
'label':'Internal track name; collection attachment supplies its named keyword when the object has no label.',
'color':'Base drawing colour used when a relevant gp col/fill is not supplied.',
'axis':'Boolean; draw the family numeric value axis where it has meaningful geometry.',
'axis_param':'Axis dictionary: at, labels, labels_rot, gp, side, facing, direction; orientation-specific sides.',
'pch':'Native point symbol or cycling symbol vector; 0-6/15-25 and named common symbols. Simple tracks also allow missing entries.',
'pt_size':'Positive physical mm marker size for simple-cell overlays.',
'pt_gp':'Independent point col/fill/lwd dictionary; units follow simple-overlay versus modern-family contract.',
'zoom':'Boolean; empty bands equalise their displayed slice panels and reserve 35 percent for correspondence lines.',
'groups':'Group vector/Series; omitted block groups use displayed slices. Grouped text uses align_to instead.',
'n':'Nonnegative total item count, required for integer mark/link/index-group positions.',
'align_to':'Block/link/textbox: non-overlapping named ID/index groups; numeric bars: left/right/numeric zero alignment. See family contract.',
'labels':'Block display mapping/sequence/False; mark labels parallel at; axis label strings parallel tick positions.',
'colors':'Block: group-to-colour mapping. Bars: scalar/sequence/component mapping. SimpleAnnotation: category colour mapping.',
'panel_fun':'Callable(AnnotationPanel) appending portable drawing primitives; return value ignored.',
'labels_gp':'Text gp dictionary; supported col/fontsize(pt)/fontface; mark text may also use the inherited scalar fontfamily.',
'labels_rot':'Finite label rotation; mark/block labels use counterclockwise degrees, axis uses its native degree convention.',
'labels_offset':'Block: cross-band fraction. Numeric labels: nonnegative millimetres.',
'labels_just':'Named or local text justification for block labels.',
'image':'One local path/Pillow image per item; missing entries reserve blank image slots.',
'space':'Image margins in mm: scalar or top/right/bottom/left four-vector, nonnegative.',
'ylim':'Increasing finite two-value range for a value axis; None infers native data limits.',
'radius':'Points: nonnegative canvas-pixel marker radius overriding size.',
'size':'Points/boxplot markers: positive mm diameter. Linked panels: positive mm scalar or per-group sizes. Utility resize uses mm band allocation.',
'extend':'Points/boxes: nonnegative padding fraction on inferred or explicit ranges. Bars: padding on inferred or explicit ranges; baseline extremes and fraction stacks have specific rules. Marks: mm. Links: one/two nonnegative outer fractions.',
'background':'Family background flag/alias: point grid boolean; bar boolean grid or colour alias. See explicit constructor and conflict rules.',
'linewidth':'Native canvas-pixel line width; gp lwd can supply the relevant vector of line styles.',
'add_points':'Boolean; boxplots overlay deterministic samples; lines overlay item points, default follows smooth when omitted.',
'smooth':'Boolean selecting the native local quadratic fit; does not imply error bars or a new input dataset.',
'beside':'Boolean: matrix bar components adjacent instead of stacked.',
'bar_width':'Positive item-slot fraction in (0,1]; slice-summary/bar/numeric objects use this geometry.',
'baseline':'Bars: finite scalar, min or max. Multicomponent stacked bars require zero baseline.',
'show_values':'Retained value-label flag; explicit add_numbers controls bar labels when supplied.',
'background_color':'Bar background colour/alias; an omitted sentinel preserves the native default.',
'item_colors':'Source-ID-bound colours for single-series bars; rejected for several component columns.',
'numbers_format':'Bar scalar callable(value) or Python format specification string.',
'add_numbers':'Optional explicit boolean selecting bar value labels.',
'attach':'Boolean selecting attached beside-bar geometry; retained native default when omitted.',
'numbers_gp':'Bar number col/fontsize(pt)/fontface/fontfamily dictionary.',
'numbers_rot':'Finite bar-number rotation in degrees.',
'numbers_offset':'Explicit nonnegative mm offset from the endpoint; omitted styled labels fit within the band. Explicit zero preserves endpoint centring.',
'box_color':'Default numeric box fill; gp fill can override in the modern sample path.',
'whisker_color':'Default box/whisker stroke colour.',
'outlier_color':'Default colour for unstyled outlier points.',
'width_frac':'Positive box width as a fraction of an item slot, at most 1.',
'show_outliers':'Boolean selecting displayed outlier observations; outline is the explicit alias.',
'outlier_radius':'Nonnegative native canvas-pixel outlier radius; retained auto resolves to 1.5 in modern boxes.',
'outline':'Boxplot alias for show_outliers, never both; slice summary forwards outlier visibility.',
'box_width':'Modern boxplot alias for width_frac; slice-summary box fraction directly.',
'bins':'Positive equal-width histogram bin count when explicit boundaries are omitted.',
'n_breaks':'Histogram boundary count; creates n_breaks-1 bins and takes precedence over bins.',
'xlim':'Increasing finite sample/support range; None infers the family sample domain.',
'breaks':'Increasing finite explicit histogram boundary vector, length at least two.',
'right':'Boolean histogram closed-side convention; False uses left-closed bins.',
'include_lowest':'With right=True, include the first lower edge. With right=False, the final upper edge is always included and this flag has no effect.',
'type':'Density encoding: lines, violin or heatmap.',
'bandwidth':'Positive KDE factor for varying samples; singleton/constant fallback sigma in data units. None uses the native rule.',
'max_density':'Positive fixed reference maximum for density amplitude; None resolves across supplied items.',
'heatmap_colors':'Density-strip palette sequence containing at least two colours.',
'joyplot_scale':'Positive density-lines amplitude multiplier; non-line modes only permit omitted/1.',
'scale':'Joyplot: positive ridge-overlap factor. Standalone axis: increasing finite two-value domain.',
'transparency':'Joyplot transparent fraction in [0,1]; native opacity is 1 minus this value.',
'bands':'Horizon fold count, integer 1-4096, default 3; conflicts with a different n_slice.',
'positive':'Default positive horizon-band colour.',
'negative':'Default negative horizon-band colour.',
'n_slice':'Horizon alias for bands; positive integer, at most 4096.',
'slice_size':'Positive horizon amplitude units per fold, after optional normalisation; fold budget remains enforced.',
'normalize':'Boolean; horizon traces divide each item by its own finite absolute maximum.',
'negative_from_top':'Boolean; flips the vertical origin of negative horizon folds.',
'rot':'Finite clockwise native text rotation in degrees.',
'just':'Named text justification (left/right/top/bottom/centre/center) or two-number local pair.',
'offset':'Older anno_text location alias; explicit location wins.',
'location':'Finite cross-band fraction, row left-to-right / column bottom-to-top; caller reserves overflow space.',
'rg':'Increasing finite bar range in original data units; x_convert also transforms these endpoints.',
'formatter':'Callable(scalar) returning display text; conflicts with vector labels_format.',
'x_convert':'Callable(private numeric vector) returning same-length finite numeric bar values; labels retain original values.',
'labels_format':'Callable(private numeric vector) returning same-length label sequence; conflicts with formatter.',
'bg_gp':'Numeric-bar background fill/col/lwd dictionary; shape stroke uses the native family unit.',
'round_corners':'Boolean rounded background; numeric bar radius is mm, TextBox radius r is dimensionless.',
'r':'Numeric bar: nonnegative corner radius in mm. TextBox: dimensionless fraction in [0,.5].',
'internal_line':'Optional boolean selecting correspondence lines inside linked panels.',
'graphics':'Category-to-callable drawing mapping; conflicts with panel_fun. Keys must be hashable.',
'at':'Mark source IDs or zero-based integer positions; axis tick vector in measurement units.',
'avoid_overlap':'Boolean bounded alignment for mark labels; sufficient physical space is still required.',
'lines_gp':'Retained mark leader col/lwd dictionary, used as fallback when link_gp omitted.',
'link_gp':'Leader/correspondence col/lwd dictionary; marks and explicitly sized link panels use physical points, unsized legacy links use canvas pixels.',
'padding':'Marks: nonnegative mm around labels. TextBox: nonnegative point padding with 1,2 or4 values.',
'link_width':'Nonnegative mm correspondence depth for row link/grouped notes and mark leaders.',
'link_height':'Nonnegative mm correspondence depth for column links/marks; rows use link_width.',
'text':'TextBox scalar/segment sequence, or group-to-note mapping for grouped annotations.',
'by':'Grouped note placement: anno_link or anno_block.',
'background_gp':'TextBox/background fill/col/lwd dictionary; TextBox lwd is points.',
'max_width':'Positive mm content width for native wrapping; unbreakable words can enlarge a TextBox.',
'word_wrap':'Boolean word wrapping within measured TextBox content width.',
'max_groups':'Positive integer budget for grouped boxes/displayed runs.',
'overflow':'Grouped textbox crowding policy: warn or error; a box taller than its whole slice always errors.',
'agg':'Item summary aggregation: mean, median, min, max or sum; retained implicit bars use their own existing aggregation path.',
'show_labels':'Boolean controlling numeric text on an item-summary track.',
'line_space':'Nonnegative physical points between TextBox lines.',
'text_space':'Nonnegative physical points between TextBox text segments.',
'first_text_from':'TextBox line origin: top or bottom.',
'add_new_line':'Boolean placing each TextBox text segment on a new line.',
'labels_rot':'Finite family-specific label rotation in degrees; axis/mark/block conventions described per section.',
'facing':'Axis tick/label placement: inside or outside.',
'direction':'Axis value direction: normal or reverse.',
'color_mappings':'ColourAnnotation column-name to continuous ColorMapping inputs.',
'cmap':'Native named/list categorical palette fallback for unmapped levels.',
'plot_color':'Retained implicit matrix-derived bar colour.',
'force_zero':'Retained implicit bar range includes zero when enabled.',
'show_border':'Retained implicit bar band-border flag.',
'border_color':'Retained band-outline colour; None resolves through native defaults.',
'border_width':'Retained native canvas-pixel band-outline width.',
'element_border':'Boolean simple-cell/retained element outlines.',
'element_border_color':'Simple-cell outline colour; None follows the heatmap element style.',
'element_border_width':'Simple-cell outline width in canvas pixels for this retained direct option.',
'box_data':'Retained implicit BoxplotAnnotation box-data input instead of owning-matrix derivation.',
'border_padding':'Retained implicit boxplot border clearance in native pixels.',
'whisker_padding':'Retained implicit boxplot whisker clearance in native pixels.',
'inner_spacing':'Retained implicit boxplot internal spacing in native pixels.',
}

FAMILIES={
 'HeatmapAnnotation':'HeatmapAnnotation','anno_simple':'anno_simple','EmptyAnnotation':'EmptyAnnotation',
 'BlockAnnotation':'BlockAnnotation','ImageAnnotation':'ImageAnnotation','PointsAnnotation':'PointsAnnotation',
 'LinesAnnotation':'LinesAnnotation','StackedBarAnnotation':'StackedBarAnnotation',
 'DistributionBoxplotAnnotation':'DistributionBoxplotAnnotation','HistogramAnnotation':'HistogramAnnotation',
 'DensityAnnotation':'DensityAnnotation','JoyplotAnnotation':'JoyplotAnnotation','HorizonAnnotation':'HorizonAnnotation',
 'TextAnnotation':'TextAnnotation','NumericAnnotation':'NumericAnnotation','CustomAnnotation':'CustomAnnotation',
 'MarkAnnotation':'MarkAnnotation','ZoomAnnotation':'ZoomAnnotation','TextBox':'TextBox',
 'GroupedTextboxAnnotation':'GroupedTextboxAnnotation','SummaryAnnotation':'SummaryAnnotation',
 'SliceSummaryAnnotation':'SliceSummaryAnnotation','AnnotationAxis':'AnnotationAxis',
 'ExpressionAnnotation':'ExpressionAnnotation','BoxplotAnnotation':'BoxplotAnnotation'}

OPERATIONS=['get_annotation_names','get_annotation','nobs','subset_annotation','rename_annotations',
 'concat_annotations','attach_annotation','draw_annotation','annotation_size','resize_annotation',
 'get_color_mapping_list','get_legend_param_list','draw_annotation_legend']


def _default(value):
    if value is inspect.Parameter.empty:return 'Required'
    if type(value) is object:return 'Not supplied (native default)'
    return '`'+repr(value).replace('|','&#124;')+'`'


def _signature(value):
    return re.sub(r'<object object at 0x[0-9a-fA-F]+>','NATIVE_DEFAULT',str(inspect.signature(value)))


def reference():
    import tilesig as ts
    from tilesig.annotations_extra import _Track
    from tilesig.slice_summary import SliceSummaryAnnotation
    text=(HERE/'chapter_03_reference.md').read_text()
    def resolve(name):
        value=ts
        for part in name.split('.'):value=getattr(value,part)
        return value
    def signature(match):
        name=match[1];return '```python\n'+name+_signature(resolve(name))+'\n```'
    text=re.sub(r'\{\{signature:([^}]+)\}\}',signature,text)
    inventory={}
    def table(name):
        value=SliceSummaryAnnotation if name=='SliceSummaryAnnotation' else _Track if name=='_Track' else resolve(name)
        parameters={};chain=value.__mro__ if inspect.isclass(value) else [value]
        # Shared _Track options are documented once; private/base constructor
        # arguments are not implied to pass through a stricter derived class.
        for cls in chain:
            if cls in (list,object):break
            if cls is _Track and name!='_Track':break
            if cls.__name__=='AnnotationBase' and name not in ('SimpleAnnotation','ColorAnnotation','ExpressionAnnotation','BoxplotAnnotation'):break
            for p in inspect.signature(cls).parameters.values():
                if p.kind not in (p.VAR_POSITIONAL,p.VAR_KEYWORD):parameters.setdefault(p.name,p)
        if name=='GroupedTextboxAnnotation':
            for p in inspect.signature(ts.TextBox).parameters.values():
                if p.name!='text':parameters.setdefault(p.name,p)
        if name in ('MarkAnnotation','BlockAnnotation'):parameters.pop('x',None)
        if name in ('NumericAnnotation','SummaryAnnotation'):parameters.pop('ylim',None)
        if name in ('MarkAnnotation','TextboxAnnotation'):
            for key in ('just','offset','location'):parameters.pop(key,None)
        if name=='JoyplotAnnotation':parameters.pop('joyplot_scale',None)
        if name=='SummaryAnnotation':
            for key in ('x_convert','labels_gp','labels_format','labels_offset','bg_gp','bar_width','round_corners','r','align_to'):parameters.pop(key,None)
        effective_defaults={
            'NumericAnnotation':{'extend':0,'axis':False,'border':False},
            'SummaryAnnotation':{'extend':0,'axis':False,'border':False},
            'JoyplotAnnotation':{'border':False},
        }.get(name,{})
        for key,default in effective_defaults.items():
            if key in parameters:parameters[key]=parameters[key].replace(default=default)
        rows=['| Parameter | Effective default | Accepted value / meaning |','|---|---|---|']
        for key,p in parameters.items():
            if key not in CONTRACTS:raise ValueError('Undocumented annotation option: '+key)
            rows.append(f'| `{key}` | {_default(p.default)} | {CONTRACTS[key]} |')
        inventory[name]=list(parameters)
        return '\n'.join(rows)
    text=re.sub(r'\{\{parameters:([^}]+)\}\}',lambda m:table(m[1]),text)
    text=text.replace('{{common_track_parameters}}',table('_Track'))
    text=text.replace('{{slice_summary_signature}}','```python\n'+SliceSummaryAnnotation.__name__+_signature(SliceSummaryAnnotation)+'\n```')
    text=text.replace('{{operations}}','\n\n'.join('```python\n'+name+_signature(resolve(name))+'\n```' for name in OPERATIONS))
    assert '{{' not in text
    return text,inventory

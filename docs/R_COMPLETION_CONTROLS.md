# Additional R-like controls in the native engine

Development checkpoint: 2026-11-10. These controls extend TileSig’s native
renderer and SVG/PDF exports. They do not require R at runtime.
They preserve native numerical/data/configuration defaults. Full R semantic or
pixel equivalence is not claimed. The previously distributed colleague ZIP is a
frozen older build; consult the validation report before sharing newer artifacts.

## Heatmap layout, raster and dendrogram

- `Heatmap(..., heatmap_width=95, heatmap_height=75)` constrains the measured
  heatmap component envelope in **millimetres**. It includes body, names, titles,
  annotations/axes and dendrograms, excluding external legends and canvas
  padding. Body `width`/`height` keep their original meaning. Conflicting body
  constraints, autoscale, incompatible shared composition axes and infeasible
  totals raise. Layout solves native font/annotation measurements, not R pixels.
- `raster_quality=2` doubles embedded body sampling dimensions while keeping the
  requested canvas/DPI. `raster_resize_mat=True` aggregates two-dimensional
  source bins with a NaN-aware mean before colors are mapped; a callable receives
  a private numeric bin and must return a numeric scalar. The `"area"` mode
  weights values by their fractional overlap with each output pixel.
  These controls preserve the stored data, clustering and IDs. They use the
  native raster mode and its allocation guards, and are available through
  Heatmap, SourceHeatmap and the pheatmap wrapper.
- Reduction uses disjoint ceil-ended bins. The installed R2.25.3 reference has
  a column-end indexing defect and only aggregates the first selected column;
  this implementation uses the intended two-dimensional bins. Its existing
  omitted compression/resampling rules remain unchanged.
- `show_parent_dend_line=True` requests the full child/parent display with a
  dashed boundary when supported. Categorical splits construct a private display
  tree using native child trees and correlation/average parent profiles. The
  existing linkages and orders are preserved. Explicit numeric-cut separators are a native extension
  beyond R. Unsupported compression/nonhierarchical/undefined correlation cases
  reject. Native ordering may produce crossing display branches; it is retained.

## Label fonts and annotation names

`pheatmap(..., fontfamily_row='DejaVu Serif', fontfamily_col='DejaVu Sans')`
controls measured per-axis glyphs and all native export sinks. Families must be
installed; unavailable families use the existing warned fallback. SVG references
font families, while PDF uses the native font resolver/embedding. Font metrics
are platform dependent. Existing common-family and font-size/face controls stay.

`HeatmapAnnotation(..., annotation_name_align=True)` aligns visible non-simple
track names within their originating collection and name side. Effective
name offsets and axis clearance are included. Hidden/empty names and simple
color tracks are excluded; separate collections retain independent spacing.
The intended symmetric four-side policy is used rather than a local R top-side
indexing typo. Copies/subsets resolve their current member set dynamically.

## Concrete annotation positioning

- `anno_text(x, just=..., location=.25)`: location is a numeric fraction across
  the annotation band, row left-to-right / column bottom-to-top. `offset` is
  its deprecated alias; explicit location wins. `just` accepts left/right,
  top/bottom, center/centre, horizontal/vertical pairs or numeric x/y fractions.
  Anchoring uses measured glyph dimensions and the rotated local text frame.
  Column named justification also applies the R font-height position correction.
  Omitted location/just preserve native centered text; `rot` retains native
  clockwise canvas degrees. Arbitrary outside-band anchors do not enlarge
  automatic track thickness. Specialized mark/textbox tracks reject these new
  inherited controls because they have separate positioning algorithms.
- `anno_image(images, space=1)`: reserves **1mm on every item-slot edge**,
  fits each image preserving aspect ratio, and rejects an erased slot. Omitted
  native margin is 0mm; R defaults to 1mm.
- `anno_block(..., labels_offset=.25, labels_just='left')`: offset is a band
  fraction and justification changes actual rotated glyph placement. The
  existing `labels_rot` retains counterclockwise R-style degrees.

## Bars, numeric labels and curves

`anno_barplot(x, baseline='min', extend=.1, beside=True, attach=False,
add_numbers=True, numbers_gp={'col':'red','fontsize':8}, numbers_rot=30,
numbers_offset=2)` exposes actual baselines, padding, separated series and styled
number glyphs. `numbers_offset` is mm, gp fontsize/lwd are points and rotation is
counterclockwise. Scalar bars extend from baseline to observed endpoints; beside
matrix entries are lengths from baseline. Nonzero baselines on stacked matrix
bars reject. Omitted extension/attach/number placement retain native defaults,
including joined beside bars and centered numbers, which differ from R.

Row `width` sets physical mm thickness and conflicts with native canvas-unit
`height`; column width requests reject. Independent `gp['col']`/`gp['lwd']`
control actual raster bar outlines; their footprints are inset native pixels.
Boolean background=True draws real grey/white item and numeric-tick grids beneath bars; color strings are a fill-only native extension.
Implicit `anno_barplot(None, ...)` retains its matrix-derived aggregation and
only accepts its documented ExpressionAnnotation controls. Unsupported explicit-
data-only options now raise instead of being discarded.

`anno_lines(x, smooth=True, pt_gp={'col':'red'})` fits direct local quadratic
curves with tricube weights, span .75 and 100 prediction points per finite run.
Markers default on when smooth is explicit; `add_points=False` disables them.
Separate marker gp supports col/fill/lwd with original-ID or series binding.
The native direct local fit is not numerically identical to R's interpolated
loess surface. Existing split and missing-value runs are never bridged.

`anno_numeric` offers explicit `x_convert` and `labels_format` copied-vector
callbacks, labels_gp/bg_gp, labels_offset (mm), bar_width (item fraction),
round_corners, r (mm), and align_to ('left', 'right' or numeric0). Native item
means are the values; labels describe original values before transformation.
Transforms also apply to rg endpoints and must return finite same-size numeric
vectors for finite inputs. Rounded bars are real native polygon geometry.
The omitted renderer stays unchanged. Transformed/aligned numeric bars reject
inherited point-axis requests with mismatched scale. Specialized summary tracks
reject new controls they cannot render. R grid units/expressions are not accepted.

## Folded amplitudes and categorical mappings

`anno_horizon(samples, n_slice=2, normalize=True, negative_from_top=True,
slice_size=.5, gap=.2, gp={'pos_fill':'red','neg_fill':'blue'})` controls native
folded-amplitude strips. n_slice aliases bands with conflict checking; slice_size
uses amplitude units after optional per-item normalization. Gap is mm between
item slots. Sign colors follow original IDs. Excessive fold counts and item-
erasing gaps reject. Explicit normalization/slice_size gives a cross-band axis
in folded amplitude units; the omitted axis policy remains native.

The compact sample-tile algorithm is intentionally preserved. R instead draws
interpolated area polygons across a time axis and uses LAB sign-color ramps.
Native opacity folding, item orientation and defaults (shared scale, 3bands,
no normalization) therefore differ. These differences are not hidden behind an
R-equivalence status.

`ColorMapping(levels=['A'], colors=['red'], full_col={'A':'red','B':'blue'})`
maps B as well as A without adding B to the default visible legend. Explicit
legend at may select B. The categorical superset is copied independently and
must cover visible levels; continuous mappings and col_fun conflicts reject.
full_col determines mapping colors. Existing defaults and NA handling remain.

## Evidence and remaining work

Focused test logs, red/green regressions, source snapshots, independent review
and actual selected R4.3.3/ComplexHeatmap2.25.3 fixtures live in
`validation/r_completion_2026-11-10/`. Those fixtures establish selected numeric
contracts, not all1023historical formal semantics. See its PROGRESS.md and
AUDIT_REVIEW.md for the exact active checkpoint and additional genuine gaps.
Documentation/signature agreement alone never marks a control implemented.

## Continued annotation completion

All native `_Track` row annotation factories accept `width` as positive mm,
conflicting with canvas-unit `height`. Column width requests and legacy style
reject. Existing collection sizing/resize operations remain available.

Points and lines accept boolean `background` and draw real grey/white grids
behind marks, including with `axis=False`. Grids stay inside each split panel.
Boxplots accept `outline`, `box_width`, `add_points`, `pch`, physical-mm `size`
and `pt_gp` color/fill/line width. Outline suppression also changes inferred
limits. Added observations use deterministic native offsets, preserving random
state and original Tukey statistics; R uses random jitter.

Zoom/link `link_height` controls column connector depth in mm; `extend` supplies
one/two proportional end extensions of the original span, with layout reservation.
Explicit `internal_line` switches real grouped connector outlines between closed
and open at the panel edge. Fragmented source selections remain separate runs.
Omitted controls preserve the original individual connector lines.

Density `joyplot_scale` changes line-profile amplitude, keeping the estimator
and source values; scaled profiles clip at their split panel boundary. The
control applies to `type='lines'`; other types reject non-neutral values.

`anno_customize(values, graphics={'A': draw_a, 'B': draw_b})` calls the selected
Python function with an AnnotationPanel carrying final box geometry, names and
values. Missing mappings render nothing. The mapping is privately captured;
`graphics` and `panel_fun` conflict. Callback signatures use native contexts,
not R grid-unit arguments or expressions.

## 2026-11-11 continuation: fonts, direct sizes and empty-slice zoom

Native `_Track` annotations accept scalar `gp={'fontfamily':'DejaVu Serif'}`.
Text, multiline text, marks, blocks, numeric labels and callback context text
use the resolved family; text thickness, collision spacing and justification
use the same metrics. This controls glyph text, not collection annotation names
or independent axis labels. Nonempty scalar names are required; per-item family
vectors and labels_gp-specific family overrides are not supported here. Missing
installed families use the existing native resolver/fallback. Omitted settings
retain previous glyph/default behavior. Custom raw SVG writes remain user-owned.

`anno_simple(..., simple_anno_size=9)` sets band thickness in physical mm on
either axis; `width=9` is a row-only alias. Aliases conflict with one another and
with explicit `height`. The existing direct `height` still uses canvas units.
Physical aliases require complexheatmap style; legacy style rejects them explicitly.
Collection sizing/resize remains authoritative when explicitly supplied. This
is a native unit adaptation, not acceptance of R grid unit objects.

`anno_empty(zoom=True, border=True)` makes split panels equal in along-axis
length, retaining the total track thickness and split gaps. The native layout
uses 35% of the band for correspondence lines and 65% for empty panels. All four
sides retain float dimensions, including bands narrower than one pixel. No
global R viewport/decorate_annotation state is created. Omitted/False zoom
retains original geometry. This is a portable native zoom adaptation, not a
claim of R default or pixel equivalence.

The native `anno_summary()` default remains per-item aggregation. Use explicit
`mode='slice'` for automatic categorical proportion / numeric Tukey-box selection
within a one-column/row owning heatmap. `bar_width`, `box_width`, `outline`,
`axis`, `axis_param`, `border`, `ylim`, `gp` follow that actual implementation.
`extend`, `pch`, `size` and direct `width` in slice mode reject; use supported
track/collection sizes and explicit drawing controls. Categorical slices use
heatmap colors and reject numeric-only gp/ylim overrides.

There is no literal S4 `AnnotationFunction`/`SingleAnnotation` constructor.
Native factories, collections and callbacks provide explicit replacements.
Callback contexts carry final canvas geometry, source identifiers and aligned
values; generic `n`, `data_scale` and `subset_rule` are not accepted. Explicit
x/align_to and source-ID lookup replace captured-array subset rules. Arbitrary
Python closure state stays caller-owned. R native-grid decoration and imported
environments are outside the engine contract, not silently simulated.

Current evidence: validation/r_audit_closure_2026-11-11/. Its formal-decisions.json
records all 70 formals of six selected constructor interfaces with explicit
source/test boundaries. The historical 210-symbol/1023-formal register remains
complete as an inventory, not as a proof of full R semantics. The original
185-symbol/718-formal wider review gap remains open.

## Collection and pheatmap completion (2026-11-11)

HeatmapAnnotation border and show_legend accept a Boolean scalar, a vector with
one entry per track in complete collection order, or a mapping keyed by native
track labels. Unknown names, wrong lengths and non-Boolean values (including
explicit None) reject. Scalar show_legend=True preserves an already-hidden
native track; explicit vectors/maps can enable it. Scalar border=False retains
an existing track's explicit border; map/vector False can disable it. border=True
now draws real native outer borders per split, separate from per-cell gp grids.
Caller track objects are privately copied. Arbitrary custom tracks need a native
border flag; R SingleAnnotation/S4 wrapper semantics are not embedded.

An explicit collection na_col changes missing colors in categorical and numeric
tracks; numeric mappings are privately copied with their specialized classes
retained. Omission preserves an existing mapping/track NA choice, including a
custom NA color. Explicit na_col='grey' still overrides a custom choice, but the
native grey alias remains #808080; R's grey is #BEBEBE. Use hex for exact colors.
Existing body NA defaults are unchanged. Annotation_name_gp accepts fontfamily
as a scalar or vector per track; actual glyphs and bold/italic layout use the
same resolved family. Default common-family behavior remains.

pheatmap annotation_legend maps can contain names from both axes. Unknown names
reject against the union, then each collection receives its relevant subset.
Types/Boolean elements validate even when no annotations are supplied, as does
drop_levels. The optional None wrapper default means leave native defaults;
None is not an accepted explicit collection border/show_legend value.

Native side/which contradictions reject. Fixed/flexible R sizing, name dispatch,
grid units and silent device lifecycle remain explicit boundaries. pheatmap
width/height kwargs retain native body mm, not R page inches. No blanket formal
status promotion follows these focused behavior tests.

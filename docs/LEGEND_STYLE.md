# Continuous legends with full-width marker bands

The colour scale has 256 equal steps. Each default marker is an opaque light-gray band six steps thick that spans the cross-section of the colour bar. Markers are horizontal on a vertical bar and vertical on a horizontal bar. The default is `#e6e6e6ff`, rendered as `#e6e6e6` in native exports. The band spans the bar without a separate length setting, and labels sit beside the bar without diagonal connectors.

Five colour steps sit outside each endpoint band. With six-step bands, the endpoint centres are at steps 8 and 248, and the middle centre is at 128. Automatically selected panels with three or five ticks are symmetric. Set thickness in colour steps with `tick_thickness` and colour with `tick_color`. A fixed step count gives a thickness proportional to the physical bar length, independent of DPI. A thickness of zero hides the markers.

## Positions, colour, and thickness

```python
heatmap_legend_param = {
    'tick_color': '#e6e6e6ff',
    'tick_thickness': 6,
    'tick_positions': [0, 0.2, 0.55, 0.85, 1],
    'label_format': '.2f',
}

plot = Heatmap(data, heatmap_legend_param=heatmap_legend_param)
```

Optional `tick_positions` takes one to five distinct finite values in the interval [0, 1], with at most three decimal places. Zero and one mark the extreme permitted positions, with a five-step margin outside each band. Use 0.5 for the centre. Positions run from bottom to top on a vertical legend and from left to right on a horizontal one. For example, `[0.1, 0.5, 0.9]` places three interior bands and `[0.75]` places one. The supplied order is retained.

The positions specify relative locations on the bar. Numeric labels are derived from the colour scale at those locations. Use `at` for explicit numeric values. `at` and `break_dist` are alternatives to `tick_positions`, and combining them with relative positions raises an error. `labels` and `label_format` also work with relative positions. Colour sampling and labeling use the same coordinate map.

`tick_thickness` takes a nonnegative number of colour steps. The largest band that fits between the two margins is 246 steps. The earlier `tick_width` override takes points and is mutually exclusive with `tick_thickness`. Full-width bands are the normal rendering. An explicit legacy `tick_length` requests inward ticks from both sides in millimetres. Leave it unset for full-width bands. `tick_length=0` hides markers.

## Automatic values and label styling

The automatic choice retains three or five rounded labels.

- A range of −3.2 to 3.2 uses −3, −1.5, 0, 1.5, and 3.
- A range of −2.5 to 2.5 uses −2.5, 0, and 2.5.
- A range of −2.06 to 2.06 uses −2, −1, 0, 1, and 2.

The outer rounded labels align with the centres of the endpoint bands. If the original range extends past those values, the original endpoint colours remain in the short end segments. The main labeled portion is proportional to value. Explicit uneven values and distances supplied through `at` and `break_dist` retain their requested placement.

`label_format` takes a Python numeric format specification, such as `.1f`, `.2f`, or `.3g`. Explicit `labels` take precedence, for example `labels=['−3.00', '0.00', '3.00']`. Use vector-valued `labels_gp` to emphasize an individual tick.

```python
heatmap_legend_param = {
    'tick_positions': [0, 0.5, 1],
    'labels_gp': {
        'fontface': ['plain', 'bold', 'plain'],
        'col': ['black', '#7A3E00', 'black'],
    },
}
```

## Sizing and shared use

The renderer retains the R-derived default of a 1 mm label gap, 10 pt title and label fonts, and a 2 mm title gap. The vertical bar is sized to at least 21.1 mm and to the total label height plus 6 R points per interval. The horizontal bar is sized to the total label width plus 2.1 mm per label. Explicit dimensions remain supported, subject to the label-based minimum in the vertical direction.

The same parameters work in `Legend(...)`, `color_mapping_legend(...)`, `heatmap_legend_param`, and `annotation_legend_param`. Dense labels use a separate text band and retain their value positions. Categorical and point-size legends use their own keys.

These markers use the existing colour mapping, LAB/RGB/sRGB interpolation, data lookup table, and full data range. TileSig draws them through its own OpenCV/NumPy and native PNG, PDF, and SVG paths. This feature uses TileSig's marker rules. `full_R_parity=False`. A separate appearance audit of all callable functions remains planned.

## Discrete legends with gray borders and Set1

Colour keys have a `#e6e6e6ff` border by default. With `row_gap=0`, the outside edges of adjacent painted borders meet. The title aligns with the left edge of the keys. Set `border=False` to hide the border or supply a colour such as `border='#123456'`. Set stroke width in points, for example with `legend_gp={'lwd': 1}`. The same edge alignment applies in vector output. The measured and exported scene includes the whole border. Point, line, and boxplot keys retain their own marks.

The discrete layout follows the structure of R ComplexHeatmap's `discrete_legend_body`.

- `ncol` sets the number of columns and `nrow` sets the number of rows. An explicit `nrow` determines the columns required. Empty trailing rows or columns are dropped.
- `by_row=False` fills columns first. A, B, and C go in the first column, followed by D, E, and F. `by_row=True` fills rows first.
- Each row is at least as tall as its colour key and its full border. Otherwise use the height of the tallest label plus 4 R points. The key fills the row and may become rectangular beside a taller or multiline label.
- The default label gap is 1 mm, the column gap is 2 mm, and the row gap is zero. The explicit `gap` override is retained. Set `row_gap` and `column_gap` separately when needed.
- Use `nrow=1` for a single row of keys. As in R, `direction='horizontal'` on its own retains the discrete layout.
- `packLegend(..., max_height=...)` wraps into another column at the height limit. A horizontal pack wraps into another row at `max_width`. The native size limit and automatic wrapping for large discrete legends still apply.

```python
Legend(labels=['A', 'B', 'C', 'D'], title='Group')  # Set1 with a gray border
Legend(labels=list('ABCDEFGHI'), title='Group', ncol=3, by_row=True)
Legend(labels=['A', 'B', 'C'], discrete_palette='Set2', border='#e6e6e6ff')
```

The default discrete palette starts with the nine standard ColorBrewer Set1 colours in their original order. For more categories, TileSig extends the palette with deterministic hues that avoid repeating colours already assigned. Select another named palette or supply a list with a colour for every category. Explicit colour lists or mappings and `legend_gp` fills take precedence. Use `discrete_palette='legacy'` to retrieve the previous TileSig colours.

```python
Legend(labels=['A', 'B'], discrete_palette='Set2')
Heatmap(categorical_matrix, col='Set2')
Heatmap(categorical_matrix, col={'A': '#123456', 'B': '#cc6600'})
HeatmapAnnotation(Group=groups, discrete_palette='Set2')
SimpleAnnotation(df=group_frame, cmap='Set2')
anno_simple(groups, cmap='Set2')
ht_opt(discrete_palette='Set2')  # Select a palette for future automatic assignments.
ht_opt(RESET=True)               # Restore the built-in Set1 default.
```

An annotation captures its palette when created. Later global changes affect subsequent annotations. The legend and annotation track share the same colour assignment. The common default also applies to automatic barplot and OncoPrint category colours, with explicit colours taking precedence. Continuous legends keep their existing colour mapping and gray marker bands.

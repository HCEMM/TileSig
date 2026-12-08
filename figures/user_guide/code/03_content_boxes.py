"""Three linked boxes beside the heatmap contain a text summary, a native line plot of the middle row group and an embedded synthetic thumbnail. Each box has its own background, border and internal layout. Follow the complete example to replace the text, draw another small plot or insert your own image.
Uses existing anno_link panels and DrawingContext primitives. Panel groups refer to row identifiers, so the summary follows the selected rows. DrawingContext positions are local fractions with a top-left origin; font sizes and stroke widths are canvas pixels. The thumbnail is generated in code and embedded in every export. A plot from another library can be inserted as an exported image; arbitrary live plotting objects are not embedded directly."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import tilesig as ts
rng = np.random.default_rng(20261112)
# Three row modules and three sample groups; no scientific interpretation.
groups = np.repeat(['A', 'B', 'C'], 6)
modules = np.repeat(['M1', 'M2', 'M3'], 6)
x = rng.normal(0, .35, (18, 18))
for k in range(3): x[k*6:(k+1)*6, k*6:(k+1)*6] += 1.8
mat = pd.DataFrame(x, index=[f'Gene {i+1:02d}' for i in range(18)],
                   columns=[f'S{i+1:02d}' for i in range(18)])
ramp = ts.colorRamp2([-2.5, 0, 2.5], ['#2166ac', '#f7f7f7', '#b2182b'])
# Explicit example parameters; package defaults are unchanged.
base = dict(z_score=False, row_cluster=False, col_cluster=False,
            width=95, height=75, dpi=160, use_gpu=False,
            row_names_gp={'fontsize':8}, column_names_gp={'fontsize':8},
            heatmap_legend_param={'title_gp':{'fontsize':10}, 'labels_gp':{'fontsize':9}})
plots = {}

# Boxes that hold text, a plot or an image
from tilesig.decorations import DrawingContext
from PIL import Image, ImageDraw
import base64
from io import BytesIO

# 1. A self-contained image. Replace these drawing lines with:
# thumbnail = Image.open('/path/to/your_image_or_exported_plot.png').convert('RGB')
thumbnail = Image.new('RGB', (240, 120), '#edf4f7')
brush = ImageDraw.Draw(thumbnail)
brush.ellipse((22, 20, 102, 100), fill='#377eb8', outline='#17212b', width=2)
brush.ellipse((130, 30, 190, 90), fill='#009e73', outline='#17212b', width=2)
brush.rectangle((204, 20, 220, 100), fill='#984ea3')
buffer = BytesIO()
thumbnail.save(buffer, format='PNG')
image_uri = 'data:image/png;base64,' + base64.b64encode(buffer.getvalue()).decode('ascii')

# 2. Map box names to ROW IDs. Each callback receives its selected names.
box_rows = {'Text': list(mat.index[:6]),
            'Plot': list(mat.index[6:12]),
            'Image': list(mat.index[12:])}

# DrawingContext converts local x/y fractions (0..1) to this panel's canvas.
# AnnotationPanel.rect() draws the outer frame; the inset keeps content clear.
def panel(ctx):
    backgrounds = {'Text': '#f0f5fa', 'Plot': '#eff8f4', 'Image': '#f5f1f8'}
    ctx.rect(fill=backgrounds[ctx.group], stroke='#7b8792', stroke_width=1)
    box = DrawingContext(ctx.sink, ctx.x + .04*ctx.width,
                         ctx.y + .04*ctx.height, .92*ctx.width, .92*ctx.height)
    font = ctx.fontsize

    if ctx.group == 'Text':
        box.text('1. Text and numbers', y=.12, fontsize=font)
        values = mat.loc[list(ctx.names)].to_numpy()
        box.text(f'{len(ctx.names)} selected rows', y=.38, fontsize=font)
        box.text(f'{values.shape[1]} samples', y=.58, fontsize=font)
        box.text(f'Mean signal: {values.mean():.2f}', y=.78, fontsize=font)

    elif ctx.group == 'Plot':
        box.text('2. Plot: mean profile', y=.12, fontsize=font)
        profile = mat.loc[list(ctx.names)].mean(axis=0).to_numpy()
        # Fixed numeric scale: -0.5 .. 2.5, across ordered samples S01 .. S18.
        xx = np.linspace(.20, .93, len(profile))
        yy = .82 - (profile + .5) / 3 * .48
        box.line(.20, .34, .20, .82, color='#7b8792')
        box.line(.20, .82, .93, .82, color='#7b8792')
        for value in (0, 1, 2):
            y = .82 - (value + .5) / 3 * .48
            box.text(str(value), x=.10, y=y, fontsize=font)
            box.line(.18, y, .20, y, color='#7b8792')
        for i in range(len(profile)-1):
            box.line(xx[i], yy[i], xx[i+1], yy[i+1], color='#009e73', width=2)
        for x, y in zip(xx, yy):
            box.circle(x=x, y=y, radius=.012, fill='#009e73')
        box.text('S01', x=.20, y=.94, fontsize=font)
        box.text('S18', x=.88, y=.94, fontsize=font)

    else:
        box.text('3. Image in a box', y=.12, fontsize=font)
        # Fit the image inside the reserved area without stretching its aspect.
        max_w, max_h = .84*box.width, .53*box.height
        scale = min(max_w/thumbnail.width, max_h/thumbnail.height)
        w, h = thumbnail.width*scale, thumbnail.height*scale
        x = box.x + (box.width-w)/2
        y = box.y + .32*box.height + (max_h-h)/2
        ctx.sink.write(f'<image x="{x}" y="{y}" width="{w}" height="{h}" '
                       f'href="{image_uri}"/>')
        box.text('Synthetic thumbnail', y=.94, fontsize=font)

# 3. Reserve a 60 mm side band: 6 mm links + 54 mm boxes.
# gap is in mm; the three boxes share the heatmap height equally.
boxes = ts.anno_link(
    box_rows, panel_fun=panel, which='row', width=60, link_width=6, gap=3,
    fontsize=9*180/72,  # 9 pt at 180 dpi, expressed in canvas pixels.
    internal_line=False, link_gp={'col': '#aab6bf', 'lwd': .7})
plots['text_plot_image'] = ts.Heatmap(
    mat, col=ramp, name='Signal',
    right_annotation=ts.rowAnnotation(Boxes=boxes, show_annotation_name=False),
    top_annotation=ts.HeatmapAnnotation(Group=groups, discrete_palette='Set2',
                                      show_annotation_name=False, simple_anno_size=3),
    **dict(base, width=80, height=105, dpi=180,
           show_row_names=False, column_title='Boxes can hold text, plots and images',
           column_title_gp={'fontsize': 12}))

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'
output.mkdir(parents=True,exist_ok=True)
for name,plot in plots.items():
    for fmt in ('png','svg','pdf'):
        plot.save(output/('03_content_boxes__'+name+'.'+fmt))

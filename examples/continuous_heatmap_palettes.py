"""Compare the built-in continuous palettes on one 1,000 × 1,000 matrix."""

from argparse import ArgumentParser
from pathlib import Path

from matplotlib.figure import Figure
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import tilesig as ts
from tilesig.style import font_path


def simulated_matrix():
    """Regenerate the four-group matrix used in the ordering comparison."""
    rng = np.random.default_rng(4261000)
    size = 250
    groups = np.repeat(np.arange(4), size)
    profile = np.tile(np.linspace(-1, 1, size), 4)
    means = np.array([
        [2.05, -1.65, 0.48, -0.82],
        [-1.42, 2.13, -0.74, 0.16],
        [0.24, -0.68, 2.25, -1.60],
        [-0.93, 0.59, -1.36, 2.02],
    ])
    values = means[np.ix_(groups, groups)]
    values += profile[:, None] * np.array([.32, -.38, .22, -.16])[groups][None, :]
    values += np.array([-.27, .35, -.24, .28])[groups][:, None] * profile[None, :]
    values += .18 * np.sin(1.6 * np.pi * profile[:, None] + .9 * groups[:, None]) * np.cos(
        1.3 * np.pi * profile[None, :] + .6 * groups[None, :]
    )
    values += rng.normal(0, .15, values.shape)
    values *= 2.94 / np.max(np.abs(values))

    def interleave():
        chunks = [rng.permutation(8) for _ in range(4)]
        sections = [np.array_split(np.arange(g * size, (g + 1) * size), 8) for g in range(4)]
        first = [sections[g][chunks[g][0]] for g in range(4)]
        rest = [sections[g][j] for g in range(4) for j in chunks[g][1:]]
        return np.concatenate(first + [rest[i] for i in rng.permutation(len(rest))])

    rows, columns = interleave(), interleave()
    return values[np.ix_(rows, columns)].astype('<f4'), groups[rows] + 1, groups[columns] + 1


def paired_order(groups):
    """Use the same matched-block positions in every panel."""
    return np.concatenate([np.flatnonzero(groups == group) for group in (3, 2, 1, 4)])


def comparison():
    matrix, row_groups, column_groups = simulated_matrix()
    common = dict(
        ordering=None, row_order=paired_order(row_groups), column_order=paired_order(column_groups),
        row_split=row_groups, column_split=column_groups, cluster_rows=False, cluster_columns=False,
        cluster_row_slices=False, cluster_column_slices=False, z_score=False, symmetric=False,
        vmin=-3, vmax=3, width_mm=110, height_mm=110, dpi=254,
        row_gap_mm=2.4, column_gap_mm=2.4, use_raster=True, raster_resize_mat=False,
        show_row_names=False, show_column_names=False, row_title='', column_title='',
        show_heatmap_legend=False, use_gpu=False,
    )
    palettes = ts.heatmap_palettes()
    default_palette = ts.Heatmap(matrix, **common).cmap
    axes = Figure().add_subplot()
    margin, gutter, panel = 64, 37, 381
    header, stride = 184, 506
    grid_width = 6 * panel + 5 * gutter
    width = 2 * margin + grid_width
    rows = (len(palettes) + 5) // 6
    canvas = Image.new('RGB', (width, header + rows * stride + 20), 'white')
    draw = ImageDraw.Draw(canvas)
    bold, regular = font_path(True), font_path()
    heading = ImageFont.truetype(bold, 62)
    subtitle = ImageFont.truetype(regular, 29)
    label_font = ImageFont.truetype(bold, 31)
    tick_font = ImageFont.truetype(regular, 22)
    draw.text((margin, 34), 'Built-in continuous heatmap palettes', font=heading, fill='#111111', anchor='lt')
    draw.text((margin, 115), 'One 1,000 × 1,000 matrix · Paired diagonal order · Fixed display limits of −3 and +3',
              font=subtitle, fill='#464646', anchor='lt')
    draw.line((margin, 155, width - margin, 155), fill='#D8D8D4', width=2)

    for i, (name, colors) in enumerate(palettes.items()):
        heatmap = ts.Heatmap(matrix, col=name, **common)
        native = heatmap.to_matplotlib(ax=axes)
        x0, y0, w, h = native.body_bounds
        bounds = [round(v) for v in (x0, y0, x0 + w, y0 + h)]
        body = Image.fromarray(np.asarray(native.image.get_array())).crop(bounds)
        row, column = divmod(i, 6)
        row_count = min(6, len(palettes) - 6 * row)
        row_width = row_count * panel + (row_count - 1) * gutter
        x = margin + (grid_width - row_width) // 2 + column * (panel + gutter)
        y = header + row * stride
        label = f'{name} (default)' if name == default_palette else name
        draw.text((x, y), label, font=label_font, fill='#111111', anchor='lt')
        canvas.paste(body.resize((panel, panel), Image.Resampling.BOX), (x, y + 43))

        ramp = ts.colorRamp2([-3, -1.5, 0, 1.5, 3], colors)
        stripe = ramp(np.linspace(-3, 3, panel), bytes=True)
        key_y = y + panel + 57
        canvas.paste(Image.fromarray(np.repeat(stripe[None, :, :], 20, axis=0)), (x, key_y))
        for text, offset, anchor in [('−3', 0, 'lt'), ('0', panel // 2, 'mt'), ('+3', panel, 'rt')]:
            draw.text((x + offset, key_y + 27), text, font=tick_font, fill='#404040', anchor=anchor)
        native.image.remove()
    return canvas


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, nargs='?', default=Path('continuous_heatmap_palettes.png'))
    output = parser.parse_args().output
    output.parent.mkdir(parents=True, exist_ok=True)
    comparison().save(output, dpi=(254, 254), compress_level=5)

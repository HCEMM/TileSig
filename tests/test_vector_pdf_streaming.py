"""Vector PDF cell geometry and existing scene primitives share the page."""

import re
import shutil
import subprocess
import zlib

import numpy as np
import pytest
from PIL import Image

import tilesig as ts
from tilesig.appearance import compute_layout, draw_body
from tilesig.unicode_pdf import UnicodePdfSink


def _page_commands(path):
    pdf = path.read_bytes()
    match = re.search(rb'/Filter /FlateDecode /Length (\d+) >>\nstream\n', pdf)
    assert match is not None
    end = match.end() + int(match[1])
    assert pdf[end:].startswith(b'\nendstream\nendobj\n')
    return zlib.decompress(pdf[match.end():end])


def test_numeric_grid_keeps_a_vector_path_per_cell(tmp_path):
    values = np.random.default_rng(42).normal(size=(69, 123)).astype(np.float32)
    values[0, 0] = np.nan
    plot = ts.Heatmap(values, rasterized=False, row_cluster=False, col_cluster=False,
                      z_score=False, show_heatmap_legend=False, show_row_names=False,
                      show_column_names=False, vmin=-3, vmax=3)
    path = tmp_path / 'cells.pdf'
    plot.save(path)
    commands = _page_commands(path)
    assert commands.count(b' re f*\n') == values.size + 1  # Includes the page background.
    assert re.search(rb'/Indexed\s+/DeviceRGB\s+255\s+<', path.read_bytes())
    assert b'/Subtype /Image' not in path.read_bytes()


def test_composed_pdf_retains_vector_grids_and_unicode_text(tmp_path):
    options = dict(rasterized=False, row_cluster=False, col_cluster=False,
                   z_score=False, show_heatmap_legend=False, width=32, height=25, dpi=96)
    left = ts.Heatmap(np.arange(12).reshape(3, 4), col='viridis', **options)
    right = ts.Heatmap(np.arange(12).reshape(3, 4), col='magma', **options)
    path = tmp_path / 'combined.pdf'
    ts.HeatmapList(left, right, column_title='Árvíz és mérés').save(path)
    commands = _page_commands(path)
    assert commands.count(b' re f*\n') == 26
    assert commands.count(b' cs\n') == 2
    executable = shutil.which('pdftotext')
    if executable:
        assert 'Árvíz és mérés' in subprocess.check_output([executable, path, '-'], text=True)


def test_comparison_pdf_keeps_its_image_resource_and_vector_cells(tmp_path):
    reference = tmp_path / 'reference.png'
    Image.new('RGB', (64, 40), 'navy').save(reference)
    comparison = ts.compare_pheatmap(
        np.arange(6).reshape(2, 3), reference=reference, rasterized=False,
        scale='none', cluster_rows=False, cluster_cols=False, legend=False,
    )
    path = tmp_path / 'comparison.pdf'
    comparison.save(path)
    commands = _page_commands(path)
    assert commands.count(b' re f*\n') == 8
    assert b'/Subtype /Image' in path.read_bytes() and b' Do\n' in commands
    executable = shutil.which('pdfimages')
    if executable:
        images = subprocess.check_output([executable, '-list', path], text=True).splitlines()
        assert len(images) == 3 and images[2].split()[2:5] == ['image', '64', '40']


@pytest.mark.parametrize('fallback', [False, True], ids=['indexed', 'border-and-mask'])
def test_vector_pdf_matches_buffered_scene_with_unicode_and_annotations(tmp_path, fallback):
    pdftoppm = shutil.which('pdftoppm')
    if pdftoppm is None:
        pytest.skip('Poppler is required to render PDF pixels')
    values = np.arange(80, dtype=np.float32).reshape(8, 10)
    values[3, 4] = np.nan
    options = dict(mask=values == 20, heatmap_element_border=True) if fallback else {}
    plot = ts.Heatmap(
        values, rasterized=False, row_cluster=False, col_cluster=False, z_score=False,
        width=50.8, height=33.8666666667, dpi=96, vmin=0, vmax=79,
        column_title='Árvíztűrő tükörfúrógép',
        row_split=['A'] * 3 + ['B'] * 5, column_split=['I'] * 5 + ['II'] * 5,
        top_annotation=ts.HeatmapAnnotation(Phase=['A'] * 4 + ['B'] * 6), **options,
    )
    layout = compute_layout(plot)
    size = layout['full_w'], layout['full_h']
    buffered = UnicodePdfSink(*size, dpi=plot.dpi, font_family=plot._appearance.font_family)
    draw_body(plot, buffered, layout)
    buffered.finalize(tmp_path / 'buffered.pdf', *size)
    plot.save(tmp_path / 'streamed.pdf')
    _page_commands(tmp_path / 'streamed.pdf')

    rendered = []
    for name in ('buffered', 'streamed'):
        subprocess.run([pdftoppm, '-r', '96', '-png', '-singlefile', tmp_path / f'{name}.pdf',
                        tmp_path / name], check=True, capture_output=True)
        with Image.open(tmp_path / f'{name}.png') as image:
            rendered.append(np.array(image, dtype=np.int16))
    difference = np.abs(rendered[0] - rendered[1])
    # Local transforms avoid rounding each rectangle separately. A renderer
    # can cover boundary pixels differently at exact device pixel edges.
    assert difference.mean() < 0.35


def test_subpixel_cells_keep_original_paint_order(tmp_path):
    pdftoppm = shutil.which('pdftoppm')
    if pdftoppm is None:
        pytest.skip('Poppler is required to render PDF pixels')
    values = np.tile([[-1., 1.], [1., -1.]], (48, 48)).astype(np.float32)
    plot = ts.Heatmap(values, rasterized=False, row_cluster=False, col_cluster=False,
                      z_score=False, show_heatmap_legend=False, show_row_names=False,
                      show_column_names=False, width=48 * 25.4 / 72, height=48 * 25.4 / 72,
                      dpi=72, vmin=-1, vmax=1, col=['#23509e', '#b4202f'])
    layout = compute_layout(plot)
    size = layout['full_w'], layout['full_h']
    buffered = UnicodePdfSink(*size, dpi=72)
    draw_body(plot, buffered, layout)
    buffered.finalize(tmp_path / 'buffered.pdf', *size)
    plot.save(tmp_path / 'streamed.pdf')
    renders = []
    for name in ('buffered', 'streamed'):
        subprocess.run([pdftoppm, '-r', '72', '-png', '-singlefile', tmp_path / f'{name}.pdf',
                        tmp_path / name], check=True, capture_output=True)
        with Image.open(tmp_path / f'{name}.png') as image:
            renders.append(np.array(image))
    np.testing.assert_array_equal(*renders)


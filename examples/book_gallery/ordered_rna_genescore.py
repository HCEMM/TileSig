"""Prepare and compose the RNA-reference-aligned TileSig benchmark panels."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import tilesig as ts

from render_real_data_block_means import LEGEND, TITLE, track


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'validation/rna_genescore_heatmaps_2026-11-16'
PREPARED = ROOT / 'validation/real_data_ordered_2026-11-25/rna_genescore/inputs'
PANELS = {'RNA': 'RNA_stored_X.npy', 'GeneScore': 'GeneScore_reference_mean.npy'}
SIZE = (170, 205)
BLOCK_SHAPE = (10, 4)
LIMITS = (-1.5, 0, 1.5)
COLORS = ('#0000FF', '#FFFFFF', '#FF0000')
TRANSFORMATION = 'Per-gene population z-score in each assay; float64 moments, float32 output. Constant rows are zero.'


def stamp(path):
    info = path.stat()
    return {'name': path.name, 'bytes': info.st_size, 'mtime_ns': info.st_mtime_ns}


def digest(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def prepared_matrix(name, shape):
    source = SOURCE / PANELS[name]
    destination = PREPARED / f'{name}_gene_zscore.npy'
    provenance = destination.with_suffix('.json')
    source_stamp = stamp(source)
    if destination.is_file() and provenance.is_file():
        previous = json.loads(provenance.read_text(encoding='utf-8'))
        if previous['input'] == source_stamp and previous['transform'] == TRANSFORMATION:
            cached = np.load(destination, mmap_mode='r', allow_pickle=False)
            if cached.shape == shape and cached.dtype == np.float32:
                return destination

    raw = np.load(source, mmap_mode='r', allow_pickle=False)
    if raw.shape != shape:
        raise ValueError(f'Unexpected shape for {source.name}: {raw.shape}')
    PREPARED.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=PREPARED) as temporary:
        scratch = Path(temporary) / destination.name
        normalized = np.lib.format.open_memmap(scratch, mode='w+', dtype=np.float32, shape=shape)
        for start in range(0, shape[0], 256):
            stop = min(start + 256, shape[0])
            values = raw[start:stop]
            mean = values.mean(axis=1, dtype=np.float64, keepdims=True)
            deviation = values.std(axis=1, dtype=np.float64, keepdims=True)
            normalized[start:stop] = (values - mean) / np.where(deviation > 0, deviation, 1)
            if not np.isfinite(normalized[start:stop]).all():
                raise ValueError(f'Non-finite values in {source.name}, rows {start}–{stop}')
        normalized.flush()
        del normalized
        record = dict(input=source_stamp, input_sha256=digest(source), transform=TRANSFORMATION,
                      hard_clip_applied=False, logarithmic_transform_applied=False, raw_shape=shape,
                      output_sha256=digest(scratch))
        scratch_record = scratch.with_suffix('.json')
        scratch_record.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        scratch.replace(destination)
        scratch_record.replace(provenance)
    return destination


def compose_pair(summaries, metadata):
    rna, score = (summaries[name] for name in PANELS)
    if (rna.row_bounds != score.row_bounds or rna.column_bounds != score.column_bounds
            or not rna.row_groups.equals(score.row_groups)
            or not rna.column_groups.equals(score.column_groups)):
        raise ValueError('The two RNA-reference panels must use the same plotted axes and split boundaries')
    palette = ts.colorRamp2(LIMITS, COLORS, space='RGB')
    plots = []
    for name, title in [('RNA', 'RNA expression'), ('GeneScore', 'Reference-mean GeneScore')]:
        summary = summaries[name]
        is_rna = name == 'RNA'
        top = track(summary.column_groups, 'RNA cell class', metadata['class_palette'],
                    which='column', size=3, legend=is_rna)
        left = track(summary.row_groups, 'Gene Leiden', metadata['row_palette'],
                     which='row', size=3) if is_rna else None
        plots.append(ts.block_heatmap(
            summary, view='mean', col=palette, name='Mean gene z-score',
            column_title=title, column_title_gp=TITLE,
            width=SIZE[0], height=SIZE[1], dpi=200, row_gap=.635, column_gap=.635,
            top_annotation=top, left_annotation=left, row_title=None if is_rna else '',
            row_title_rot=0, row_title_gp={'fontsize': 8}, cluster_border_width=0,
            show_heatmap_legend=not is_rna, rasterized=True, use_gpu=False,
            heatmap_legend_param={**LEGEND, 'at': LIMITS},
        ))
    return ts.HeatmapList(*plots, gap_mm=5, padding_mm=3,
                          column_title='Fetal lung RNA and reference-aligned GeneScore',
                          column_title_gp={'fontsize': 15, 'fontface': 'bold'})


def build():
    """Return two raw-axis panel specifications and their paired composer."""
    from ordered_real_data import Panel

    metadata = json.loads((SOURCE / 'metadata.json').read_text(encoding='utf-8'))
    shape = (metadata['selected_gene_count'], metadata['selected_RNA_cells'])
    row_groups = np.asarray([f'L{level}' for level in metadata['gene_Leiden']])
    column_groups = np.asarray(metadata['column_class'])
    base_order = tuple(np.asarray(metadata[key], dtype=np.intp) for key in ('row_order', 'column_order'))
    panels = [Panel(name=name, matrix_path=prepared_matrix(name, shape),
                    row_groups=row_groups, column_groups=column_groups, block_shape=BLOCK_SHAPE,
                    base_order=base_order, align_to=None if name == 'RNA' else 'RNA')
              for name in PANELS]
    return panels, lambda summaries: compose_pair(summaries, metadata)

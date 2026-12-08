from __future__ import annotations

import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np


_VALIDATION = Path(__file__).resolve().parents[2] / "validation"
_REFERENCE = _VALIDATION / "fetal_GeneScore_top10000_reference_2026-11-17"
_MATRIX = _REFERENCE / "GeneScore_double_standardized.npy"
_GENE_ORDER = _REFERENCE / "gene_order.tsv"
_CELL_ORDER = _VALIDATION / "fetal_full_population_heatmaps_2026-11-16/GeneScore_cell_order.tsv.gz"
_FLOAT32 = np.dtype("<f4")
_CELL_FIELDS = ("GeneScore_source_column", "GeneScore_cell_id", "cell_type")


def _allocate(source_counts: np.ndarray, target: int) -> np.ndarray:
    """Allocate near-proportional counts with at least one cell per type."""
    population = int(source_counts.sum())
    if not len(source_counts) <= target <= population:
        raise ValueError(f"Cell target {target} must be between {len(source_counts)} and {population}")

    scaled_counts = source_counts * target
    counts = np.maximum(1, scaled_counts // population)
    difference = target - int(counts.sum())
    while difference > 0:
        eligible = counts < source_counts
        remainder = np.where(eligible, scaled_counts - counts * population, np.iinfo(np.int64).min)
        counts[remainder.argmax()] += 1
        difference -= 1
    while difference < 0:
        excess = np.where(counts > 1, counts * population - scaled_counts, np.iinfo(np.int64).min)
        counts[excess.argmax()] -= 1
        difference += 1
    return counts


def _copy_selected(matrix: np.ndarray, picks: np.ndarray, path: Path) -> None:
    full_order = np.array_equal(picks, np.arange(matrix.shape[1]))
    # Keep the working set small, including when copying the entire matrix.
    with path.open("wb") as stream:
        for start in range(0, matrix.shape[0], 32):
            rows = matrix[start : start + 32]
            values = rows if full_order else rows[:, picks]
            output = np.ascontiguousarray(values, dtype=_FLOAT32)
            if not np.isfinite(output).all():
                raise ValueError(f"Non-finite GeneScore values in rows starting at {start}")
            output.tofile(stream)


def _write_picks(path: Path, picks: np.ndarray, cells: list[dict[str, str]]) -> None:
    with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("output_column", "frozen_column", *_CELL_FIELDS))
        for output_column, frozen_column in enumerate(picks):
            cell = cells[frozen_column]
            writer.writerow((output_column, frozen_column, *(cell[field] for field in _CELL_FIELDS)))


def prepare(dataset: str, root: Path, cell_targets: list[int]) -> list[dict]:
    """Prepare frozen fetal GeneScore matrices and exact column selections."""
    if dataset != "fetal":
        raise ValueError(f"Unknown real split benchmark dataset {dataset!r}")

    root = Path(root).resolve()
    matrix = np.load(_MATRIX, mmap_mode="r")
    with _GENE_ORDER.open(encoding="utf-8", newline="") as stream:
        genes = list(csv.DictReader(stream, delimiter="\t"))
    with gzip.open(_CELL_ORDER, "rt", encoding="utf-8", newline="") as stream:
        cells = [{field: row[field] for field in _CELL_FIELDS} for row in csv.DictReader(stream, delimiter="\t")]
    if matrix.shape != (len(genes), len(cells)) or matrix.dtype != _FLOAT32 or not matrix.flags.c_contiguous:
        raise ValueError("Frozen GeneScore matrix and metadata disagree on shape or storage")
    if len({gene["gene"] for gene in genes}) != len(genes) or len({cell["GeneScore_cell_id"] for cell in cells}) != len(cells):
        raise ValueError("Frozen GeneScore metadata contains duplicate genes or cells")
    if {int(cell["GeneScore_source_column"]) for cell in cells} != set(range(len(cells))):
        raise ValueError("Frozen GeneScore column order does not cover its source columns one to one")

    row_labels: list[str] = []
    row_counts: list[int] = []
    for gene in genes:
        label = gene["GeneScore_Leiden"]
        if not label or (label in row_labels and label != row_labels[-1]):
            raise ValueError("Frozen GeneScore Leiden rows must form contiguous, labeled groups")
        if not row_labels or label != row_labels[-1]:
            row_labels.append(label)
            row_counts.append(0)
        row_counts[-1] += 1

    types: dict[str, list[int]] = defaultdict(list)
    for position, cell in enumerate(cells):
        if not cell["cell_type"]:
            raise ValueError(f"Missing source cell_type at frozen GeneScore column {position}")
        types[cell["cell_type"]].append(position)
    groups = [np.asarray(positions, dtype=np.int64) for positions in types.values()]
    populations = np.asarray([len(group) for group in groups], dtype=np.int64)
    full_type_order_was_contiguous = np.array_equal(np.concatenate(groups), np.arange(len(cells)))
    source_files = {}
    for path in (_MATRIX, _GENE_ORDER, _CELL_ORDER):
        stat = path.stat()
        source_files[path.name] = {"path": str(path), "size_bytes": stat.st_size, "mtime_ns": stat.st_mtime_ns}

    prepared = []
    for target in cell_targets:
        counts = _allocate(populations, target)
        picks = np.concatenate([
            group[(2 * np.arange(int(count)) + 1) * len(group) // (2 * count)]
            for group, count in zip(groups, counts, strict=True)
        ])

        destination = root / f"fetal_{target}"
        destination.mkdir(parents=True, exist_ok=True)
        source = destination / "source.f32"
        pick_path = destination / "column_picks.tsv.gz"
        manifest = destination / "manifest.json"
        spec = {
            "dataset": dataset,
            "source_path": str(source),
            "rows": len(genes),
            "columns": int(target),
            "row_counts": row_counts,
            "col_counts": counts.tolist(),
            "row_labels": row_labels,
            "col_labels": list(types),
            "row_split_field": "GeneScore_Leiden",
            "col_split_field": "cell_type",
            "column_pick_path": str(pick_path),
            "manifest_path": str(manifest),
            "column_pick_indices": "zero-based",
            "full_type_order_was_contiguous": bool(full_type_order_was_contiguous),
            "source_col_counts": populations.tolist(),
            "matrix_format": "little-endian float32, row-major order, no header",
            "source_transform": "ArchR GeneScore NormCounts, row then column z-score, no added log transform",
            "selection": "Near-proportional cell counts with one or more per type. "
                         "Select evenly spaced midpoints without replacement inside each frozen cell order. "
                         "Place types in order of their first frozen occurrence.",
            "frozen_sources": source_files,
        }
        expected_bytes = len(genes) * target * _FLOAT32.itemsize
        if not _is_prepared(manifest, spec, source, pick_path, expected_bytes):
            with TemporaryDirectory(dir=destination) as scratch:
                staging = Path(scratch)
                _copy_selected(matrix, picks, staging / source.name)
                _write_picks(staging / pick_path.name, picks, cells)
                (staging / manifest.name).write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
                for path in (source, pick_path, manifest):
                    (staging / path.name).replace(path)
        prepared.append(spec)
    return prepared


def _is_prepared(manifest: Path, spec: dict, source: Path, picks: Path, expected_bytes: int) -> bool:
    try:
        saved = json.loads(manifest.read_text(encoding="utf-8"))
        return saved == spec and source.stat().st_size == expected_bytes and picks.stat().st_size > 0
    except (OSError, ValueError):
        return False

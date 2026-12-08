#!/usr/bin/env python3
"""Create a LUAD/LUSC-only version of the (very large) methylation parquet.

The methylation matrix is stored row=probe, column=sample and is far too large
to load into memory.  This script therefore:

1. reads the *footer* of the parquet (schema + row groups) with pyarrow,
2. builds the set of LUAD/LUSC patient barcodes from a clinical table,
3. projects only the matching sample columns, and
4. streams the data to a new parquet in bounded-memory batches.

Nothing is ever fully materialised in RAM.

The output format follows the output extension: ``.tsv`` (default),
``.tsv.gz``, or ``.parquet``.

Examples
--------
# Default: data/metyl.parquet -> data/metyl_luad_lusc.tsv
python scripts/filter_metyl_luad_lusc.py

# Compressed TSV instead:
python scripts/filter_metyl_luad_lusc.py --output data/metyl_luad_lusc.tsv.gz

# Keep only primary tumour samples (barcode sample code 01) and one column
# per patient:
python scripts/filter_metyl_luad_lusc.py --tumor-only --dedupe-patient

# Just report how many columns would be kept:
python scripts/filter_metyl_luad_lusc.py --dry-run
"""

import argparse
import sys
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


# Candidate column names for the patient barcode and the cancer type in the
# various clinical tables (clinical_data.tsv / TCGA_TARGET_CLINICAL.tsv).
_PATIENT_COLUMNS = (
    'bcr_patient_barcode',
    'cases.submitter_id',
    'submitter_id',
    'case_id',
    'cases.case_id',
)
_TYPE_COLUMNS = (
    'type',
    'project.project_id',
    'project_id',
)


def _normalize(s):
    return str(s).strip().strip('"').strip("'").upper()


def _patient_of_sample(column_name):
    """'TCGA-OR-A5J1-01A-11D-...' -> 'TCGA-OR-A5J1'."""
    parts = str(column_name).split('-')
    if len(parts) >= 3:
        return '-'.join(parts[:3]).upper()
    return str(column_name).upper()


def _sample_code(column_name):
    """'TCGA-OR-A5J1-01A-...' -> '01' (or '' when not parseable)."""
    parts = str(column_name).split('-')
    if len(parts) >= 4:
        return parts[3][:2]
    return ''


def read_patient_types(clinical_path, wanted_types):
    """Return the set of patient barcodes whose cancer type is in ``wanted_types``.

    Auto-detects the relevant columns so both ``clinical_data.tsv`` and
    ``TCGA_TARGET_CLINICAL.tsv`` work.
    """
    df = pd.read_csv(clinical_path, sep='\t', dtype=str, low_memory=False)
    df.columns = [c.strip() for c in df.columns]

    patient_col = next((c for c in _PATIENT_COLUMNS if c in df.columns), None)
    type_col = next((c for c in _TYPE_COLUMNS if c in df.columns), None)
    if patient_col is None or type_col is None:
        raise SystemExit(
            f"Could not find patient/type columns in {clinical_path}. "
            f"Have: {list(df.columns)[:10]}..."
        )

    types = {_normalize(t) for t in wanted_types}
    raw_types = df[type_col].map(_normalize)
    # project ids look like 'TCGA-LUAD' -> use the suffix as the cancer type
    raw_types = raw_types.where(~raw_types.str.contains('-', na=False),
                                raw_types.str.rsplit('-', n=1).str[-1])

    patients = df.loc[raw_types.isin(types), patient_col].map(_normalize)
    return set(patients.dropna())


def select_sample_columns(sample_columns, keep_patients, tumor_only=False,
                          dedupe_patient=False):
    """Filter sample columns, preserving the original file order."""
    selected = []
    seen_patients = set()
    for name in sample_columns:
        patient = _patient_of_sample(name)
        if patient not in keep_patients:
            continue
        if tumor_only and _sample_code(name) != '01':
            continue
        if dedupe_patient:
            if patient in seen_patients:
                continue
            seen_patients.add(patient)
        selected.append(name)
    return selected


def _resolve_format(output_path, fmt=None):
    """Infer the output format from the extension unless ``fmt`` is given."""
    if fmt:
        return fmt.lower()
    name = str(output_path).lower()
    if name.endswith('.gz'):
        name = name[:-3]
    if name.endswith('.tsv') or name.endswith('.csv'):
        return 'tsv'
    if name.endswith('.parquet'):
        return 'parquet'
    return 'parquet'


def filter_metyl(input_path, output_path, clinical_path, wanted_types,
                 tumor_only=False, dedupe_patient=False, index_column='__index_level_0__',
                 batch_size=20000, compression='zstd', dry_run=False, overwrite=False,
                 fmt=None, float_format=None, index_first=False):
    input_path = Path(input_path)
    output_path = Path(output_path) if output_path else None

    print(f"Input parquet : {input_path}")
    if not input_path.exists():
        raise SystemExit(f"Input not found: {input_path}")

    # 1) Schema only (reads the footer, not the data).
    pf = pq.ParquetFile(str(input_path))
    schema = pf.schema_arrow
    all_names = schema.names
    sample_columns = [n for n in all_names if n.startswith('TCGA-')]
    print(f"Rows (probes) : {pf.metadata.num_rows:,}")
    print(f"Sample columns: {len(sample_columns):,}")

    # 2) Patients of interest.
    print(f"Clinical table: {clinical_path}")
    keep_patients = read_patient_types(clinical_path, wanted_types)
    print(f"Matched patients ({', '.join(sorted(wanted_types))}): {len(keep_patients):,}")

    selected = select_sample_columns(
        sample_columns, keep_patients,
        tumor_only=tumor_only, dedupe_patient=dedupe_patient,
    )
    n_patients = len({_patient_of_sample(n) for n in selected})
    print(f"Selected columns: {len(selected):,}  (patients: {n_patients:,})")

    if not selected:
        raise SystemExit("No sample columns matched — nothing to write.")

    # 3) Column list for the output. The probe/gene column goes FIRST by default
    #    so the result can be opened with pd.read_csv(..., index_col=0); use
    #    --index-last to keep the original parquet order (probes at the end).
    out_columns = list(selected)
    if index_column and index_column in schema.names and index_column not in out_columns:
        if index_first:
            out_columns.insert(0, index_column)
        else:
            out_columns.append(index_column)

    if dry_run:
        print("Dry run — no file written.")
        return

    if output_path is None:
        raise SystemExit("--output is required unless --dry-run is used.")
    if output_path.exists() and not overwrite:
        raise SystemExit(f"Output exists: {output_path} (use --overwrite)")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fmt = _resolve_format(output_path, fmt)
    total_rows = 0

    # iter_batches reads only the projected columns, one row group at a time;
    # peaks at ~ batch_size * n_columns * 8 bytes regardless of output format.
    def _batches():
        nonlocal total_rows
        for batch in pf.iter_batches(batch_size=batch_size, columns=out_columns):
            batch = batch.select(out_columns)  # parquet returns file order
            total_rows += batch.num_rows
            yield batch

    if fmt == 'tsv':
        print(f"Output TSV     : {output_path}")
        print(f"  batch_size={batch_size:,} rows"
              + (f"  float_format={float_format}" if float_format else ""))
        if str(output_path).endswith('.gz'):
            import gzip
            fh = gzip.open(output_path, 'wt', newline='', encoding='utf-8')
        else:
            fh = open(output_path, 'w', newline='', encoding='utf-8')
        try:
            first = True
            for batch in _batches():
                df = batch.to_pandas()
                # pyarrow moves a column literally named '__index_level_0__'
                # into the DataFrame index; put it back as the last column.
                if (index_column and index_column in out_columns
                        and index_column not in df.columns):
                    idx_vals = df.index
                    df = df.reset_index(drop=True)
                    df[index_column] = idx_vals
                    df = df[out_columns]
                df.to_csv(fh, sep='\t', header=first, index=False,
                          float_format=float_format)
                first = False
                mb = batch.nbytes / 1024 / 1024
                print(f"  {total_rows:>12,}/{pf.metadata.num_rows:,} rows "
                      f"({mb:.0f} MB/batch)", end='\r')
        finally:
            fh.close()
    else:
        out_schema = pa.schema([schema.field(c) for c in out_columns])
        if compression and str(compression).lower() == 'none':
            compression = None
        print(f"Output parquet : {output_path}")
        print(f"  compression={compression}  batch_size={batch_size:,} rows")
        writer = pq.ParquetWriter(str(output_path), out_schema, compression=compression)
        try:
            for batch in _batches():
                writer.write_batch(batch)
                mb = batch.nbytes / 1024 / 1024
                print(f"  {total_rows:>12,}/{pf.metadata.num_rows:,} rows "
                      f"({mb:.0f} MB/batch)", end='\r')
        finally:
            writer.close()

    size_mb = output_path.stat().st_size / 1024 / 1024
    print(f"\nDone: {total_rows:,} rows x {len(out_columns):,} columns "
          f"({size_mb:,.1f} MB) -> {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description='Filter the huge methylation parquet to LUAD/LUSC samples '
                    'without loading it into memory.')
    parser.add_argument('input', nargs='?', default=None,
                        help='Input parquet (default: data/metyl.parquet)')
    parser.add_argument('output', nargs='?', default=None,
                        help='Output file; the format follows the extension '
                             '(.tsv / .tsv.gz / .parquet). '
                             'Default: data/metyl_luad_lusc.tsv')
    parser.add_argument('--input', dest='input_flag',
                        help='Input parquet (same as the positional argument)')
    parser.add_argument('--output', dest='output_flag',
                        help='Output file (same as the positional argument)')
    parser.add_argument('--format', choices=['tsv', 'parquet'], default=None,
                        help='Force the output format (default: infer from extension)')
    parser.add_argument('--float-format', default=None,
                        help='printf-style float format for TSV output '
                             '(e.g. "%%.6g"); default keeps full precision')
    parser.add_argument('--clinical', default='data/clinical_data.tsv',
                        help='Clinical TSV with patient barcode + cancer type '
                             '(default: data/clinical_data.tsv)')
    parser.add_argument('--types', default='LUAD,LUSC',
                        help='Comma-separated cancer types to keep '
                             '(default: LUAD,LUSC)')
    parser.add_argument('--tumor-only', action='store_true',
                        help="Keep only primary tumour samples (barcode sample code '01')")
    parser.add_argument('--dedupe-patient', action='store_true',
                        help='Keep at most one sample column per patient')
    parser.add_argument('--index-column', default='__index_level_0__',
                        help='Probe-id column to keep (default: __index_level_0__)')
    parser.add_argument('--index-first', dest='index_first', action='store_true',
                        default=True,
                        help='Put the probe/gene column first (default, so that '
                             'pd.read_csv(index_col=0) works)')
    parser.add_argument('--index-last', dest='index_first', action='store_false',
                        help='Put the probe/gene column last instead of first')
    parser.add_argument('--batch-size', type=int, default=20000,
                        help='Rows per streamed batch (default: 20000)')
    parser.add_argument('--compression', default='zstd',
                        help='Parquet compression: zstd, snappy, gzip, lz4, none '
                             '(default: zstd)')
    parser.add_argument('--overwrite', action='store_true',
                        help='Overwrite the output if it already exists')
    parser.add_argument('--dry-run', action='store_true',
                        help='Only report the columns that would be kept')

    args = parser.parse_args()
    args.input = args.input_flag or args.input or 'data/metyl.parquet'
    args.output = args.output_flag or args.output or 'data/metyl_luad_lusc.tsv'
    wanted = [t.strip().upper() for t in args.types.split(',') if t.strip()]
    compression = None if args.compression.lower() == 'none' else args.compression

    filter_metyl(
        input_path=args.input,
        output_path=args.output,
        clinical_path=args.clinical,
        wanted_types=wanted,
        tumor_only=args.tumor_only,
        dedupe_patient=args.dedupe_patient,
        index_column=args.index_column,
        batch_size=args.batch_size,
        compression=compression,
        dry_run=args.dry_run,
        overwrite=args.overwrite,
        fmt=args.format,
        float_format=args.float_format,
        index_first=args.index_first,
    )


if __name__ == '__main__':
    main()

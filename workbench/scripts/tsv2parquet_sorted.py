import sys
import argparse
import heapq
import shutil
from pathlib import Path
import pandas as pd
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq


def _total_rows_fast(tsv_path):
    try:
        size = Path(tsv_path).stat().st_size
        with open(tsv_path, 'r') as f:
            first_kb = f.read(65536)
        lines_in_sample = first_kb.count('\n')
        if lines_in_sample == 0:
            return None
        avg_line_len = len(first_kb) / lines_in_sample
        return int(size / avg_line_len)
    except Exception:
        return None


def convert_tsv_to_parquet_sorted(tsv_path, parquet_path=None, index_col=0, sep='\t',
                                   compression='snappy', dtype=None,
                                   chunksize=100000, buffer_size=500,
                                   temp_dir='temp', keep_temp=False):
    tsv_path = Path(tsv_path)

    if parquet_path is None:
        parquet_path = tsv_path.with_suffix('.parquet')
    parquet_path = Path(parquet_path)
    parquet_path.parent.mkdir(parents=True, exist_ok=True)

    temp_dir = Path(temp_dir)
    temp_dir.mkdir(parents=True, exist_ok=True)

    total_estimate = _total_rows_fast(tsv_path)
    if total_estimate:
        print(f"  estimated rows: ~{total_estimate:,}")

    # ---- Phase 1: chunked read, std, sort, temp write ----
    print(f"Phase 1: Reading in chunks of {chunksize:,} rows, computing std, sorting ...")
    reader = pd.read_csv(tsv_path, sep=sep, index_col=index_col,
                         dtype=dtype, low_memory=False, chunksize=chunksize)

    temp_files = []
    chunk_no = 0
    rows_so_far = 0
    for df in reader:
        rows_so_far += len(df)
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            df['_std_'] = df[numeric_cols].std(axis=1, ddof=0)
        else:
            df['_std_'] = 0.0
        df.sort_values('_std_', ascending=False, inplace=True)

        if index_col is not None:
            df = df.reset_index()

        table = pa.Table.from_pandas(df, preserve_index=False)
        temp_path = temp_dir / f'chunk_{chunk_no:04d}.parquet'
        pq.write_table(table, temp_path, compression=compression,
                       row_group_size=max(buffer_size, 8192))
        temp_files.append(temp_path)
        chunk_no += 1
        pct = f" ({rows_so_far / total_estimate * 100:.0f}%)" if total_estimate else ""
        print(f"  chunk {chunk_no}{pct}: {len(df):,} rows -> {temp_path.name}")

    n_chunks = len(temp_files)
    print(f"  wrote {n_chunks} temp file(s) to {temp_dir}")

    if n_chunks == 0:
        print("  (empty input)")
        return

    if n_chunks == 1:
        shutil.move(str(temp_files[0]), str(parquet_path))
        print(f"  single chunk, direct -> {parquet_path}")
        if not keep_temp:
            _clean_temp(temp_dir)
        return

    # ---- Phase 2: k-way merge ----
    print(f"Phase 2: Merging {n_chunks} sorted temp files (buffer={buffer_size}) ...")

    schema = pq.read_schema(temp_files[0])
    field_names = [f.name for f in schema if f.name != '_std_']
    output_schema = pa.schema([schema.field(n) for n in field_names])

    pfs = [pq.ParquetFile(f) for f in temp_files]
    iters = [pf.iter_batches(batch_size=buffer_size) for pf in pfs]

    buffers = []
    file_positions = []
    for it in iters:
        try:
            df = next(it).to_pandas()
            buffers.append(df)
        except StopIteration:
            buffers.append(None)
        file_positions.append(0)

    heap = []
    for i, df in enumerate(buffers):
        if df is not None and len(df) > 0:
            heapq.heappush(heap, (-df.iloc[0]['_std_'], i))

    writer = pq.ParquetWriter(str(parquet_path), output_schema, compression=compression)
    total_rows = 0
    out_batch = []
    write_batch_size = max(buffer_size * 4, 10000)

    while heap:
        neg_std, file_idx = heapq.heappop(heap)
        pos = file_positions[file_idx]
        row = buffers[file_idx].iloc[pos]

        out_batch.append({name: row[name] for name in field_names})
        total_rows += 1

        if len(out_batch) >= write_batch_size:
            table = pa.Table.from_pydict(
                {name: [r[name] for r in out_batch] for name in field_names},
                schema=output_schema,
            )
            writer.write_table(table)
            out_batch = []
            print(f"  merged {total_rows:,} rows  (heap: {len(heap)} files)", end='\r')

        file_positions[file_idx] += 1
        if file_positions[file_idx] >= len(buffers[file_idx]):
            try:
                buffers[file_idx] = next(iters[file_idx]).to_pandas()
                file_positions[file_idx] = 0
            except StopIteration:
                continue

        heapq.heappush(heap, (-buffers[file_idx].iloc[file_positions[file_idx]]['_std_'],
                              file_idx))

    if out_batch:
        table = pa.Table.from_pydict(
            {name: [r[name] for r in out_batch] for name in field_names},
            schema=output_schema,
        )
        writer.write_table(table)

    writer.close()
    for pf in pfs:
        pf.close()

    size_mb = parquet_path.stat().st_size / 1024 / 1024
    print(f"\n  done  ({total_rows:,} rows, {size_mb:.1f} MB) -> {parquet_path}")

    if not keep_temp:
        _clean_temp(temp_dir)


def _clean_temp(temp_dir):
    for f in Path(temp_dir).iterdir():
        f.unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Convert TSV -> Parquet, sorted by row-wise std (desc).')
    parser.add_argument('input', nargs='?', help='Input TSV (positional or --input)')
    parser.add_argument('output', nargs='?', help='Output Parquet (positional or --output)')
    parser.add_argument('--input', dest='input_flag', help='Input TSV')
    parser.add_argument('--output', dest='output_flag', help='Output Parquet')
    parser.add_argument('--index', type=int, default=0,
                        help='Index column (default: 0, -1 for none)')
    parser.add_argument('--sep', default='\t', help='Delimiter (default: tab)')
    parser.add_argument('--compression', default='snappy',
                        help='Parquet compression (default: snappy)')
    parser.add_argument('--dtype', default=None,
                        help='dtype for all columns, e.g. float32')
    parser.add_argument('--chunksize', type=int, default=100000,
                        help='Rows per chunk for Phase 1 (default: 100000)')
    parser.add_argument('--buffersize', type=int, default=500,
                        help='Rows kept per temp file during merge (default: 500)')
    parser.add_argument('--tempdir', default='temp',
                        help='Temp directory for chunk files (default: temp/)')
    parser.add_argument('--keep-temp', action='store_true',
                        help='Do not delete temp files after merge')

    args = parser.parse_args()
    in_path = args.input_flag if args.input_flag else args.input
    out_path = args.output_flag if args.output_flag else args.output
    if in_path is None:
        parser.error('input file is required')

    idx = None if args.index == -1 else args.index
    convert_tsv_to_parquet_sorted(
        in_path, out_path, index_col=idx, sep=args.sep,
        compression=args.compression, dtype=args.dtype,
        chunksize=args.chunksize, buffer_size=args.buffersize,
        temp_dir=args.tempdir, keep_temp=args.keep_temp,
    )

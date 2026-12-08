import sys
import argparse
import pandas as pd
from pathlib import Path


def _total_rows_fast(tsv_path):
    try:
        import os
        size = os.path.getsize(tsv_path)
        with open(tsv_path, 'r') as f:
            first_kb = f.read(65536)
        lines_in_sample = first_kb.count('\n')
        if lines_in_sample == 0:
            return None
        avg_line_len = len(first_kb) / lines_in_sample
        estimated = size / avg_line_len
        return int(estimated)
    except Exception:
        return None


def convert_tsv_to_parquet(tsv_path, parquet_path=None, index_col=0, sep='\t',
                           compression='snappy', chunksize=None, dtype=None, nrows=None):
    tsv_path = Path(tsv_path)

    if parquet_path is None:
        parquet_path = tsv_path.with_suffix('.parquet')
    parquet_path = Path(parquet_path)
    parquet_path.parent.mkdir(parents=True, exist_ok=True)

    limit_info = f" (first {nrows} rows)" if nrows else ""
    print(f"Reading: {tsv_path}{limit_info}")
    print(f"  delimiter='{sep}'  index_col={index_col}  compression={compression}"
          f"  chunksize={chunksize}  nrows={nrows}")

    if chunksize:
        import pyarrow as pa
        import pyarrow.parquet as pq

        total_estimate = _total_rows_fast(tsv_path)
        if total_estimate:
            print(f"  estimated rows: ~{total_estimate:,}")

        reader = pd.read_csv(tsv_path, sep=sep, index_col=index_col,
                             chunksize=chunksize, dtype=dtype, low_memory=False,
                             nrows=nrows)
        writer = None
        total_rows = 0
        chunk_no = 0
        for df in reader:
            total_rows += len(df)
            chunk_no += 1
            pct = f"{total_rows / total_estimate * 100:.0f}%" if total_estimate else f"chunk {chunk_no}"
            print(f"  [{pct}] {total_rows:>10,} rows  ({df.memory_usage(deep=True).sum() / 1024 / 1024:.0f} MB)", end='\r')

            table = pa.Table.from_pandas(df, preserve_index=(index_col is not None))
            if writer is None:
                print(f"  columns: {len(df.columns)}  dtypes: {dict(df.dtypes.value_counts())}")
                writer = pq.ParquetWriter(str(parquet_path), table.schema, compression=compression)
            writer.write_table(table)

        if writer:
            writer.close()
        print(f"\n  done  ({total_rows:,} rows, {parquet_path.stat().st_size / 1024 / 1024:.1f} MB)")
    else:
        df = pd.read_csv(tsv_path, sep=sep, index_col=index_col, dtype=dtype, low_memory=False,
                         nrows=nrows)
        ncols = len(df.columns)
        print(f"  shape: {df.shape}  dtypes: {dict(df.dtypes.value_counts())}")
        print(f"Writing: {parquet_path}")
        df.to_parquet(parquet_path, index=True, compression=compression)
        print(f"  done  ({parquet_path.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Convert TSV to Parquet (with optional row limit)')
    parser.add_argument('input', nargs='?', help='Input TSV file (positional or --input)')
    parser.add_argument('output', nargs='?', help='Output Parquet file (positional or --output)')
    parser.add_argument('--input', dest='input_flag', help='Input TSV file')
    parser.add_argument('--output', dest='output_flag', help='Output Parquet file')
    parser.add_argument('--index', type=int, default=0, help='Index column (default: 0, set to -1 for none)')
    parser.add_argument('--sep', default='\t', help='Delimiter (default: tab)')
    parser.add_argument('--compression', default='snappy', help='Parquet compression (default: snappy)')
    parser.add_argument('--chunksize', type=int, default=None,
                        help='Rows per chunk (default: all at once). Lower = less RAM.')
    parser.add_argument('--dtype', default=None,
                        help='dtype for all columns, e.g. float32 (default: auto)')
    parser.add_argument('-n', '--limit', type=int, default=None,
                        help='Only convert the first N rows (default: all rows)')

    args = parser.parse_args()
    in_path = args.input_flag if args.input_flag else args.input
    out_path = args.output_flag if args.output_flag else args.output
    if in_path is None:
        parser.error('input file is required')
    idx = None if args.index == -1 else args.index
    convert_tsv_to_parquet(in_path, out_path, index_col=idx, sep=args.sep,
                           compression=args.compression, chunksize=args.chunksize,
                           dtype=args.dtype, nrows=args.limit)

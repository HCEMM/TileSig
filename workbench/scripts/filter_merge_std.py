import argparse
import glob
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


def filter_merge(input_glob, output, sort_col="_std_", min_std=0.0,
                 compression="snappy", write_batch_size=10000):
    all_paths = sorted(glob.glob(input_glob))
    files = [p for p in all_paths if Path(p).is_file() and p.endswith('.parquet')]
    if not files:
        print(f"No parquet files found (matched {len(all_paths)} paths).")
        return

    n_files = len(files)
    print(f"Found {n_files} files, min_std={min_std}")

    schema = pq.read_schema(files[0])
    columns = [f.name for f in schema]
    if sort_col not in columns:
        print(f"Sort column '{sort_col}' not found in schema: {columns}")
        return
    field_names = [c for c in columns if c != sort_col]
    out_schema = pa.schema([schema.field(n) for n in field_names])

    writer = pq.ParquetWriter(str(output), out_schema, compression=compression)
    total_rows = 0
    filtered_rows = 0

    for file_idx, f in enumerate(files):
        pf = pq.ParquetFile(f)
        for batch in pf.iter_batches(batch_size=write_batch_size):
            sort_arr = batch.column(sort_col)
            mask = [s.as_py() >= min_std for s in sort_arr]
            keep = [i for i, m in enumerate(mask) if m]
            if not keep:
                filtered_rows += len(sort_arr)
                continue

            selected = {name: batch.column(name).filter(mask) for name in field_names}
            table = pa.Table.from_pydict(selected, schema=out_schema)
            writer.write_table(table)
            total_rows += len(keep)
            filtered_rows += len(sort_arr) - len(keep)

        pf.close()
        print(f"  [{file_idx+1}/{n_files}] {Path(f).name}: kept {total_rows:,} rows so far", end="\r")

    writer.close()
    size_mb = Path(output).stat().st_size / 1024 / 1024
    print(f"\n  done  ({total_rows:,} rows kept, {filtered_rows:,} filtered out, {size_mb:.1f} MB) -> {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Filter parquet parts by std threshold and merge into one file.")
    parser.add_argument("input_glob", help="Glob pattern for parquet parts, e.g. 'temp/chunk_*.parquet'")
    parser.add_argument("output", help="Output parquet file")
    parser.add_argument("--sort-col", default="_std_",
                        help="Std deviation column name (default: _std_)")
    parser.add_argument("--min-std", type=float, default=0.0,
                        help="Minimum std to keep a row (default: 0.0 = keep all)")
    parser.add_argument("--compression", default="snappy",
                        help="Parquet compression (default: snappy)")
    parser.add_argument("--write-batch", type=int, default=10000,
                        help="Rows per read batch (default: 10000)")

    args = parser.parse_args()
    filter_merge(args.input_glob, args.output,
                 sort_col=args.sort_col,
                 min_std=args.min_std,
                 compression=args.compression,
                 write_batch_size=args.write_batch)

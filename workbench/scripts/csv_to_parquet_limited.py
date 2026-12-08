import sys
import time
import argparse
import pandas as pd
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Convert CSV to Parquet with optional row limit."
    )
    parser.add_argument(
        "-n", "--limit",
        type=int,
        default=None,
        help="Only convert the first N rows (default: all rows)"
    )
    args = parser.parse_args()

    start = time.time()
    src = Path("data/tcga.csv")
    dst = src.with_suffix(".parquet")

    limit_info = f" (first {args.limit} rows)" if args.limit else ""
    print(f"Reading {src}{limit_info} ...")
    df = pd.read_csv(src, index_col=0, nrows=args.limit)
    print(f"  shape: {df.shape}  ({df.memory_usage(deep=True).sum() / 1024**3:.2f} GB)")

    print(f"Writing {dst} ...")
    df.to_parquet(dst, compression="zstd")
    size_mb = dst.stat().st_size / 1024**2
    print(f"Done!  {dst}  ({size_mb:.1f} MB)  elapsed: {time.time() - start:.2f}s")


if __name__ == "__main__":
    main()

import sys
import time
import pandas as pd
from pathlib import Path


def main():
    start = time.time()
    src = Path("data/tcga.csv")
    dst = src.with_suffix(".parquet")

    print(f"Reading {src} ...")
    df = pd.read_csv(src, index_col=0)
    print(f"  shape: {df.shape}  ({df.memory_usage(deep=True).sum() / 1024**3:.2f} GB)")

    print(f"Writing {dst} ...")
    df.to_parquet(dst, compression="zstd")
    size_mb = dst.stat().st_size / 1024**2
    print(f"Done!  {dst}  ({size_mb:.1f} MB)  elapsed: {time.time() - start:.2f}s")


if __name__ == "__main__":
    main()

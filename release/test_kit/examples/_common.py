"""Shared local paths for the bundled synthetic-data examples."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'sample_data'
OUTPUT = ROOT / 'example-output'


def expression():
    return pd.read_csv(DATA / 'expression.tsv', sep='\t', index_col=0)


def save(plot, name):
    OUTPUT.mkdir(exist_ok=True)
    for extension in ('png', 'svg', 'pdf'):
        plot.save(OUTPUT / (name + '.' + extension))
    print(OUTPUT / name)


OPTIONS = dict(z_score=False, row_cluster=False, col_cluster=False,
               use_gpu=False, dpi=120, width=85, height=60)

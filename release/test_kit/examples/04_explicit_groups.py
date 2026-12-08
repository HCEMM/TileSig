"""Split columns by sample metadata, retaining the native within-group behavior."""
import pandas as pd
import tilesig as ts
from _common import DATA, expression, save, OPTIONS

samples = pd.read_csv(DATA / 'samples.tsv', sep='\t', index_col=0)
plot = ts.Heatmap(expression(), column_split=samples['Group'],
                  column_gap=3, column_title='Synthetic treatment groups', **OPTIONS)
save(plot, '04-explicit-groups')

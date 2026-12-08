"""Read synthetic mutation/amplification events, including multiple events/cell."""
import pandas as pd
import tilesig as ts
from _common import DATA, save

events = pd.read_csv(DATA / 'events.tsv', sep='\t', index_col=0, keep_default_na=False)
plot = ts.oncoPrint(events, col={'MUT': '#CC3311', 'AMP': '#0077BB'},
                    dpi=120, use_gpu=False)
save(plot, '08-oncoprint')

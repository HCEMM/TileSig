"""Align categorical sample groups and a numeric gene annotation by source ID."""
import pandas as pd
import tilesig as ts
from _common import DATA, expression, save, OPTIONS

matrix = expression()
samples = pd.read_csv(DATA / 'samples.tsv', sep='\t', index_col=0)
top = ts.HeatmapAnnotation(df=samples[['Group']],
                         col={'Group': {'Control': '#4477AA', 'Treated': '#EE6677'}},
                         simple_anno_size=4)
left = ts.rowAnnotation(Mean=ts.anno_barplot(matrix.mean(axis=1), which='row', axis=True))
save(ts.Heatmap(matrix, top_annotation=top, left_annotation=left,
                name='Annotated signal', **OPTIONS), '02-annotations')

"""Use pheatmap controls for a small raw-value table with literal cell labels."""
import tilesig as ts
from _common import expression, save

matrix = expression().iloc[:6, :5]
plot = ts.pheatmap(matrix, scale='none', cluster_rows=False, cluster_cols=False,
                   display_numbers=True, number_format='%.1f', fontsize_number=8,
                   color=['#2166AC', '#FFFFFF', '#B2182B'],
                   dpi=120, width=85, height=60, use_gpu=False)
save(plot, '10-cell-labels-and-colors')

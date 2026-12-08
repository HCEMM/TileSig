"""Request complete row and column trees explicitly; export source-ID orders."""
import json
import tilesig as ts
from _common import expression, save, OUTPUT

matrix = expression()
plot = ts.Heatmap(matrix, z_score=False, row_split=1, column_split=1,
                  cluster_method='complete', use_gpu=False, random_state=12,
                  dpi=120, width=85, height=60)
save(plot, '03-clustering')
orders = {'rows': matrix.index[ts.row_order(plot)].tolist(),
          'columns': matrix.columns[ts.column_order(plot)].tolist()}
(OUTPUT / '03-source-orders.json').write_text(json.dumps(orders, indent=2), encoding='utf-8')

"""Compose two independent numeric views sharing the same original gene IDs."""
import tilesig as ts
from _common import expression, save, OPTIONS

matrix = expression()
left = ts.Heatmap(matrix.iloc[:, :4], name='Control', **OPTIONS)
right = ts.Heatmap(matrix.iloc[:, 4:], name='Treated', **OPTIONS)
save(left + right, '05-composition')

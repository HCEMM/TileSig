"""Read the bundled numeric TSV and export native PNG, SVG and PDF."""
import tilesig as ts
from _common import expression, save, OPTIONS

save(ts.Heatmap(expression(), name='Raw signal', **OPTIONS), '01-first-heatmap')

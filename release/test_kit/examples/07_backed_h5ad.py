"""Open the bundled synthetic H5AD and lazily select genes/cells before export."""
import tilesig as ts
from _common import DATA, save

with ts.H5Data(DATA / 'synthetic.h5ad', backed='r') as data:
    source = data.matrix_source().subset(rows=slice(0, 8), columns=slice(0, 6))
    plot = ts.SourceHeatmap(source, z_score=False, row_cluster=False, col_cluster=False,
                            use_gpu=False, dpi=120, width_mm=85, height_mm=60)
    save(plot, '07-backed-h5ad')
    assert plot.memory_report['path'] == 'bounded source'

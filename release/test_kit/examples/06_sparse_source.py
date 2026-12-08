"""Read a numeric TSV, adapt its CSR matrix, and check the bounded render path."""
from scipy.sparse import csr_matrix
import tilesig as ts
from _common import expression, save

matrix = expression()
with ts.as_matrix_source(csr_matrix(matrix.to_numpy()), row_names=matrix.index,
                         column_names=matrix.columns, block_bytes=8*1024**2) as source:
    plot = ts.SourceHeatmap(source, z_score=False, row_cluster=False, col_cluster=False,
                            use_gpu=False, dpi=120, width_mm=85, height_mm=60,
                            workspace_bytes=64*1024**2)
    save(plot, '06-sparse-source')
    assert plot.memory_report['path'] == 'bounded source'
    print(plot.memory_report)

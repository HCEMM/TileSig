"""Small bounded sparse-source workflow; not a large-data benchmark."""
import argparse
from pathlib import Path
import numpy as np
from scipy import sparse
from tilesig import SourceHeatmap,as_matrix_source


def main(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    matrix=sparse.random(80,120,density=.04,random_state=7,format='csr',dtype=np.float32)
    source=as_matrix_source(matrix,block_bytes=64*1024)
    plot=SourceHeatmap(source,row_cluster=False,col_cluster=False,z_score=False,
        width_mm=60,height_mm=40,dpi=150,use_gpu=False,show_rownames=False,show_colnames=False)
    for fmt in ('png','svg','pdf'):plot.save(output/f'heatmap.{fmt}')
    assert plot.memory_report['path']=='bounded source'
    assert source.max_read_cells<=source.max_block_cells
    print('Bounded sparse-source PNG/SVG/PDF exported:',output)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',nargs='?',default='output/sparse')
    main(parser.parse_args().output)

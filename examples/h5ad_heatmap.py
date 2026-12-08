"""Generate and plot a tiny backed H5AD fixture; requires the h5ad extra."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import sparse
from tilesig import H5Data,SourceHeatmap


def main(output):
    try:import anndata as ad
    except ImportError as e:raise SystemExit('Install the optional extra: pip install tilesig[h5ad]') from e
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    frame=np.arange(1,25,dtype=np.float32).reshape(6,4)
    data=ad.AnnData(sparse.csr_matrix(frame),obs=pd.DataFrame(index=[f'S{i}' for i in range(6)]),var=pd.DataFrame(index=[f'Gene {i}' for i in range(4)]))
    data.obs['Group']=pd.Categorical(list('AAABBB'));path=output/'tiny.h5ad';data.write_h5ad(path)
    with H5Data(path,backed='r') as ds:
        source=ds.matrix_source()
        plot=SourceHeatmap(source,annotations=[ds.obs_annotation('Group')],
            row_cluster=False,col_cluster=False,z_score=False,width_mm=60,height_mm=36,
            dpi=150,use_gpu=False,show_rownames=True,show_colnames=False)
        for fmt in ('png','svg','pdf'):plot.save(output/f'heatmap.{fmt}')
        assert plot.memory_report['path']=='bounded source'
    print('Backed H5AD PNG/SVG/PDF exported:',output)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',nargs='?',default='output/h5ad')
    main(parser.parse_args().output)

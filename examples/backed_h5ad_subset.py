"""Copy a small backed selection safely, then render after its source is closed."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import sparse
from tilesig import H5Data,Heatmap


def main(output):
    try:import anndata as ad
    except ImportError as error:raise SystemExit('Install the optional h5ad extra first') from error
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    values=np.arange(24,dtype=np.float64).reshape(6,4)+.125
    data=ad.AnnData(sparse.csr_matrix(values),
                   obs=pd.DataFrame({'Group':pd.Categorical(list('AAABBB'))},index=[f'cell{i}' for i in range(6)]),
                   var=pd.DataFrame(index=[f'gene{i}' for i in range(4)]))
    path=out/'input.h5ad';data.write_h5ad(path)
    with H5Data(path,backed='r') as parent:
        selected=parent.subset(cell_subset=['cell5','cell0','cell3'],gene_subset=['gene3','gene1'],
                               inplace=False,max_subset_bytes=8*1024**2,block_bytes=64*1024)
        assert selected.adata.X.dtype==np.float64 and sparse.isspmatrix_csr(selected.adata.X)
    # Parent HDF5 is now closed; the independent small selection remains usable.
    with selected:
        np.testing.assert_array_equal(selected.adata.X.toarray(),values[np.ix_([5,0,3],[3,1])])
        plot=Heatmap(selected.expr_df,top_annotation=selected.obs_annotation('Group'),
                     z_score=False,row_cluster=False,col_cluster=False,use_gpu=False,dpi=120)
        for fmt in ('png','svg','pdf'):plot.save(out/('selected.'+fmt))
    print('Independent backed selection exported:',out)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',nargs='?',default='output/backed-subset')
    main(parser.parse_args().output)

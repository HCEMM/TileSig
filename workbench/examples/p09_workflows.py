"""Small reproducible native/YAML/compatibility/backed workflows; no GUI needed.

From the workspace root: .venv/bin/python <this-file> /tmp/p09-examples
"""
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/fast_heatmap_matplotlib')
os.environ.setdefault('OMP_NUM_THREADS','2')
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src'))
import numpy as np
import pandas as pd
from tilesig import HeatmapConfig,ClusterMapPlotter,pheatmap,H5Data,SourceHeatmap


def main(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    frame=pd.DataFrame(np.arange(1,25,dtype=np.float32).reshape(4,6),
                       index=['Gene A','Gene B','Gene C','Gene D'],columns=[f'Cell {i}' for i in range(6)])
    cfg=HeatmapConfig(row_cluster=False,col_cluster=False,z_score=False,width_mm=70,dpi=96,
                      show_rownames=True,show_colnames=False,random_state=0,use_gpu=False)
    cfg.to_yaml(output/'settings.yaml')
    restored=HeatmapConfig.from_yaml(output/'settings.yaml')
    plot=ClusterMapPlotter(df=frame,config=restored)
    for fmt in ['png','svg','pdf']:plot.save(output/f'configured.{fmt}')
    pheatmap(frame,config=restored,scale='none',cluster_rows=False,cluster_cols=False,
             color=['white','#1F6F5F'],main='Native compatibility interface').save(output/'pheatmap.svg')
    # AnnData storage is cells x genes; the source API exposes genes x cells.
    import anndata as ad
    from scipy import sparse
    a=ad.AnnData(sparse.csr_matrix(frame.to_numpy().T),obs=pd.DataFrame(index=frame.columns),var=pd.DataFrame(index=frame.index))
    a.obs['group']=pd.Categorical(['A','A','A','B','B','B'])
    a.write_h5ad(output/'small.h5ad')
    with H5Data(output/'small.h5ad',backed='r') as ds:
        source=ds.matrix_source()
        SourceHeatmap(source,config=restored,annotations=[ds.obs_annotation('group')]).save(output/'backed.png')
    print('Native PNG/SVG/PDF, portable YAML, pheatmap wrapper and backed H5AD exports completed.')


if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else 'output/p09-workflows')

import numpy as np
import pandas as pd
import anndata as ad
from scipy import sparse
from tilesig import HeatmapConfig,H5Data,ClusterMapPlotter,SimpleAnnotation


def test_existing_yaml_configuration_roundtrip(tmp_path):
    cfg=HeatmapConfig(style='legacy',cluster_method='pca_kmeans',z_score=False,
                      row_compression=2,col_compression=3,
                      use_gpu=False,cmap=['blue','white','red'])
    path=tmp_path/'config.yaml';cfg.to_yaml(path)
    restored=HeatmapConfig.from_yaml(path)
    assert restored==cfg


def test_h5ad_sparse_and_backed_input_remain_usable(tmp_path):
    data=ad.AnnData(sparse.csr_matrix(np.arange(24,dtype=np.float32).reshape(6,4)))
    data.obs_names=[f'c{i}' for i in range(6)];data.var_names=[f'g{i}' for i in range(4)]
    data.obs['group']=pd.Categorical(['A','A','A','B','B','B'])
    path=tmp_path/'small.h5ad';data.write_h5ad(path)
    with H5Data(path,backed='r') as ds:
        frame=ds.expr_df
        assert frame.shape==(4,6)
        np.testing.assert_array_equal(frame.to_numpy(),np.arange(24).reshape(6,4).T)
        assert list(ds.obs('group'))==['A','A','A','B','B','B']


def test_static_svg_and_compression_keep_original_caller_metadata(tmp_path):
    df=pd.DataFrame(np.arange(36,dtype=float).reshape(6,6),index=list('abcdef'),columns=list('UVWXYZ'))
    metadata=pd.DataFrame({'group':list('AABBCC')},index=df.columns)
    ann=SimpleAnnotation(df=metadata)
    p=ClusterMapPlotter(df=df,annotations=[ann],row_split=2,col_split=2,random_state=4,
                        row_compression=2,col_compression=2,use_gpu=False,dpi=96)
    p.save(tmp_path/'compressed.svg')
    before=(tmp_path/'compressed.svg').read_text()
    p.save(tmp_path/'compressed-again.svg')
    assert p._matrix_sorted.shape==(3,3)
    assert before==(tmp_path/'compressed-again.svg').read_text()
    assert '<script' not in before
    pd.testing.assert_frame_equal(ann.df,metadata)


"""Explicit PCA/partition, an external result and a custom native binding."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import tilesig as ts


def reverse_items(inp, parameters):
    return ts.AlgorithmResult.from_order(np.arange(inp.shape[0]-1,-1,-1), inp.item_ids,
        method='example.reverse_items', parameters=parameters, random_state=inp.random_state,
        report={'backend':'example.reverse_items','device':'cpu'})


def main(output):
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(17)
    values=rng.normal(size=(8,18)).astype(np.float32)
    values[:4,6:12]+=3;values[4:,12:]+=4
    expression=pd.DataFrame(values,index=[f'gene{i}' for i in range(8)],columns=[f'cell{i}' for i in range(18)])
    reduced=ts.run_algorithm(expression,'pca',kind='reduction',item_axis=1,random_state=17,parameters={'n_components':3})
    clustered=ts.run_algorithm(reduced.embedding,'kmeans',input_kind='embedding',item_ids=reduced.item_ids,
                               random_state=17,parameters={'n_clusters':3})
    registry=ts.AlgorithmRegistry(builtins=False)
    registry.register('reverse_items',reverse_items)
    plot=ts.Heatmap(expression,z_score=False,row_cluster=False,col_cluster=False,
                    dpi=100,width_mm=85,height_mm=55,name='Expression')
    ts.bind_algorithm(plot,'row','reverse_items',registry=registry)
    ts.bind_algorithm(plot,'col',clustered)
    for fmt in ('png','pdf','svg'):plot.save(out/f'algorithm_extensions.{fmt}')
    assert ts.algorithm_result(plot,'col').ordered_ids==clustered.ordered_ids
    assert ts.algorithm_result(plot,'row').ordered_ids==tuple(reversed(expression.index))
    print('Native exports:',out.resolve())
    print('Reduction:',reduced.report['backend'],'clustering:',clustered.report['backend'])


if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else 'algorithm_extensions_output')

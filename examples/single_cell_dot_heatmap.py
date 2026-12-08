"""Synthetic single-cell selection → summary → native dot PNG/PDF/SVG.

Run from an installed source checkout with the single-cell extra. Outputs are
small deterministic illustrations, not a benchmark or a biological analysis.
"""
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd
from scipy import sparse
import anndata as ad
import tilesig as ts


def main(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(17)
    groups=np.repeat(['A','B','C','D'],12)
    rates=np.array([[5,.2,.2,1,1,0],[.2,4,.4,1,1,.3],
                    [.1,.2,5,1,1,.3],[.5,.5,.5,3,1,.3]])
    counts=rng.poisson(np.repeat(rates,12,axis=0))
    counts=counts*rng.binomial(1,.75,size=counts.shape)
    obs=pd.DataFrame({'Known group':pd.Categorical(groups,categories=list('ABCD'))},
                     index=[f'cell_{i:02d}' for i in range(len(groups))])
    var=pd.DataFrame(index=[f'Gene {i}' for i in range(1,7)])
    a=ad.AnnData(np.log1p(counts.astype(float)),obs=obs,var=var)
    a.layers['counts']=sparse.csr_matrix(counts)
    clique=sparse.csr_matrix(np.ones((12,12))-np.eye(12))
    a.obsp['known_graph']=sparse.block_diag([clique]*4,format='csr')
    a.obsm['X_example']=np.repeat(np.array([[0,0],[5,0],[0,5],[5,5]]),12,axis=0)+rng.normal(0,.1,(48,2))
    a.write_h5ad(output/'synthetic.h5ad')
    with ts.H5Data(output/'synthetic.h5ad',backed='r') as ds:
        summary=ds.aggregate_groups('Known group',matrix='layer',layer='counts',
                                   block_bytes=4096,detection_threshold=0,group_order=list('ABCD'))
        graph_results={method:ds.cluster_cells(graph_key='known_graph',method=method,random_state=17)
                       for method in ('leiden','louvain')}
        knn=ds.cluster_cells(embedding_key='X_example',method='louvain',n_neighbors=5,random_state=17)
    plot=summary.dot_heatmap(width=95,height=65,dpi=150,
        col=ts.colorRamp2([0,5],['#EEEEEE','#1F6F5F']),vmin=0,vmax=5,
        dot_edge_color='#404040',dot_edge_width=.4,
        row_names_gp={'fontsize':9},column_names_gp={'fontsize':9},
        row_title='Synthetic features',column_title='Known groups (12 cells each)',
        size_legend_title='Fraction > 0')
    for fmt in ('png','pdf','svg'):plot.save(output/f'single_cell_dot.{fmt}')
    summary.mean_expression.to_csv(output/'mean_expression.tsv',sep='\t')
    summary.fraction_detected.to_csv(output/'fraction_detected.tsv',sep='\t')
    labels=pd.DataFrame({method:result.labels for method,result in graph_results.items()})
    labels['louvain_knn']=knn.labels;labels.to_csv(output/'cell_communities.tsv',sep='\t')
    report={'synthetic':True,'seed':17,'summary':summary.report,
            'group_sizes':summary.group_sizes.to_dict(),
            'clustering':{method:result.report for method,result in graph_results.items()},
            'embedding_clustering':knn.report}
    (output/'example_report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(output.resolve())


if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else 'single-cell-dot-example')

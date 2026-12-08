"""Annotated, clustered native heatmap using only the installed public API."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from tilesig import HeatmapAnnotation,pheatmap


def main(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    frame=pd.DataFrame([[-2.,-1.,0.,1.,2.,1.],[-1.,0.,1.,2.,1.,0.],
                        [0.,1.,2.,1.,0.,-1.],[2.,1.,0.,-1.,-2.,-1.]],
                       index=['Gene A','Gene B','Gene C','Gene D'],columns=[f'S{i}' for i in range(1,7)])
    annotation=HeatmapAnnotation(Group=list('AAABBB'),simple_anno_size=4,
        col={'Group':{'A':'#4477aa','B':'#eecc66'}})
    plot=pheatmap(frame,scale='none',cluster_rows=True,cluster_cols=False,
        clustering_method='complete',display_numbers=True,number_format='%.1f',
        color=['#92c5de','white','#f4a582'],number_color='black',fontsize=10,
        top_annotation=annotation,width=60,height=36,dpi=150,use_gpu=False,
        random_state=0,vmin=-2,vmax=2,main='Installed native heatmap')
    for fmt in ('png','svg','pdf'):plot.save(output/f'heatmap.{fmt}')
    np.testing.assert_allclose(plot._matrix_sorted,frame.loc[plot.row_names,plot.col_names].to_numpy())
    print('Annotated, clustered PNG/SVG/PDF exported:',output)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',nargs='?',default='output/basic')
    main(parser.parse_args().output)

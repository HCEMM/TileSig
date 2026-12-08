"""Native artifacts and explicit reproduction metadata with optional values."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import tilesig as ts


def main(output):
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(17)
    values=pd.DataFrame(rng.normal(size=(8,12)).astype(np.float32),
                        index=[f'gene{i}' for i in range(8)],columns=[f'sample{i}' for i in range(12)])
    plot=ts.Heatmap(values,row_split=2,col_split=3,random_state=17,use_gpu=False,
                    dpi=100,width_mm=85,height_mm=55,name='Expression')
    for name,include in [('metadata',False),('with_values',True)]:
        path=ts.export_bundle(plot,out/(name+'.zip'),include_data=include,
                               source_metadata={'dataset':'synthetic example','seed':17})
        manifest=ts.verify_bundle(path)
        assert manifest['integrity_verified'] and manifest['data_included'] is include
        print(path.resolve(),len(manifest['files']),'verified members')


if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else 'reproduction_bundle_output')

"""Opt-in prepared views and bounded cache; run with an installed package."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import tilesig as ts

out=Path(sys.argv[1] if len(sys.argv)>1 else 'prepared-cache-output')
out.mkdir(parents=True,exist_ok=True)
frame=pd.DataFrame(np.random.default_rng(17).normal(size=(80,60)).astype('float32'))
cache=ts.PreparationCache(max_bytes=64*1024**2,max_entries=2)
prepared=cache.prepare(frame,row_split=3,col_split=3,random_state=17,use_gpu=False,dpi=90,width_mm=80)
prepared.heatmap().save(out/'first.png')
prepared.heatmap(cmap='viridis',width_mm=100).save(out/'alternative.pdf')
prepared.heatmap(cmap='viridis',width_mm=100).save(out/'alternative.svg')
cache.clear()  # Existing prepared results and views remain usable.
print(prepared.report)

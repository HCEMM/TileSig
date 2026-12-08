"""Compare to a PNG captured independently in R or another reference system.
Usage: python compare_reference.py MATRIX.tsv REFERENCE.png OUTPUT_DIR [METADATA.json]
Metadata keys: source, rows, columns, values (reference display order).
"""
import json,sys
from pathlib import Path
import pandas as pd
from tilesig import compare_pheatmap
if len(sys.argv)<4:raise SystemExit(__doc__)
frame=pd.read_csv(sys.argv[1],sep='\t',index_col=0)
metadata=json.loads(Path(sys.argv[4]).read_text()) if len(sys.argv)>4 else None
out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
result=compare_pheatmap(frame,reference=sys.argv[2],reference_data=metadata,scale='none',cluster_rows=False,cluster_cols=False,dpi=120)
for fmt in ['png','svg','pdf']:result.save(out/f'comparison.{fmt}')
result.save_report(out/'report.json')
print(json.dumps(result.report,indent=2))

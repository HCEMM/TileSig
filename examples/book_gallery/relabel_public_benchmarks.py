"""Regenerate public chart labels from frozen measurements; never runs workers."""
from pathlib import Path
import hashlib,json,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2]
PUBLIC=Path(__file__).with_name('public_benchmark')
WORK=ROOT/'validation/gallery_public_labels_2026-11-13'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 PUBLIC.mkdir(exist_ok=True);WORK.mkdir(exist_ok=True)
 current=ROOT/'validation/fetal_grid_optimized_2026-11-11'
 previous=ROOT/'validation/fetal_grid_2026-11-11'
 # Execute plotting definitions only, with output directories redirected.
 path=current/'summarize.py';env={'__file__':str(path),'__name__':'public_chart_definitions'}
 code=path.read_text().replace('Own OpenCV renderer','TileSig').replace('OpenCV','TileSig')
 exec(compile(code,str(path),'exec'),env)
 dest=WORK/'current';dest.mkdir(exist_ok=True);shutil.copy2(current/'checkpoint.json',dest/'checkpoint.json');env['B']=dest
 env['figures'](json.loads((current/'checkpoint.json').read_text()),json.loads((current/'summary.json').read_text()))
 assert (dest/'linear_set1/plotted_values.csv').read_bytes()==(current/'linear_set1/plotted_values.csv').read_bytes()
 for stem in ['render_time','workflow_time','memory','native_render_detail','gpu_memory']:
  for fmt in ['png','svg','pdf']:shutil.copy2(dest/f'linear_set1/{stem}_linear_set1.{fmt}',PUBLIC/f'{stem}.{fmt}')
 shutil.copy2(dest/'linear_set1/benchmark_linear_set1.pdf',PUBLIC/'benchmark.pdf')
 path=previous/'linear_set1/plot.py';env={'__file__':str(path),'__name__':'public_chart_definitions'}
 exec(compile(path.read_text().replace('Own OpenCV','TileSig'),str(path),'exec'),env)
 dest=WORK/'previous';dest.mkdir(exist_ok=True);env['B']=dest;env['main']()
 assert (dest/'plotted_values.csv').read_bytes()==(previous/'linear_set1/plotted_values.csv').read_bytes()
 subprocess.run(['pdfunite',str(dest/'benchmark_linear_set1.pdf'),str(ROOT/'validation/benchmark_summary_2026-11-11/optimization.pdf'),str(PUBLIC/'earlier_summary.pdf')],check=True)
 report={'label_only_refresh':True,'measurement_rerun':False,'plotted_values_byte_identical':True,'archived_inputs_unchanged':True,'public_names':'TileSig','files':{p.name:sha(p) for p in sorted(PUBLIC.iterdir()) if p.suffix in ['.png','.svg','.pdf']}}
 (PUBLIC/'labels_verification.json').write_text(json.dumps(report,indent=2)+'\n')
 print('Public benchmark labels refreshed; original values verified, no workers launched.')
if __name__=='__main__':main()

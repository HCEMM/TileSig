"""Interval signals aggregated into explicit 100 bp windows across three fictional chromosomes, with row slices for chromosomes.
An explicit native window/interval API, rather than GRanges/EnrichedHeatmap or a general whole-genome scalability guarantee. The two signals have different units and use separate colour scales."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import tilesig as ts
rng = np.random.default_rng(20261112)
# Three row modules and three sample groups; no scientific interpretation.
groups = np.repeat(['A', 'B', 'C'], 6)
modules = np.repeat(['M1', 'M2', 'M3'], 6)
x = rng.normal(0, .35, (18, 18))
for k in range(3): x[k*6:(k+1)*6, k*6:(k+1)*6] += 1.8
mat = pd.DataFrame(x, index=[f'Gene {i+1:02d}' for i in range(18)],
                   columns=[f'S{i+1:02d}' for i in range(18)])
ramp = ts.colorRamp2([-2.5, 0, 2.5], ['#2166ac', '#f7f7f7', '#b2182b'])
# Explicit example parameters; package defaults are unchanged.
base = dict(z_score=False, row_cluster=False, col_cluster=False,
            width=95, height=75, dpi=160, use_gpu=False,
            row_names_gp={'fontsize':8}, column_names_gp={'fontsize':8},
            heatmap_legend_param={'title_gp':{'fontsize':10}, 'labels_gp':{'fontsize':9}})
plots = {}

# Genome-wide binned signals
bins=ts.bin_genome({'chrToy1':1800,'chrToy2':1400,'chrToy3':1000},bin_size=100,assembly='synthetic')
signal=bins.copy()
signal['Accessibility']=rng.gamma(2,1,len(bins))
signal['Methylation']=rng.beta(2,5,len(bins))
values=ts.normalize_genomic_signals_to_bins(signal,value_column=['Accessibility','Methylation'],window=bins,assembly='synthetic')
a=ts.Heatmap(values.iloc[:,[0]],col=ts.colorRamp2([0,3,9],['white','#92c5de','#2166ac']),name='Accessibility',
    row_split=bins.chrom.tolist(),row_gap=2,show_row_names=False,**dict(base,width=18,height=120))
b=ts.Heatmap(values.iloc[:,[1]],col=ts.colorRamp2([0,1],['white','#984ea3']),name='Methylation',
    show_row_names=False,**dict(base,width=18,height=120))
plots['genome']=a+b

output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'
output.mkdir(parents=True,exist_ok=True)
for name,plot in plots.items():
    for fmt in ('png','svg','pdf'):
        path=output/('13_genome__'+name+'.'+fmt)
        if isinstance(plot,(ts.Legend,ts.PackedLegends,ts.HeatmapAnnotation)):
            plot.save(path,dpi=160)
        else:
            plot.save(path)

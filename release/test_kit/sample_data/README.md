# Synthetic sample data

These are small artificial demonstration inputs, not real patient or study data.

| File | Shape / content | Orientation |
|---|---|---|
| expression.tsv | 12 genes × 8 samples; signed continuous signal, seed 12 | Gene IDs in first column; samples in header |
| samples.tsv | 8 samples; Group=Control/Treated and numeric Dose | Sample IDs in first column |
| synthetic.h5ad | Same numeric values and sample metadata in CSR AnnData | 8 observations/cells × 12 variables/genes |
| events.tsv | 4 genes × 6 cases; MUT, AMP, MUT;AMP or empty | Empty string means no event |
| sets.json | Three named gene sets with explicit members | Distinct intersections demonstrated |

The H5AD numeric values retain float32 precision. TSV numbers are rounded to five
decimal places for readability; the two representations need not be bit-identical.
Names are stable source IDs, and metadata is aligned by ID, before clustering.
The examples request raw values; no biological normalization is implied.

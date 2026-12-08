# Choose a TileSig recipe

Use `python recipes/<id>.py OUTPUT_DIR` from the pack root, after installing TileSig. The scripts use deterministic synthetic inputs and write native artifacts and a `report.json` in the requested directory. [Recipe metadata](../recipes.json) lists the requirements, outputs and checks for each script.

If the user points to an illustrated chapter or example, locate its bundled chapter text first, then choose the recipe that addresses the same task. [User Guide chapter index](user-guide.md)

| Task | Recipe | Check when adapting |
| --- | --- | --- |
| Labelled numerical matrix and native formats | [basic_numeric](../recipes/basic_numeric.py) | Confirm the orientation, supplied or scaled values, ID order and physical dimensions. |
| Known split memberships | [split_groups](../recipes/split_groups.py) | Index groups by source IDs. Compare actual display IDs and group contiguity. Decide whether local order should follow input, SVD, or a hierarchy. |
| Dendrogram visibility or a fitted tree | [item_dendrograms](../recipes/item_dendrograms.py) | Inspect `render_report["dendrograms"]` for visible trees and `row_dend()` / `column_dend()` for available scientific linkages. Check the axis and retained item count. |
| Identical bins at different export sizes | [fixed_summary](../recipes/fixed_summary.py) | Reuse one `BlockSummary`. Define permutations and groups before binning. Confirm means, measured counts and strict threshold hits. |
| Annotations and aligned panels | [annotations_composition](../recipes/annotations_composition.py) | Attach tracks with original IDs. Horizontal panels share row IDs, vertical ones share column IDs. Validate the shared ID set and reference panel. |
| Sparse or disk-backed numeric rendering | [bounded_sparse](../recipes/bounded_sparse.py) | Choose `SourceHeatmap` and inspect `memory_report` for the actual path. Keep input and owner open and stable until rendering ends. |
| External clustering order or linkage | [external_algorithm](../recipes/external_algorithm.py) | Match the complete source ID set. `AlgorithmResult` positions use its `item_ids`; bind before preparation. Record the input representation and parameters separately. |
| Appearance variants or reproduction ZIP | [prepared_bundle](../recipes/prepared_bundle.py) | Reuse an owned preparation for supported visual choices. Verify the ZIP and check what source material it requires. |
| AnnData/H5AD opened in backed mode | [backed_h5ad](../recipes/backed_h5ad.py) | Install the `h5ad` extra. Select X, a layer or raw intentionally. The matrix source reads features × cells. Render inside its owner context. |

Look up less common families by intended output, such as `DotHeatmap` for separate colour and area channels, `oncoPrint` for event matrices, and `UpSet` for set overlaps. Check each constructor's input and ID model before adapting an ordinary `Heatmap` recipe. [API lookup](lookup.md)

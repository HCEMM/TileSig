---
name: tilesig
description: Write, adapt, or debug native TileSig Python code for heatmaps, annotations, aligned panels, ordering, bounded matrix sources, and exports. Use when the user names TileSig or supplies TileSig code or artifacts.
---

# TileSig

Use the installed `tilesig` public API and native PNG, SVG and PDF exports. Read [the standalone guide](TILESIG_AI_GUIDE.md) for the core contracts and complete starter examples. For an unfamiliar call, look up the exact class, member or option in [the API index](api.json) using [the local lookup commands](references/lookup.md). Use [the workflow index](references/workflows.md) to choose a complete recipe and check its assumptions.

## Use the User Guide examples

When the user names a chapter, numbered section, example, figure or guide URL with a fragment, resolve it in the [User Guide index](references/user-guide.md) and read the relevant bundled chapter text. The [machine-readable index](references/user-guide.json) is available for programmatic lookup. If a figure or exact example matters and you cannot access it, ask for the relevant excerpt, code or image. Adapt the workflow to the user's inputs and confirm the public signatures, defaults and supported options in the build-specific API catalog. Guide examples show how to use existing public calls.

## Preserve the user's data and analysis

- Identify the row and column entities, source IDs, matrix representation, and whether values are already scaled. Use rows × columns for ordinary heatmaps and cells × features for AnnData. Align split labels and annotation tables to source IDs. Confirm ID uniqueness after string conversion. Use uncompressed `row_order()` and `column_order()` to map displayed items back to original zero-based positions after filtering.
- Honor the requested transform, grouping, seed, order and colour limits. Numeric `Heatmap` defaults to row z-score and `ordering="auto"`. Set `z_score=False` when the intended representation is the supplied values. Ask only if a consequential scientific choice is ambiguous. State any choice needed to make the answer runnable.
- Choose order and tree visibility independently. Supply complete source permutations or request `ordering=None` on an unsplit plot when preserving a supplied order. Use `within_block_order="input"` to preserve source order within chosen split blocks. A displayed item or group tree may be a constrained display hierarchy. Use explicit scientific hierarchy settings when a fitted tree must determine order.
- For large sparse or backed inputs, use `as_matrix_source()` / `H5Data.matrix_source()` with `SourceHeatmap`, a workspace budget, and an open owner. Read `memory_report` after rendering because some options select a guarded full-memory fallback. Use `prepare_block_summary()` for an output-size-independent grid and threshold denominators.

## Deliver the smallest complete workflow

Use imports, actual input paths or a clearly marked synthetic fixture, explicit analysis options and native `.save()` calls. Give the applicable dependency extras. Test a small fixture where possible and examine source IDs, block counts, actual tree or memory path and requested files as appropriate. For styling iterations use a supported `PreparedHeatmap.heatmap()` visual option. Explain the data and metadata required to recreate a result when supplying a reproduction ZIP.

If the installed build differs from the pack, check the live public signatures and report any unverified behavior. The artifact verifier checks file integrity, and the build check compares TileSig Python modules. Neither check establishes scientific validity.

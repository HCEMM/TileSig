# TileSig + Seurat + reticulate: top 1,000 variance genes + 27 marker genes.
#
# Before sourcing this file in a FRESH RStudio R session, select the Python
# environment in which TileSig is installed. Use its absolute Python path:
# Sys.setenv(RETICULATE_PYTHON = "/absolute/path/to/venv/bin/python")
# source("/absolute/path/to/seurat_pbmc3k.R")
# Windows example: "C:/Users/you/tilesig-env/Scripts/python.exe"
#
# Command line (the working directory can be anywhere):
# RETICULATE_PYTHON=/absolute/path/to/venv/bin/python \
#   Rscript /absolute/path/to/seurat_pbmc3k.R /absolute/output /absolute/data-cache
# Optional environment variables: TILESIG_SEURAT_OUTPUT, TILESIG_SEURAT_DATA_DIR.
# Positional output/data-cache arguments override those variables under Rscript.
# Requires existing R packages Seurat >= 5, SeuratObject >= 5, Matrix,
# reticulate, digest and jsonlite; Python needs tilesig and its dependencies.
# Nothing is installed by this script. The first run downloads ~94 MB of data.
#
# This is an explicit matrix handoff, not a generic Seurat importer. It uses
# the prepared, annotated tutorial object: no new QC, normalization, clustering,
# differential expression, label assignment or mutation of the cached source.

tilesig_seurat_example <- function() {
  required <- c("Seurat", "SeuratObject", "Matrix", "reticulate", "digest", "jsonlite")
  missing <- required[!vapply(required, requireNamespace, logical(1), quietly = TRUE)]
  if (length(missing)) stop("Install the required R packages first: ", paste(missing, collapse = ", "))
  if (utils::packageVersion("Seurat") < "5.0.0" ||
      utils::packageVersion("SeuratObject") < "5.0.0") {
    stop("This example requires Seurat and SeuratObject >= 5 for explicit LayerData access.")
  }
  python <- Sys.getenv("RETICULATE_PYTHON", unset = "")
  if (!nzchar(python) || !file.exists(python)) {
    stop('Set RETICULATE_PYTHON to the absolute Python executable containing TileSig ',
         'before running this script; in RStudio, restart R first. Example: ',
         'Sys.setenv(RETICULATE_PYTHON = "/absolute/path/to/venv/bin/python")')
  }
  # Do not resolve the venv executable's symlink: its path selects the venv.
  reticulate::use_python(python, required = TRUE)

  # Find this file under both Rscript --file and RStudio source(), not getwd().
  frames <- sys.frames()
  source_files <- Filter(Negate(is.null), lapply(frames, function(frame) frame$ofile))
  file_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
  script_path <- if (length(source_files)) tail(source_files, 1)[[1]] else
    if (length(file_arg)) sub("^--file=", "", file_arg[[1]]) else
      stop("Run this complete file with source() or Rscript.")
  script_dir <- dirname(normalizePath(script_path, mustWork = TRUE))
  args <- if (length(source_files)) character() else commandArgs(trailingOnly = TRUE)
  if (length(args) > 2L) stop("Usage: Rscript seurat_pbmc3k.R [output-directory] [data-cache]")
  output_dir <- if (length(args) >= 1L) args[[1]] else
    Sys.getenv("TILESIG_SEURAT_OUTPUT", file.path(script_dir, "seurat_pbmc3k-output"))
  data_dir <- if (length(args) >= 2L) args[[2]] else
    Sys.getenv("TILESIG_SEURAT_DATA_DIR", file.path(script_dir, "seurat_pbmc3k-data"))
  dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
  dir.create(data_dir, recursive = TRUE, showWarnings = FALSE)
  output_dir <- normalizePath(output_dir, mustWork = TRUE)
  data_dir <- normalizePath(data_dir, mustWork = TRUE)
  if (!nzchar(Sys.getenv("MPLCONFIGDIR"))) {
    Sys.setenv(MPLCONFIGDIR = file.path(output_dir, ".matplotlib"))
  }
  dir.create(Sys.getenv("MPLCONFIGDIR"), recursive = TRUE, showWarnings = FALSE)

  # TUTORIAL DATA: for your own object, replace this whole loading block AND
  # adapt its tutorial-specific provenance/shape checks in the report below.
  # The old satijalab.org/seurat/objects/pbmc3k_final.rds URL returned 404 when
  # checked on 2026-12-02. Use the official, versioned SeuratData archive instead.
  # Only extract its processed data object; do NOT install the data package.
  source_url <- "https://seurat.nygenome.org/src/contrib/pbmc3k.SeuratData_3.1.4.tar.gz"
  archive_sha256 <- "8124459c846eedd4800a7059f9aac08c43fcc2a2b7318844add3476143284774"
  object_sha256 <- "3affd733b85b048443267ea45df8dbc23ecf64607b9d458acb9ba229328853ad"
  archive <- file.path(data_dir, basename(source_url))
  sha256 <- function(path) digest::digest(file = path, algo = "sha256")
  if (!file.exists(archive)) {
    message("Downloading the official processed PBMC3k archive (~94 MB)...")
    temporary <- paste0(archive, ".part")
    on.exit(unlink(temporary), add = TRUE)
    previous_timeout <- getOption("timeout")
    options(timeout = max(600L, previous_timeout))
    on.exit(options(timeout = previous_timeout), add = TRUE)
    utils::download.file(source_url, temporary, mode = "wb", method = "libcurl")
    if (!identical(sha256(temporary), archive_sha256)) stop("Downloaded archive SHA-256 mismatch.")
    if (!file.rename(temporary, archive)) stop("Could not move verified download into the cache.")
  }
  if (!identical(sha256(archive), archive_sha256)) {
    stop("Cached archive SHA-256 mismatch. Move it aside and rerun: ", archive)
  }
  member <- "pbmc3k.SeuratData/data/pbmc3k.final.rda"
  object_file <- file.path(data_dir, member)
  if (!file.exists(object_file)) {
    status <- utils::untar(archive, files = c(member, "pbmc3k.SeuratData/man/pbmc3k.final.Rd",
                                           "pbmc3k.SeuratData/DESCRIPTION"), exdir = data_dir)
    if (status != 0L) stop("Could not extract the processed PBMC3k object.")
  }
  if (!identical(sha256(object_file), object_sha256)) stop("Processed object SHA-256 mismatch.")
  source_env <- new.env(parent = emptyenv())
  loaded <- load(object_file, envir = source_env)
  if (!identical(loaded, "pbmc3k.final")) stop("Unexpected object in the official archive.")
  pbmc <- source_env$pbmc3k.final
  source_object_version <- as.character(pbmc@version)
  # Structural conversion in memory only; expression and source identities stay.
  if (utils::compareVersion(source_object_version, "5.0.0") < 0L) {
    pbmc <- SeuratObject::UpdateSeuratObject(pbmc)
  }

  # Explicitly choose the log-normalized RNA 'data' layer. Never fall back to
  # counts or scale.data, JoinLayers(), or NormalizeData(). The stored values
  # follow the tutorial's LogNormalize workflow (scale factor 10,000, log1p).
  # EDIT FOR YOUR OBJECT: select the assay and one exact normalized-data layer.
  assay <- "RNA"
  layer <- "data"
  if (!(assay %in% SeuratObject::Assays(pbmc))) stop("The expected RNA assay is missing.")
  available_layers <- SeuratObject::Layers(pbmc[[assay]], search = NA)
  if (!(layer %in% available_layers)) stop("An exact RNA/data layer is required; found: ",
                                          paste(available_layers, collapse = ", "))
  rna_data <- SeuratObject::LayerData(pbmc[[assay]], layer = layer)
  if (!inherits(rna_data, "sparseMatrix")) stop("Expected the tutorial's sparse RNA data matrix.")
  cell_ids <- colnames(rna_data)
  # Tutorial-specific guard: adapt when using your own dataset.
  stopifnot(length(cell_ids) == 2638L, !anyDuplicated(cell_ids))
  identities <- SeuratObject::Idents(pbmc)
  stopifnot(!anyDuplicated(names(identities)), setequal(names(identities), cell_ids))
  cell_types <- as.character(identities[cell_ids])
  stopifnot(!anyNA(cell_types))
  group_order <- levels(identities)  # Original labels and factor-level order.
  stopifnot(setequal(group_order, unique(cell_types)))
  metadata <- pbmc[[]][cell_ids, , drop = FALSE]
  stopifnot(identical(rownames(metadata), cell_ids))

  # EDIT FOR YOUR OBJECT: prespecified markers, not markers newly discovered by DE.
  genes <- c("CD3D", "CD3E", "IL7R", "CCR7", "LTB", "S100A4", "CD8A",
             "MS4A1", "CD79A", "CD79B", "CD37", "LYZ", "CD14", "S100A8",
             "S100A9", "FCGR3A", "MS4A7", "LST1", "NKG7", "GNLY", "PRF1",
             "GZMB", "FCER1A", "CST3", "PPBP", "PF4", "SDPR")
  missing_genes <- setdiff(genes, rownames(rna_data))
  if (length(missing_genes)) stop("Required markers missing: ", paste(missing_genes, collapse = ", "))
  # Select genes and exact cell IDs while sparse; densify ONLY 27 x 2,638 values.
  expression <- as.matrix(rna_data[genes, cell_ids, drop = FALSE])
  stopifnot(identical(rownames(expression), genes), identical(colnames(expression), cell_ids),
            all(is.finite(expression)))
  gene_mean <- rowMeans(expression)
  gene_sd <- apply(expression, 1L, stats::sd)  # Sample SD: denominator n - 1.
  if (any(!is.finite(gene_sd) | gene_sd == 0)) stop("A marker has undefined or zero variance.")
  z <- sweep(sweep(expression, 1L, gene_mean, "-"), 1L, gene_sd, "/")
  clipped <- z
  clipped[] <- pmax(-2, pmin(2, z))  # Display clipping only, after gene scaling.
  group_counts <- table(factor(cell_types, levels = group_order))
  # This is a stable grouping permutation, preserving source cell order inside groups.
  display_order <- order(match(cell_types, group_order), seq_along(cell_ids))
  cells <- data.frame(cell_id = cell_ids, source_cell_type = cell_types,
                      source_column = seq_along(cell_ids),
                      display_column = match(seq_along(cell_ids), display_order), metadata,
                      check.names = FALSE)
  utils::write.table(cells, file.path(output_dir, "cells.tsv"), sep = "\t", quote = FALSE, row.names = FALSE)
  utils::write.table(data.frame(gene = genes, mean_log_normalized = gene_mean, sample_sd = gene_sd),
                     file.path(output_dir, "genes.tsv"), sep = "\t", quote = FALSE, row.names = FALSE)

  # Numeric matrix + separate stable IDs and exact source labels cross the bridge.
  # pandas index/columns make the identity alignment explicit on the Python side.
  py <- reticulate::py_run_string("
def render_pbmc3k(values, genes, cell_ids, labels, levels, directory, display):
    import sys
    from pathlib import Path
    import numpy as np
    import pandas as pd
    import tilesig as ts
    values = np.asarray(values, dtype=np.float32)
    frame = pd.DataFrame(values, index=list(genes), columns=list(cell_ids))
    assert frame.index.is_unique and frame.columns.is_unique
    # Tutorial-specific shape guard: adapt alongside the panel and data source.
    assert frame.shape == (27, 2638) and np.isfinite(values).all()
    labels = pd.Series(list(labels), index=frame.columns, name='Source cell type')
    levels = list(levels)
    labels = labels.astype(pd.CategoricalDtype(categories=levels, ordered=True))
    assert labels.notna().all() and labels.index.equals(frame.columns)
    order = [cell for group in levels for cell in labels.index[labels == group]]
    # Set1 categories retain exact source labels; positions/gaps also identify groups.
    colors = dict(zip(levels, ['#E41A1C', '#377EB8', '#4DAF4A', '#984EA3',
                              '#FF7F00', '#B89B00', '#A65628', '#F781BF', '#777777']))
    annotation = ts.HeatmapAnnotation(
        df=labels.to_frame(), col={'Source cell type': colors},
        simple_anno_size=3.5, show_annotation_name=False, border=True,
        annotation_legend_param={'Source cell type': {
            'title': 'Source cell type', 'at': levels,
            'title_gp': {'fontsize': 10}, 'labels_gp': {'fontsize': 9}}})
    plot = ts.Heatmap(
        frame, name='Gene z score', ordering=None, z_score=False,
        row_order=list(genes), column_order=order, column_split=labels,
        row_cluster=False, col_cluster=False, cluster_dendrogram=False,
        row_dendrogram='none', column_dendrogram='none',
        top_annotation=annotation, show_colnames=False, show_rownames=True,
        row_names_side='left', row_names_gp={'fontsize': 9},
        col=ts.colorRamp2([-2, 0, 2], ['#2166AC', '#FFFFFF', '#B2182B']),
        vmin=-2, vmax=2, heatmap_legend_param={'at': [-2, 0, 2],
            'title_gp': {'fontsize': 10}, 'labels_gp': {'fontsize': 9}},
        column_title='PBMC3k: 27 canonical markers across all 2,638 retained cells',
        column_title_gp={'fontsize': 12, 'fontface': 'bold', 'col': '#171717'},
        # 240 mm at 300 dpi leaves >2638 body pixels even after the 8 gaps:
        # every input cell column has at least one raster pixel at this size.
        column_gap_mm=1.0, width=240, height=115, dpi=300,
        render_backend='cpu_tiled', use_gpu=False, use_raster=True,
        raster_resize_mat=False, cluster_border_width=1.0, heatmap_element_border=False)
    output = Path(directory)
    for extension in ['png', 'pdf', 'svg']:
        plot.save(output / ('seurat_pbmc3k_markers.' + extension))
    # RStudio display uses TileSig's native canvas in memory, no PNG readback.
    rgb = None
    if display:
        from matplotlib.figure import Figure
        rgb = np.asarray(plot.to_matplotlib(ax=Figure().add_subplot()).image.get_array())
    return {'rgb': rgb, 'versions': {'python': sys.version.split()[0],
            'python_executable': sys.executable, 'tilesig': ts.__version__,
            'numpy': np.__version__, 'pandas': pd.__version__},
            'colors': colors, 'display_cell_ids': order}

def render_top1000(values, genes, cell_ids, labels, levels, row_groups,
                     gene_order, directory, display):
    import base64
    import io
    import math
    import xml.etree.ElementTree as ET
    from pathlib import Path
    import numpy as np
    import pandas as pd
    from PIL import Image
    import tilesig as ts
    frame = pd.DataFrame(np.asarray(values, dtype=np.float32),
                         index=list(genes), columns=list(cell_ids))
    levels, gene_order = list(levels), list(gene_order)
    assert frame.index.is_unique and frame.columns.is_unique and np.isfinite(frame.values).all()
    labels = pd.Series(pd.Categorical(list(labels), categories=levels, ordered=True),
                       index=frame.columns, name='Source cell type')
    row_groups = pd.Series(pd.Categorical(list(row_groups), categories=levels, ordered=True),
                           index=frame.index, name='Highest observed mean')
    assert labels.notna().all() and row_groups.notna().all()
    row_levels = [group for group in levels if (row_groups == group).any()]
    cell_order = [cell for group in levels for cell in labels.index[labels == group]]
    # Set stable BETWEEN-block order in the input; native SVD then orders both
    # axes WITHIN each split. No explicit axis-order arguments override it.
    frame = frame.loc[gene_order, cell_order]
    labels = labels.loc[frame.columns]
    row_groups = row_groups.loc[frame.index]
    colors = dict(zip(levels, ['#E41A1C', '#377EB8', '#4DAF4A', '#984EA3',
                              '#FF7F00', '#B89B00', '#A65628', '#F781BF', '#777777']))
    top = ts.HeatmapAnnotation(df=labels.to_frame(), col={'Source cell type': colors},
        simple_anno_size=3.5, show_annotation_name=False, border=True,
        annotation_legend_param={'Source cell type': {'at': levels,
            'title_gp': {'fontsize': 10}, 'labels_gp': {'fontsize': 9}}})
    left = ts.rowAnnotation(df=row_groups.to_frame(), col={'Highest observed mean': colors},
        simple_anno_size=3.5, show_annotation_name=False, show_legend=False, border=True)
    # Explicit row_zscore keeps un-clipped sample z scores until raster averaging.
    # vmin/vmax then bound the COLOUR scale. Do not mix scale with z_score.
    plot = ts.Heatmap(frame, name='BlockMean z score', ordering=None, scale='row_zscore',
        row_split=row_groups, column_split=labels, top_annotation=top, left_annotation=left,
        row_cluster=True, col_cluster=True, cluster_dendrogram=False,
        row_within_block_order='svd', column_within_block_order='svd', random_state=42,
        row_dendrogram='none', column_dendrogram='none',
        row_title=[f'Max mean: {group}' for group in row_levels],
        row_title_rot=0, row_title_gp={'fontsize': 9},
        show_rownames=False, show_colnames=False,
        col=ts.colorRamp2([-1, 0, 1], ['#2166AC', '#FFFFFF', '#B2182B']),
        vmin=-1, vmax=1, heatmap_legend_param={'at': [-1, 0, 1],
            'title_gp': {'fontsize': 10}, 'labels_gp': {'fontsize': 9}},
        column_title=f'PBMC3k: top {len(genes):,} variance genes across all {len(cell_ids):,} retained cells',
        column_title_gp={'fontsize': 12, 'fontface': 'bold', 'col': '#171717'},
        row_gap_mm=1.5, column_gap_mm=1.0, width=240, height=140, dpi=180,
        render_backend='cpu_tiled', use_gpu=False, use_raster=True,
        raster_resize_mat=True, cluster_border_width=1.0, heatmap_element_border=False)
    output = Path(directory)
    for extension in ['png', 'pdf', 'svg']:
        plot.save(output / ('seurat_pbmc3k_top1000.' + extension))

    # Read actual numeric raster dimensions from the exported SVG. The numeric
    # body images carry pixelated style; separate category strips do not.
    # This proves reduction on both axes at the requested final canvas size.
    tiles = []
    for element in ET.parse(output / 'seurat_pbmc3k_top1000.svg').getroot().iter():
        if element.tag.endswith('image') and 'pixelated' in element.get('style', ''):
            uri = element.get('{http://www.w3.org/1999/xlink}href') or element.get('href')
            encoded = Image.open(io.BytesIO(base64.b64decode(uri.split(',', 1)[1])))
            tiles.append(dict(x=float(element.get('x')), y=float(element.get('y')),
                              width=float(element.get('width')), height=float(element.get('height')),
                              pixels_x=encoded.width, pixels_y=encoded.height))
    def axis_bands(axis, cross, length):
        first = min(tile[cross] for tile in tiles)
        line = sorted((tile for tile in tiles if abs(tile[cross] - first) < 1e-6),
                      key=lambda tile: tile[axis])
        bands = []
        for tile in line:
            start, end = tile[axis], tile[axis] + tile[length]
            pixels = tile['pixels_' + axis]
            if bands and abs(start - bands[-1]['end']) < 1e-6:
                bands[-1]['end'] = end
                bands[-1]['pixels'] += pixels
            else:
                bands.append(dict(start=start, end=end, pixels=pixels))
        return bands
    row_bands = axis_bands('y', 'x', 'height')
    column_bands = axis_bands('x', 'y', 'width')
    assert len(row_bands) == len(row_levels) and len(column_bands) == len(levels), 'Unexpected SVG split counts'
    row_stats = [dict(group=group, source_genes=int((row_groups == group).sum()),
                      output_pixels=band['pixels']) for group, band in zip(row_levels, row_bands)]
    column_stats = [dict(group=group, source_cells=int((labels == group).sum()),
                         output_pixels=band['pixels']) for group, band in zip(levels, column_bands)]
    assert all(item['output_pixels'] < item['source_genes'] for item in row_stats), 'Rows did not shrink'
    assert all(item['output_pixels'] < item['source_cells'] for item in column_stats), 'Columns did not shrink'
    rgb = None
    if display:
        from matplotlib.figure import Figure
        rgb = np.asarray(plot.to_matplotlib(ax=Figure().add_subplot()).image.get_array())
    # Evidence check on the prepared plot: values beyond the color domain still
    # exist before reduction. This is diagnostic inspection, not a new API.
    prepared = plot._matrix_sorted
    prepared_range = [float(np.min(prepared)), float(np.max(prepared))]
    mean_error = float(np.max(np.abs(np.mean(prepared, axis=1, dtype=np.float64))))
    sd_error = float(np.max(np.abs(np.std(prepared, axis=1, ddof=1, dtype=np.float64) - 1)))
    assert prepared_range[1] > 2, f'Unexpected clipped prepared range {prepared_range}'
    assert mean_error < 2e-6, f'Mean error {mean_error}'
    assert sd_error < 2e-5, f'SD error {sd_error}'
    return {'rgb': rgb, 'row_splits': row_stats, 'column_splits': column_stats,
            'split_blocks': len(row_levels) * len(levels),
            'numeric_raster_tiles': len(tiles), 'render_backend_report': dict(plot.render_report),
            'prepared_unclipped_z_range': prepared_range,
            'prepared_max_abs_gene_mean': mean_error,
            'prepared_max_abs_gene_sample_sd_minus_one': sd_error,
            'source_z_values_outside_color_limits': int(np.count_nonzero(np.abs(prepared) > 1)),
            'display_gene_ids': list(map(str, plot.row_names)),
            'display_cell_ids': list(map(str, plot.col_names)),
            'source_values': int(frame.size),
            'reduced_values': sum(item['output_pixels'] for item in row_stats) *
                              sum(item['output_pixels'] for item in column_stats)}
", local = TRUE)
  show_in_r <- interactive()
  rendered <- py$render_pbmc3k(clipped, genes, cell_ids, cell_types, group_order, output_dir, show_in_r)
  stopifnot(identical(unname(unlist(rendered$display_cell_ids)), cell_ids[display_order]))

  # LARGE VIEW: top 1,000 sample-variance RNA/data genes, using implicit zeros in
  # every mean and sample SD. No per-group normalization or DE is performed.
  message("Selecting the top 1,000 genes by all-cell RNA/data sample variance...")
  all_mean <- Matrix::rowMeans(rna_data)
  squared <- rna_data
  squared@x <- squared@x^2
  sum_squares <- Matrix::rowSums(squared)
  rm(squared)
  variance_numerator <- sum_squares - length(cell_ids) * all_mean^2
  variance_tolerance <- 100 * .Machine$double.eps *
    pmax(abs(sum_squares), length(cell_ids) * all_mean^2, 1)
  if (any(variance_numerator < -variance_tolerance, na.rm = TRUE)) {
    stop("Negative gene variance beyond floating-point cancellation tolerance.")
  }
  cancelled_negative <- is.finite(variance_numerator) & variance_numerator < 0
  variance_numerator[cancelled_negative] <- 0
  all_variance <- variance_numerator / (length(cell_ids) - 1L)
  eligible <- is.finite(all_mean) & is.finite(all_variance) & all_variance > 0
  eligible_positions <- which(eligible)
  variance_order <- order(-all_variance[eligible_positions], eligible_positions)
  if (length(eligible_positions) < 1000L) stop("Tutorial requires at least 1,000 nonconstant genes.")
  selected_positions <- eligible_positions[variance_order[seq_len(1000L)]]
  all_sd <- sqrt(all_variance[selected_positions])
  large_genes <- rownames(rna_data)[selected_positions]
  # Sparse group means use all cells in each original identity, including zeros.
  group_means <- vapply(group_order, function(group)
    Matrix::rowMeans(rna_data[selected_positions, cell_types == group, drop = FALSE]),
    numeric(length(large_genes)))
  group_z_means <- sweep(sweep(group_means, 1L, all_mean[selected_positions], "-"), 1L, all_sd, "/")
  # Descriptive grouping: the highest OBSERVED group mean of each gene's z score.
  # Exact ties choose the first source identity level, without randomization.
  winner <- max.col(group_z_means, ties.method = "first")
  winner_score <- group_z_means[cbind(seq_along(winner), winner)]
  ties <- rowSums(group_z_means == winner_score) > 1L
  runner_up <- group_z_means
  runner_up[cbind(seq_along(winner), winner)] <- -Inf
  runner_up_score <- apply(runner_up, 1L, max)
  contrast <- winner_score - runner_up_score
  row_groups <- group_order[winner]
  large_order <- order(winner, -contrast, seq_along(large_genes))
  large_gene_table <- data.frame(gene = large_genes, variance_rank = seq_along(large_genes),
    source_row = selected_positions, sample_variance = all_variance[selected_positions],
    highest_observed_mean_group = row_groups,
    highest_group_mean_z = winner_score, second_highest_group_mean_z = runner_up_score,
    highest_minus_second_mean_z = contrast, exact_winner_tie = ties,
    mean_log_normalized = all_mean[selected_positions], sample_sd = all_sd,
    display_row = match(seq_along(large_genes), large_order))
  utils::write.table(large_gene_table, file.path(output_dir, "large_genes.tsv"),
                     sep = "\t", quote = FALSE, row.names = FALSE)
  # Only now create the selected dense matrix; ~21 MB of doubles for PBMC3k.
  large_values <- as.matrix(rna_data[large_genes, cell_ids, drop = FALSE])
  large_rendered <- py$render_top1000(large_values, large_genes, cell_ids, cell_types,
    group_order, row_groups, large_genes[large_order], output_dir, show_in_r)
  rm(large_values)
  actual_genes <- unname(unlist(large_rendered$display_gene_ids))
  actual_cells <- unname(unlist(large_rendered$display_cell_ids))
  stopifnot(setequal(actual_genes, large_genes), setequal(actual_cells, cell_ids))
  large_gene_table$display_row <- match(large_genes, actual_genes)
  cells$marker_display_column <- cells$display_column
  cells$display_column <- match(cell_ids, actual_cells)
  # Export the ACTUAL native SVD order, while preserving original source IDs.
  utils::write.table(large_gene_table, file.path(output_dir, "large_genes.tsv"),
                     sep = "\t", quote = FALSE, row.names = FALSE)
  utils::write.table(cells, file.path(output_dir, "cells.tsv"), sep = "\t", quote = FALSE, row.names = FALSE)
  if (show_in_r) {
    rgb <- large_rendered$rgb  # The large view is the main RStudio Plots result.
    grid::grid.newpage()
    # Keep the native canvas aspect ratio when the RStudio Plots pane is resized.
    aspect <- dim(rgb)[2L] / dim(rgb)[1L]
    device_size <- grDevices::dev.size("in")
    device_aspect <- device_size[[1L]] / device_size[[2L]]
    grid::grid.raster(rgb / 255,
                      width = grid::unit(min(1, aspect / device_aspect), "npc"),
                      height = grid::unit(min(1, device_aspect / aspect), "npc"),
                      interpolate = FALSE)
  } else {
    message("Headless run: skipped the RStudio Plots display; native files were saved.")
  }
  capture.output(utils::sessionInfo(), file = file.path(output_dir, "sessionInfo.txt"))
  output_files <- c(paste0("seurat_pbmc3k_top1000.", c("png", "pdf", "svg")),
                    paste0("seurat_pbmc3k_markers.", c("png", "pdf", "svg")),
                    "cells.tsv", "genes.tsv", "large_genes.tsv", "sessionInfo.txt")
  report <- list(
    example = "TileSig + Seurat + reticulate: top-1000 split SVD/BlockMean and marker heatmaps",
    script_sha256 = sha256(script_path),
    files = setNames(lapply(file.path(output_dir, output_files), sha256), output_files),
    source_url = source_url, source_archive_sha256 = archive_sha256,
    source_archive_bytes = unname(file.info(archive)$size),
    source_object_member = member, source_object_sha256 = object_sha256,
    source_dataset_version = "pbmc3k.SeuratData 3.1.4",
    source_object_version = source_object_version,
    updated_object_version = as.character(pbmc@version),
    source_dimensions = list(genes = nrow(rna_data), retained_cells = ncol(rna_data)),
    assay = assay, layer = layer, assay_class = class(pbmc[[assay]])[[1L]],
    source_matrix_class = class(rna_data)[[1L]],
    selected_shape = c(length(genes), length(cell_ids)), selected_genes = genes,
    group_order = group_order, group_counts = as.list(group_counts),
    labels_from = "Idents(pbmc), aligned by exact names to RNA/data column IDs",
    normalization = "Stored tutorial RNA/data: LogNormalize, scale.factor=10000, log1p; not recomputed",
    transform = "Per-gene z=(x-mean(x))/sample_sd(x), all 2638 cells, ddof=1; clip [-2,2] after scaling",
    clipped_values = sum(abs(z) > 2),
    ordering = "Explicit marker order; source Idents factor levels; source cell order within each level",
    rendering = "Native cpu_tiled PNG/PDF/SVG; 240x115 mm body, 300 dpi; >2638 horizontal body pixels after gaps; raster_resize_mat=False; no shrinking or aggregation",
    borders = "1px outer rectangles on split blocks and borders on contiguous annotation groups; per-cell heatmap/annotation borders disabled",
    large_heatmap = list(
      source_genes = nrow(rna_data), retained_genes = length(large_genes),
      nonconstant_candidate_genes = sum(eligible),
      selection = "Top 1,000 all-cell RNA/data sample variances, decreasing; original source gene row breaks exact variance ties",
      variance_threshold = min(all_variance[selected_positions]),
      selected_gene_ids = large_genes,
      excluded_zero_variance = sum(is.finite(all_variance) & all_variance == 0),
      excluded_nonfinite = sum(!is.finite(all_mean) | !is.finite(all_variance)),
      excluded_gene_ids = list(
        zero_variance = as.list(rownames(rna_data)[is.finite(all_variance) & all_variance == 0]),
        nonfinite = as.list(rownames(rna_data)[!is.finite(all_mean) | !is.finite(all_variance)])),
      cancellation_negative_clamped_to_zero = sum(cancelled_negative),
      variance_tolerance = "100 * machine_epsilon * max(abs(sum_x_squared), n*mean_squared, 1)",
      row_group_definition = "Argmax of observed group mean of un-clipped per-gene all-cell z scores; implicit zeros included",
      row_group_order = group_order[group_order %in% row_groups],
      row_group_gene_counts = as.list(table(factor(row_groups, levels = group_order))),
      exact_winner_ties = sum(ties), tie_break = "First original source Idents level",
      initial_within_row_group_order = "Decreasing highest-minus-second-highest group mean z score; original source gene order breaks ties",
      within_row_group_order = "Native SVD angular ordering within each fixed split, all selected cell profiles, random_state=42",
      within_column_group_order = "Native SVD angular ordering within each source cell type, all selected gene profiles, random_state=42",
      display_orders = "Actual native row/cell IDs recorded in observed_raster display_gene_ids/display_cell_ids and TSV display positions",
      values = "Raw stored RNA/data handed to TileSig scale='row_zscore': all-cell per-gene sample-SD z scores; no clipping before BlockMean",
      color_limits = c(-1, 1),
      raster_resize_mat = TRUE, body_mm = c(240, 140), dpi = 180,
      aggregation = "Native NaN-aware arithmetic mean of un-clipped z scores in disjoint ceil-ended bins, separately within each split; colour clipping [-1,1] AFTER averaging; no averaging across gaps",
      borders = "81body split rectangles at1px; 9top+9left annotation group rectangles at0.75pt; no per-cell border grid",
      observed_raster = large_rendered[setdiff(names(large_rendered), "rgb")],
      interpretation = "Rows indicate highest observed group mean, not established cell-type specificity; small DC/Platelet groups have less stable means"),
    source_data_unchanged = identical(sha256(object_file), object_sha256),
    rstudio_display = if (show_in_r) "drawn via native canvas to grid.raster" else "skipped: non-interactive Rscript",
    colors = rendered$colors, python = rendered$versions,
    r = list(version = R.version.string, packages = setNames(lapply(required, function(x)
      as.character(utils::packageVersion(x))), required)),
    source_docs = c("https://github.com/satijalab/seurat-data",
                    "https://satijalab.org/seurat/articles/pbmc3k_tutorial.html",
                    "https://satijalab.github.io/seurat-object/reference/Layers.html",
                    "https://rstudio.github.io/reticulate/articles/calling_python.html",
                    "https://rstudio.github.io/reticulate/articles/versions.html"),
    interpretation = "Illustrative prespecified markers and source tutorial labels, not new DE, diagnosis or cell-fraction inference")
  jsonlite::write_json(report, file.path(output_dir, "seurat_pbmc3k_report.json"),
                       auto_unbox = TRUE, pretty = TRUE, digits = 12)
  message("Saved marker heatmap, exact cell/gene tables and run report to: ", output_dir)
  invisible(list(heatmap = rendered, report = report))
}

tilesig_seurat_result <- tilesig_seurat_example()

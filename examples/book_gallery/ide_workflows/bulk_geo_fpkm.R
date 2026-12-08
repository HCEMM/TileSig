# TileSig + RStudio: GEO bulk RNA-seq, 10,000 genes, PCA -> Leiden gene groups.
#
# In a FRESH RStudio R session, choose the Python environment containing
# TileSig and its optional single-cell algorithms, then source this whole file:
# Sys.setenv(RETICULATE_PYTHON = "/absolute/path/to/venv/bin/python")
# source("/absolute/path/to/bulk_geo_fpkm.R")
# Windows example: "C:/Users/you/tilesig-env/Scripts/python.exe"
#
# Command line, from any working directory:
# RETICULATE_PYTHON=/absolute/path/to/venv/bin/python \
#   Rscript /absolute/path/to/bulk_geo_fpkm.R /absolute/output /absolute/data-cache
# Optional: TILESIG_BULK_OUTPUT and TILESIG_BULK_DATA_DIR; positional arguments
# override them under Rscript. Nothing is installed by this script.
# R packages: reticulate, digest, jsonlite. Python: tilesig[single-cell].
#
# OWN DATA: set TILESIG_BULK_AUTORUN=no before source() to define functions only.
# render_bulk_dataframe(expression_df, sample_annotation, "my-output", top_n=1000L)
# expression_df: first column 'Gene', remaining columns numeric nonnegative FPKM.
# sample_annotation: sample_id exactly matching expression column names and
# disease_state containing your explicit, nonmissing group labels. Extra sample
# metadata columns are retained. One or more groups and >=2 samples are allowed.
# These are FPKM values, not counts; no DE/count-model analysis is performed.

.bulk_script_location <- local({
  files <- Filter(Negate(is.null), lapply(sys.frames(), function(frame) frame$ofile))
  cli <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
  path <- if (length(files)) tail(files, 1)[[1]] else
    if (length(cli)) sub("^--file=", "", cli[[1]]) else
      stop("Run the complete file with source() or Rscript.")
  list(path = normalizePath(path, mustWork = TRUE), sourced = length(files) > 0L)
})

.bulk_require_r <- function() {
  packages <- c("reticulate", "digest", "jsonlite")
  missing <- packages[!vapply(packages, requireNamespace, logical(1), quietly = TRUE)]
  if (length(missing)) stop("Install required R packages first: ", paste(missing, collapse = ", "))
  packages
}

.bulk_sha256 <- function(path) digest::digest(file = path, algo = "sha256")

.bulk_download <- function(url, path, expected_sha256) {
  if (!file.exists(path)) {
    temporary <- paste0(path, ".part")
    on.exit(unlink(temporary), add = TRUE)
    previous_timeout <- getOption("timeout")
    options(timeout = max(600L, previous_timeout))
    on.exit(options(timeout = previous_timeout), add = TRUE)
    utils::download.file(url, temporary, mode = "wb", method = "libcurl")
    if (!identical(.bulk_sha256(temporary), expected_sha256)) stop("Downloaded data SHA-256 mismatch: ", url)
    if (!file.rename(temporary, path)) stop("Could not move verified download into cache.")
  }
  if (!identical(.bulk_sha256(path), expected_sha256)) stop("Cached data SHA-256 mismatch: ", path)
  path
}

read_geo_bulk_annotation <- function(series_matrix_path) {
  # GEO Series Matrix is used for metadata; the supplementary FPKM file contains
  # expression. R reads both gzip files directly, without Python download/import.
  lines <- readLines(gzfile(series_matrix_path), warn = FALSE)
  sample_line <- function(key) {
    selected <- lines[startsWith(lines, paste0(key, "\t"))]
    if (length(selected) != 1L) stop("Expected one metadata line: ", key)
    fields <- utils::read.delim(text = selected, header = FALSE, quote = '"',
      stringsAsFactors = FALSE, check.names = FALSE, na.strings = character())
    unname(as.character(unlist(fields[1L, -1L, drop = FALSE])))
  }
  titles <- sample_line("!Sample_title")
  gsm <- sample_line("!Sample_geo_accession")
  characteristics <- lines[startsWith(lines, "!Sample_characteristics_ch1\t")]
  disease_lines <- characteristics[grepl('"disease state: ', characteristics, fixed = TRUE)]
  if (length(disease_lines) != 1L) stop("Expected exactly one GEO disease-state characteristic line.")
  values <- utils::read.delim(text = disease_lines, header = FALSE, quote = '"',
    stringsAsFactors = FALSE, check.names = FALSE, na.strings = character())
  disease <- sub("^disease state: ", "", as.character(unlist(values[1L, -1L, drop = FALSE])))
  stopifnot(length(titles) == length(gsm), length(gsm) == length(disease))
  data.frame(sample_id = titles, geo_accession = gsm, disease_state = disease,
             source_metadata_column = seq_along(titles), stringsAsFactors = FALSE)
}

render_bulk_dataframe <- function(expression_df, sample_annotation, output_dir,
    top_n = 10000L, group_order = NULL, display = interactive(),
    source_provenance = list(), title = NULL, color_limit = 2,
    script_path = .bulk_script_location$path) {
  packages <- .bulk_require_r()
  python <- Sys.getenv("RETICULATE_PYTHON", unset = "")
  if (!nzchar(python) || !file.exists(python)) {
    stop('Set RETICULATE_PYTHON to the absolute Python executable containing ',
         'TileSig and its single-cell extras. Restart RStudio R first.')
  }
  # Keep a virtual environment's executable path rather than resolving its symlink.
  reticulate::use_python(python, required = TRUE)
  dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
  output_dir <- normalizePath(output_dir, mustWork = TRUE)
  if (!nzchar(Sys.getenv("MPLCONFIGDIR"))) Sys.setenv(MPLCONFIGDIR = file.path(output_dir, ".matplotlib"))
  dir.create(Sys.getenv("MPLCONFIGDIR"), recursive = TRUE, showWarnings = FALSE)
  if (length(top_n) != 1L || !is.finite(top_n) || top_n != as.integer(top_n) || top_n < 3L) {
    stop("top_n must be an integer >=3 for PCA/Leiden gene clustering.")
  }
  top_n <- as.integer(top_n)
  if (length(color_limit) != 1L || !is.finite(color_limit) || color_limit <= 0) stop("color_limit must be positive.")
  if (!is.data.frame(expression_df) || !identical(names(expression_df)[[1L]], "Gene")) {
    stop("expression_df must be a data.frame with first column Gene and numeric FPKM sample columns.")
  }
  if (ncol(expression_df) < 3L || !all(vapply(expression_df[-1L], is.numeric, logical(1)))) {
    stop("At least two numeric FPKM sample columns are required.")
  }
  sample_ids <- names(expression_df)[-1L]
  if (anyDuplicated(sample_ids) || anyNA(sample_ids) || any(!nzchar(sample_ids))) stop("Sample IDs must be unique and nonmissing.")
  if (!all(c("sample_id", "disease_state") %in% names(sample_annotation))) {
    stop("sample_annotation requires sample_id and disease_state columns.")
  }
  sample_annotation <- as.data.frame(sample_annotation, stringsAsFactors = FALSE)
  sample_annotation$sample_id <- as.character(sample_annotation$sample_id)
  sample_annotation$disease_state <- as.character(sample_annotation$disease_state)
  if (anyDuplicated(sample_annotation$sample_id) ||
      !setequal(sample_ids, sample_annotation$sample_id)) stop("Metadata sample IDs must match expression columns exactly, once each.")
  samples <- sample_annotation[match(sample_ids, sample_annotation$sample_id), , drop = FALSE]
  stopifnot(identical(samples$sample_id, sample_ids))
  if (anyNA(samples$disease_state) || any(!nzchar(trimws(samples$disease_state)))) stop("Explicit nonmissing sample groups are required.")
  if (is.null(group_order)) group_order <- unique(samples$disease_state)
  group_order <- as.character(group_order)
  if (anyDuplicated(group_order) || !setequal(group_order, samples$disease_state)) stop("group_order must name each observed sample group exactly once.")

  # Explicit data cleaning: no guessed repair of spreadsheet-converted symbols,
  # no summation of duplicated symbols, and no numeric imputation.
  symbols <- trimws(as.character(expression_df$Gene))
  source_row <- seq_len(nrow(expression_df))
  missing_symbol <- is.na(symbols) | symbols %in% c("", "NA", "N/A", "NaN", "NULL")
  date_pattern <- "^[0-9]{1,2}-(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)$"
  date_symbol <- !missing_symbol & grepl(date_pattern, symbols, ignore.case = TRUE)
  fpkm <- as.matrix(expression_df[-1L])
  if (any(!is.finite(fpkm)) || any(fpkm < 0)) stop("FPKM must be finite and nonnegative; no imputation or count substitution is performed.")
  log_values <- log2(fpkm + 1)
  rm(fpkm)
  mean_log <- rowMeans(log_values)
  sample_variance <- apply(log_values, 1L, stats::var)  # Denominator n_samples−1.
  valid <- which(!missing_symbol & !date_symbol)
  duplicate_groups <- sum(table(symbols[valid]) > 1L)
  priority <- valid[order(symbols[valid], -mean_log[valid], source_row[valid])]
  representatives <- sort(priority[!duplicated(symbols[priority])])
  eligible <- representatives[is.finite(sample_variance[representatives]) & sample_variance[representatives] > 0]
  ranking <- eligible[order(-sample_variance[eligible], source_row[eligible])]
  if (length(ranking) < top_n) stop("Only ", length(ranking), " eligible genes; choose a smaller top_n.")
  selected <- ranking[seq_len(top_n)]
  gene_ids <- symbols[selected]
  values <- log_values[selected, , drop = FALSE]
  rownames(values) <- gene_ids
  means <- mean_log[selected]
  sds <- sqrt(sample_variance[selected])
  z_profiles <- sweep(sweep(values, 1L, means, "-"), 1L, sds, "/")
  stopifnot(!anyDuplicated(gene_ids), all(is.finite(z_profiles)))
  rm(log_values)
  pca_components <- min(20L, top_n - 1L, length(sample_ids) - 1L)
  neighbors <- min(15L, top_n - 1L)
  if (is.null(title)) title <- sprintf("Bulk RNA-seq: %s variance-ranked genes across %s samples",
                                       format(top_n, big.mark = ","), length(sample_ids))

  # All imports live inside the function: source(..., local=new.env()) works too.
  py <- reticulate::py_run_string("
def render_bulk(values, z_profiles, genes, sample_ids, labels, levels, directory,
                title, color_limit, pca_components, neighbors, display):
    import base64
    import colorsys
    import io
    import sys
    import xml.etree.ElementTree as ET
    from importlib import metadata
    from pathlib import Path
    import numpy as np
    import pandas as pd
    from PIL import Image
    from matplotlib import colormaps
    from matplotlib.colors import to_hex
    import tilesig as ts
    import hashlib
    import json
    import scipy.linalg
    import sklearn.decomposition
    from threadpoolctl import threadpool_limits, threadpool_info
    # Load numeric libraries BEFORE discovering their pools. This recipe scopes
    # PCA, Leiden, local SVD and rendering to one thread and restores caller limits.
    @threadpool_limits.wrap(limits=1)
    def compute():
        nonlocal genes, sample_ids, levels, z_profiles
        genes, sample_ids, levels = list(genes), list(sample_ids), list(levels)
        frame = pd.DataFrame(np.asarray(values, dtype=np.float64), index=genes, columns=sample_ids)
        z_profiles = np.asarray(z_profiles, dtype=np.float64)
        input_z_sha256 = hashlib.sha256(np.ascontiguousarray(z_profiles, dtype='<f8').tobytes()).hexdigest()
        input_gene_ids_sha256 = hashlib.sha256(json.dumps(genes, ensure_ascii=False,
            separators=(',', ':')).encode('utf-8')).hexdigest()
        pool_fields = ['user_api', 'internal_api', 'num_threads', 'prefix', 'version', 'threading_layer']
        pools = [{key: pool.get(key) for key in pool_fields} for pool in threadpool_info()]
        assert all(pool['num_threads'] == 1 for pool in pools)
        assert frame.index.is_unique and frame.columns.is_unique and np.isfinite(frame.values).all()
        budget = 512 * 1024**2
        pca = ts.run_algorithm(z_profiles, 'pca', kind='reduction',
            parameters={'n_components': int(pca_components), 'svd_solver': 'randomized'},
            item_ids=genes, input_kind='matrix', random_state=42, max_bytes=budget)
        leiden = ts.run_algorithm(pca.embedding, 'leiden',
            parameters={'n_neighbors': int(neighbors), 'resolution': 1.0},
            item_ids=pca.item_ids, input_kind='embedding', random_state=42, max_bytes=budget)
        native_labels = leiden.labels.reindex(genes).astype(str)
        native_order = sorted(native_labels.unique(), key=int)
        label_map = {native: f'L{int(native) + 1:02d}' for native in native_order}
        cluster_order = [label_map[native] for native in native_order]
        row_groups = native_labels.map(label_map).rename('Leiden gene group')
        row_groups = row_groups.astype(pd.CategoricalDtype(cluster_order, ordered=True))
        column_groups = pd.Series(pd.Categorical(list(labels), categories=levels, ordered=True),
                                  index=sample_ids, name='Source disease state')
        assert row_groups.notna().all() and column_groups.notna().all()
        initial_rows = [gene for group in cluster_order for gene in row_groups.index[row_groups == group]]
        initial_columns = [sample for group in levels for sample in column_groups.index[column_groups == group]]
        frame = frame.loc[initial_rows, initial_columns]
        row_groups = row_groups.loc[frame.index]
        column_groups = column_groups.loc[frame.columns]
        def category_colors(names, palette):
            cmap = colormaps[palette]
            base = list(cmap.colors)
            colors = []
            for index in range(len(names)):
                rgb = base[index] if index < len(base) else colorsys.hls_to_rgb(
                    (index * 0.618033988749895) % 1, 0.48, 0.60)
                colors.append(to_hex(rgb))
            return dict(zip(names, colors))
        disease_colors = category_colors(levels, 'Set1')
        cluster_colors = category_colors(cluster_order, 'tab20')
        top = ts.HeatmapAnnotation(df=column_groups.to_frame(),
            col={'Source disease state': disease_colors}, simple_anno_size=3.5,
            show_annotation_name=False, border=True,
            annotation_legend_param={'Source disease state': {'at': levels,
                'title_gp': {'fontsize': 10}, 'labels_gp': {'fontsize': 9}}})
        left = ts.rowAnnotation(df=row_groups.to_frame(),
            col={'Leiden gene group': cluster_colors}, simple_anno_size=3.5,
            show_annotation_name=False, border=True,
            annotation_legend_param={'Leiden gene group': {'at': cluster_order,
                'title_gp': {'fontsize': 10}, 'labels_gp': {'fontsize': 8}}})
        cluster_sizes = {group: int((row_groups == group).sum()) for group in cluster_order}
        plot = ts.Heatmap(frame, name='BlockMean gene z score', ordering=None, scale='row_zscore',
            row_split=row_groups, column_split=column_groups,
            row_cluster=True, col_cluster=True, cluster_dendrogram=False,
            row_within_block_order='svd', column_within_block_order='svd', random_state=42,
            row_dendrogram='none', column_dendrogram='none', top_annotation=top, left_annotation=left,
            row_title=[f'{group} · n={cluster_sizes[group]:,}' for group in cluster_order],
            row_title_rot=0, row_title_gp={'fontsize': 8},
            show_rownames=False, show_colnames=True, column_names_rot=90,
            column_names_gp={'fontsize': 7.5},
            col=ts.colorRamp2([-color_limit, 0, color_limit], ['#2166AC', '#FFFFFF', '#B2182B']),
            vmin=-color_limit, vmax=color_limit,
            heatmap_legend_param={'at': [-color_limit, 0, color_limit],
                'title_gp': {'fontsize': 10}, 'labels_gp': {'fontsize': 9}},
            column_title=title, column_title_gp={'fontsize': 12, 'fontface': 'bold', 'col': '#171717'},
            row_gap_mm=1.2, column_gap_mm=1.0, width=240, height=180, dpi=180,
            render_backend='cpu_tiled', use_gpu=False, use_raster=True,
            raster_resize_mat=True, cluster_border_width=1.0, heatmap_element_border=False)
        output = Path(directory)
        stem = f'bulk_geo_fpkm_top{len(genes)}'
        for extension in ['png', 'pdf', 'svg']:
            plot.save(output / (stem + '.' + extension))
    
        # Actual numeric raster dimensions, separate from the category-strip images.
        tiles = []
        for element in ET.parse(output / (stem + '.svg')).getroot().iter():
            if element.tag.endswith('image') and 'pixelated' in element.get('style', ''):
                uri = element.get('{http://www.w3.org/1999/xlink}href') or element.get('href')
                encoded = Image.open(io.BytesIO(base64.b64decode(uri.split(',', 1)[1])))
                tiles.append(dict(x=float(element.get('x')), y=float(element.get('y')),
                    width=float(element.get('width')), height=float(element.get('height')),
                    pixels_x=encoded.width, pixels_y=encoded.height))
        def bands(axis, cross, length):
            first = min(tile[cross] for tile in tiles)
            line = sorted((tile for tile in tiles if abs(tile[cross] - first) < 1e-6),
                          key=lambda tile: tile[axis])
            result = []
            for tile in line:
                start, end = tile[axis], tile[axis] + tile[length]
                if result and abs(start - result[-1]['end']) < 1e-6:
                    result[-1]['end'] = end
                    result[-1]['pixels'] += tile['pixels_' + axis]
                else:
                    result.append(dict(start=start, end=end, pixels=tile['pixels_' + axis]))
            return result
        row_bands, column_bands = bands('y', 'x', 'height'), bands('x', 'y', 'width')
        assert len(row_bands) == len(cluster_order) and len(column_bands) == len(levels)
        row_stats = [dict(group=group, source_genes=cluster_sizes[group], output_pixels=band['pixels'])
                     for group, band in zip(cluster_order, row_bands)]
        column_stats = [dict(group=group, source_samples=int((column_groups == group).sum()),
                            output_pixels=band['pixels']) for group, band in zip(levels, column_bands)]
        assert all(item['output_pixels'] >= item['source_samples'] for item in column_stats)
        prepared = plot._matrix_sorted  # Diagnostic check; not a new import API.
        raw_range = [float(np.min(prepared)), float(np.max(prepared))]
        rgb = None
        if display:
            from matplotlib.figure import Figure
            rgb = np.asarray(plot.to_matplotlib(ax=Figure().add_subplot()).image.get_array())
        distributions = ['tilesig', 'numpy', 'pandas', 'scipy', 'scikit-learn', 'matplotlib',
                         'opencv-python', 'igraph', 'leidenalg', 'threadpoolctl']
        versions = {}
        for distribution in distributions:
            try:
                versions[distribution] = metadata.version(distribution)
            except metadata.PackageNotFoundError:
                versions[distribution] = 'distribution metadata unavailable'
        versions['tilesig'] = ts.__version__
        return {'rgb': rgb, 'pca_report': dict(pca.report), 'leiden_report': dict(leiden.report),
            'input_z_sha256': input_z_sha256, 'input_gene_ids_sha256': input_gene_ids_sha256,
            'numeric_threadpools': pools,
            'cluster_native': native_labels.reindex(genes).tolist(),
            'cluster_display': [label_map[value] for value in native_labels.reindex(genes)],
            'cluster_label_map': label_map, 'cluster_sizes': cluster_sizes,
            'display_gene_ids': list(map(str, plot.row_names)),
            'display_sample_ids': list(map(str, plot.col_names)),
            'row_splits': row_stats, 'column_splits': column_stats,
            'source_values': int(frame.size),
            'numeric_bins': sum(min(item['source_genes'], item['output_pixels']) for item in row_stats) *
                            sum(min(item['source_samples'], item['output_pixels']) for item in column_stats),
            'encoded_raster_values': sum(item['output_pixels'] for item in row_stats) *
                                     sum(item['output_pixels'] for item in column_stats),
            'prepared_unclipped_z_range': raw_range, 'render_report': dict(plot.render_report),
            'disease_colors': disease_colors, 'cluster_colors': cluster_colors,
            'versions': versions, 'python': sys.version.split()[0], 'python_executable': sys.executable}
    return compute()
", local = TRUE)
  message("Running native PCA → Leiden gene grouping and rendering the bulk heatmap...")
  result <- py$render_bulk(values, z_profiles, gene_ids, sample_ids, samples$disease_state,
    as.list(group_order), output_dir, title, color_limit, as.integer(pca_components), as.integer(neighbors), display)
  actual_genes <- unname(unlist(result$display_gene_ids))
  actual_samples <- unname(unlist(result$display_sample_ids))
  stopifnot(setequal(actual_genes, gene_ids), setequal(actual_samples, sample_ids))
  genes <- data.frame(gene = gene_ids, variance_rank = seq_len(top_n), source_row = selected,
    mean_log2_fpkm_plus_one = means, sample_variance = sample_variance[selected], sample_sd = sds,
    leiden_native = unname(unlist(result$cluster_native)),
    leiden_group = unname(unlist(result$cluster_display)), display_row = match(gene_ids, actual_genes))
  samples$source_expression_column <- seq_along(sample_ids)
  samples$display_column <- match(sample_ids, actual_samples)
  utils::write.table(genes, file.path(output_dir, "genes.tsv"), sep = "\t", quote = FALSE, row.names = FALSE)
  utils::write.table(samples, file.path(output_dir, "samples.tsv"), sep = "\t", quote = FALSE, row.names = FALSE)
  if (display) {
    rgb <- result$rgb
    grid::grid.newpage()
    aspect <- dim(rgb)[2L] / dim(rgb)[1L]
    size <- grDevices::dev.size("in")
    device_aspect <- size[[1L]] / size[[2L]]
    grid::grid.raster(rgb / 255, width = grid::unit(min(1, aspect / device_aspect), "npc"),
      height = grid::unit(min(1, device_aspect / aspect), "npc"), interpolate = FALSE)
  } else message("Headless run: skipped RStudio Plots display; native files were saved.")
  capture.output(utils::sessionInfo(), file = file.path(output_dir, "sessionInfo.txt"))
  output_files <- c(paste0("bulk_geo_fpkm_top", top_n, ".", c("png", "pdf", "svg")),
                    "genes.tsv", "samples.tsv", "sessionInfo.txt")
  report <- list(example = "Bulk FPKM dataframe → PCA/Leiden gene splits → native TileSig",
    script_sha256 = .bulk_sha256(script_path),
    files = setNames(lapply(file.path(output_dir, output_files), .bulk_sha256), output_files),
    sources = source_provenance, source_shape = c(nrow(expression_df), length(sample_ids)),
    selected_shape = c(top_n, length(sample_ids)),
    preprocessing = list(input_unit = "FPKM", transform = "log2(FPKM + 1); no re-normalization",
      gene_symbols = "Trim whitespace; reject missing and date-like symbols; no guessed symbol repair",
      date_regex = date_pattern, excluded_missing_symbol_rows = sum(missing_symbol),
      excluded_date_like_rows = sum(date_symbol), date_like_labels = sort(unique(symbols[date_symbol])),
      eligible_symbol_rows = length(valid), duplicate_symbol_groups = duplicate_groups,
      duplicate_rows_discarded = length(valid) - length(representatives), unique_eligible_genes = length(representatives),
      duplicate_policy = "Keep row with highest mean(log2(FPKM+1)); exact ties use lowest original source_row; never sum",
      excluded_zero_variance_representatives = sum(sample_variance[representatives] == 0),
      nonconstant_candidates = length(eligible), selection = "Decreasing sample variance of log2(FPKM+1); exact ties use original source_row",
      variance_denominator = length(sample_ids) - 1L, top_n = top_n,
      variance_threshold = sample_variance[selected[[top_n]]],
      next_variance = if (length(ranking) > top_n) sample_variance[ranking[[top_n + 1L]]] else NULL),
    sample_alignment = "Exact join: expression column names = sample_annotation sample_id; no positional metadata assignment",
    group_order = group_order, group_counts = as.list(table(factor(samples$disease_state, levels = group_order))),
    reproducibility = list(blas_threads = 1L, openmp_threads = 1L,
      scope = "Python PCA, Leiden, within-block SVD and rendering; caller thread limits restored after the call",
      input_z_format = "Row-major little-endian float64, variance-ranked genes by original expression sample order",
      input_z_sha256 = result$input_z_sha256, input_gene_ids_sha256 = result$input_gene_ids_sha256,
      numeric_threadpools = result$numeric_threadpools),
    clustering = list(unit = "Genes, not samples", input = "Unclipped sample-SD gene z profiles across all selected samples",
      pca_components = pca_components, pca = result$pca_report,
      leiden_neighbors = neighbors, leiden_resolution = 1, seed = 42, leiden = result$leiden_report,
      native_to_display_label = result$cluster_label_map, cluster_sizes = result$cluster_sizes),
    rendering = list(scale = "Explicit native row_zscore, sample SD; raw z retained until averaging",
      color_limits = c(-color_limit, color_limit), body_mm = c(240, 180), dpi = 180,
      within_row_group = "Native SVD", within_column_group = "Native SVD", seed = 42,
      raster_resize_mat = TRUE, aggregation = "Native arithmetic BlockMean of unclipped z values within each split; colour clipping afterward; all sample columns visible",
      borders = "1px split-block outlines and 0.75pt annotation-group borders; no per-cell heatmap/annotation grid",
      observed = result[c("row_splits", "column_splits", "source_values", "numeric_bins", "encoded_raster_values",
        "prepared_unclipped_z_range", "render_report", "disease_colors", "cluster_colors")]),
    display_orders = list(genes = actual_genes, samples = actual_samples),
    rstudio_display = if (display) "drawn via native canvas to grid.raster" else "skipped: non-interactive Rscript",
    versions = list(r = R.version.string, r_packages = setNames(lapply(packages, function(package)
      as.character(utils::packageVersion(package))), packages), python = result$python,
      python_executable = result$python_executable, python_packages = result$versions),
    interpretation = "Descriptive gene-profile communities and original sample groups; not DE, diagnosis or causal disease progression; repeated patients are not modeled")
  jsonlite::write_json(report, file.path(output_dir, "bulk_geo_fpkm_report.json"),
    auto_unbox = TRUE, pretty = TRUE, digits = 15)
  message("Saved bulk heatmap, gene/sample tables and provenance report to: ", output_dir)
  invisible(list(genes = genes, samples = samples, report = report, python_result = result))
}

run_geo_bulk_example <- function() {
  .bulk_require_r()
  script_dir <- dirname(.bulk_script_location$path)
  args <- if (.bulk_script_location$sourced) character() else commandArgs(trailingOnly = TRUE)
  if (length(args) > 2L) stop("Usage: Rscript bulk_geo_fpkm.R [output-directory] [data-cache]")
  output_dir <- if (length(args) >= 1L) args[[1L]] else
    Sys.getenv("TILESIG_BULK_OUTPUT", file.path(script_dir, "bulk-geo-output"))
  data_dir <- if (length(args) >= 2L) args[[2L]] else
    Sys.getenv("TILESIG_BULK_DATA_DIR", file.path(script_dir, "bulk-geo-data"))
  dir.create(data_dir, recursive = TRUE, showWarnings = FALSE)
  urls <- c(expression = "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE114nnn/GSE114564/suppl/GSE114564_Liver_Cancer_FPKM.txt.gz",
            metadata = "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE114nnn/GSE114564/matrix/GSE114564_series_matrix.txt.gz")
  hashes <- c(expression = "6bb0eba364c3c386f006af595538124b6511d23cdca468c87cfb8af04dc71bce",
              metadata = "6d5a2d99d50db397cbcb31d5252ebff3b992b1c46a3bf99d82c28cc3bd5eb855")
  files <- vapply(names(urls), function(key)
    .bulk_download(urls[[key]], file.path(data_dir, basename(urls[[key]])), hashes[[key]]), character(1))
  message("Reading the GEO FPKM table and sample annotations in R...")
  expression_df <- utils::read.delim(gzfile(files[["expression"]]), check.names = FALSE,
    stringsAsFactors = FALSE, quote = "", na.strings = character())
  annotation <- read_geo_bulk_annotation(files[["metadata"]])
  groups <- c("Normal", "Chronic hepatitis", "Liver Cirrhosis", "Dysplastic nodule", "Early HCC", "Advanced HCC")
  # Dataset-specific checks belong here; the reusable dataframe function above
  # accepts your own matrix dimensions and explicit sample groups.
  stopifnot(nrow(expression_df) == 60251L, ncol(expression_df) - 1L == 118L,
    setequal(annotation$disease_state, groups),
    identical(as.integer(table(factor(annotation$disease_state, levels = groups))), c(15L, 20L, 10L, 10L, 18L, 45L)))
  provenance <- list(accession = "GSE114564", geo_page = "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE114564",
    urls = as.list(urls), sha256 = as.list(hashes), bytes = as.list(setNames(file.info(files)$size, names(files))),
    samples = 118L, reported_patients = 86L,
    patient_count_source = "GEO overall design; patient IDs/pairing are not inferred from sample titles",
    metadata_join_key = "Sample_title matches FPKM header exactly; metadata order differs")
  render_bulk_dataframe(expression_df, annotation, output_dir, top_n = 10000L,
    group_order = groups, source_provenance = provenance,
    title = "GSE114564: 10,000 variance-ranked genes across 118 liver tissue samples", color_limit = 2)
}

if (!identical(tolower(Sys.getenv("TILESIG_BULK_AUTORUN", "yes")), "no")) {
  bulk_geo_result <- run_geo_bulk_example()
}

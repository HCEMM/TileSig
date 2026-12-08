# Isolated R ComplexHeatmap worker for a real matrix in a frozen split order.
elapsed <- function() proc.time()[["elapsed"]]

positive_ints <- function(values, name) {
    if (!is.numeric(values) || !length(values) || any(!is.finite(values)) ||
        any(values < 1 | values > .Machine$integer.max | values != floor(values))) {
        stop(name, " must contain positive integers")
    }
    as.integer(values)
}

positive_int <- function(value, name) {
    if (length(value) != 1L) stop(name, " must contain one integer")
    positive_ints(value, name)
}

read_matrix <- function(path, rows, columns) {
    expected_bytes <- as.double(rows) * columns * 4
    if (!isTRUE(file.info(path)$size == expected_bytes)) {
        stop("Unexpected size for the little-endian float32 input")
    }
    input <- file(path, "rb")
    on.exit(close(input))
    # Convert whole source rows at a time without holding two full R doubles
    # matrices in memory. Each binary row is one column before the transpose.
    slab_rows <- as.integer(max(1, min(rows, floor(32 * 1024^2 / (8 * columns)))))
    matrix_data <- matrix(NA_real_, nrow = rows, ncol = columns)
    for (first in seq.int(1L, rows, by = slab_rows)) {
        last <- min(rows, as.double(first) + slab_rows - 1L)
        count <- last - first + 1L
        values <- readBin(input, "numeric", n = count * columns, size = 4, endian = "little")
        if (length(values) != count * columns) stop("Unexpected end of float32 input")
        dim(values) <- c(columns, count)
        matrix_data[seq.int(first, last), ] <- t(values)
    }
    matrix_data
}

split_factor <- function(counts) {
    levels <- seq_along(counts)
    factor(rep(levels, counts), levels = levels)
}

same_order <- function(order, counts) {
    # ComplexHeatmap returns a vector for exactly one slice and a list otherwise.
    if (!is.list(order)) order <- list(order)
    identical(as.integer(lengths(order)), counts) &&
        identical(as.integer(unlist(order, use.names = FALSE)), seq_len(sum(counts)))
}

render <- function(matrix_data, cfg, row_counts, col_counts, gap_px) {
    gap <- grid::unit(gap_px / cfg$dpi, "inches")
    heatmap <- ComplexHeatmap::Heatmap(
        matrix_data, name = "GeneScore",
        col = circlize::colorRamp2(
            c(cfg$limits[1], mean(cfg$limits), cfg$limits[2]),
            c("#2166ac", "#ffffff", "#b2182b"), space = "sRGB"
        ),
        row_order = seq_len(nrow(matrix_data)), column_order = seq_len(ncol(matrix_data)),
        row_split = split_factor(row_counts), column_split = split_factor(col_counts),
        cluster_rows = FALSE, cluster_columns = FALSE,
        cluster_row_slices = FALSE, cluster_column_slices = FALSE,
        show_row_dend = FALSE, show_column_dend = FALSE,
        row_title = NULL, column_title = NULL,
        show_row_names = FALSE, show_column_names = FALSE, show_heatmap_legend = FALSE,
        row_gap = gap, column_gap = gap, border = FALSE, na_col = "#cccccc",
        width = grid::unit(cfg$width / cfg$dpi, "inches"),
        height = grid::unit(cfg$height / cfg$dpi, "inches"),
        use_raster = TRUE, raster_device = "png", raster_quality = cfg$dpi / 72,
        raster_device_param = list(type = "cairo", antialias = "none"),
        raster_resize_mat = FALSE, raster_by_magick = FALSE
    )
    grDevices::png(cfg$output_path, width = cfg$width, height = cfg$height, units = "px",
                   res = cfg$dpi, bg = "white", type = "cairo", antialias = "none")
    device <- grDevices::dev.cur()
    on.exit(invisible(grDevices::dev.off(device)))
    ComplexHeatmap::draw(heatmap, padding = grid::unit(rep(0, 4), "mm"))
}

main <- function() {
    args <- commandArgs(trailingOnly = TRUE)
    if (length(args) != 1L) stop("Usage: Rscript worker.R RUN_DIRECTORY")
    script <- sub("^--file=", "", grep("^--file=", commandArgs(), value = TRUE))
    root <- dirname(dirname(dirname(normalizePath(script, mustWork = TRUE))))
    .libPaths(c(file.path(root, ".r-library"), .libPaths()))
    cfg <- jsonlite::fromJSON(file.path(args[[1L]], "request.json"))
    rows <- positive_int(cfg$rows, "rows")
    columns <- positive_int(cfg$columns, "columns")
    row_counts <- positive_ints(cfg$row_counts, "row_counts")
    col_counts <- positive_ints(cfg$col_counts, "col_counts")
    cfg$width <- positive_int(cfg$width, "width")
    cfg$height <- positive_int(cfg$height, "height")
    cfg$dpi <- positive_int(cfg$dpi, "dpi")
    threads <- positive_int(cfg$threads, "threads")
    if (sum(row_counts) != rows || sum(col_counts) != columns) {
        stop("Split sizes must agree with the input shape")
    }
    gap_px <- 2L
    if (cfg$width <= (length(col_counts) - 1L) * gap_px ||
        cfg$height <= (length(row_counts) - 1L) * gap_px) {
        stop("The canvas does not have space for the requested split gaps")
    }
    if (!is.numeric(cfg$limits) || length(cfg$limits) != 2L ||
        any(!is.finite(cfg$limits)) || cfg$limits[1L] >= cfg$limits[2L]) {
        stop("limits must contain two increasing finite values")
    }
    Sys.setenv(OMP_NUM_THREADS = threads, OPENBLAS_NUM_THREADS = threads,
               MKL_NUM_THREADS = threads, BLIS_NUM_THREADS = threads)
    suppressPackageStartupMessages(library(ComplexHeatmap))
    suppressPackageStartupMessages(library(circlize))

    read_start <- elapsed()
    matrix_data <- read_matrix(cfg$source_path, rows, columns)
    render_start <- elapsed()
    # When block_mean is set, the request already points to the shared overview.
    # The package always draws the values read from the binary as supplied.
    drawn <- render(matrix_data, cfg, row_counts, col_counts, gap_px)
    finished <- elapsed()
    result <- list(
        read_s = render_start - read_start,
        render_png_s = finished - render_start,
        read_to_png_s = finished - read_start,
        row_order_ok = same_order(ComplexHeatmap::row_order(drawn), row_counts),
        col_order_ok = same_order(ComplexHeatmap::column_order(drawn), col_counts)
    )
    cat(jsonlite::toJSON(result, auto_unbox = TRUE, digits = 16), "\n", sep = "")
}

main()

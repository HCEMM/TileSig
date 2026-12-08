# Choose RETICULATE_PYTHON before the first Python import in an R session.
# Source this file in RStudio or run `Rscript ide_rstudio.R --help`.

local({
  script_folder <- function() {
    # source() supplies ofile; Rscript supplies --file.
    for (frame in rev(sys.frames())) {
      if (!is.null(frame$ofile)) {
        return(dirname(normalizePath(frame$ofile, mustWork = TRUE)))
      }
    }
    script <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
    if (length(script)) {
      return(dirname(normalizePath(sub("^--file=", "", script[[1L]]), mustWork = TRUE)))
    }
    getwd()
  }

  options <- list(
    data = Sys.getenv("TILESIG_DATA_PATH", "ide-structured-v1.bin"),
    output = Sys.getenv("TILESIG_OUTPUT_PNG", "output/example.png"),
    size = Sys.getenv("TILESIG_MATRIX_SIZE", "10000"),
    show = interactive()
  )
  args <- if (interactive()) character() else commandArgs(trailingOnly = TRUE)
  if ("--help" %in% args || "-h" %in% args) {
    cat("Rscript ide_rstudio.R [--data PATH] [--output PNG] [--size N] [--show]\n")
  } else {
    while (length(args)) {
      flag <- args[[1L]]
      args <- args[-1L]
      if (flag == "--show") {
        options$show <- TRUE
      } else {
        key <- sub("^--", "", flag)
        if (!flag %in% c("--data", "--output", "--size") || !length(args)) {
          stop("Invalid option or missing value: ", flag, call. = FALSE)
        }
        options[[key]] <- args[[1L]]
        args <- args[-1L]
      }
    }

    size <- suppressWarnings(as.integer(options$size))
    if (is.na(size) || size < 1L || !grepl("^[0-9]+$", options$size)) {
      stop("--size must be a positive integer", call. = FALSE)
    }
    helper <- reticulate::import_from_path("ide_common", path = script_folder(), convert = FALSE)
    # The input stays in Python. Only the small result record is converted to R.
    result_py <- helper$run_example(options$data, options$output, size = size)
    result <- reticulate::py_to_r(result_py)
    cat(sprintf("%.3f s  %s\n", result$elapsed_s, result$output_png))
    if (options$show) {
      rgb <- reticulate::py_to_r(helper$preview_rgb(result$output_png))
      grid::grid.newpage()
      grid::grid.raster(rgb, interpolate = FALSE)
    }
  }
})

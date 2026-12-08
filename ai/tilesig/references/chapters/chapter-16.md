> Bundled User Guide text: Chapter 16, Development environments. Original: `DEV_ENVIRONMENTS.md`; website target: `index.html#chapter-16`.
> Guide-relative paths below refer to the complete User Guide download. Its figures, data, benchmark files and downloadable example scripts are not included here.

# Development environments

Use TileSig from a Python script in PyCharm, an R script in RStudio, or a Jupyter notebook. The shared synthetic example below compares the same native PNG export across the three environments. The RStudio section also contains a complete Seurat single-cell RNA-seq example: a large RNA heatmap with row/column splits and BlockMean, plus a marker heatmap for interpretation.

Download and extract the relevant example bundle. For the shared synthetic workflow, keep the three clients and the shared Python helper together in one directory. Use a Python 3.10+ environment with TileSig installed. Install TileSig (Guide target: `index.html#intro-1-5`) · Synthetic examples and benchmark code (Guide target: `development_environments/tilesig-development-workflows.zip`) · Shared Python helper (Guide target: `code/ide_common.py`) · Seurat PBMC 3K example (Guide target: `development_environments/seurat_pbmc3k/tilesig-seurat-pbmc3k.zip`)

After replacing older example files, restart the R session or notebook kernel before running them again.

## 16.1 PyCharm

Open the example directory as a project and select the Python interpreter with TileSig installed. Create a Python Run configuration with `ide_pycharm.py` as the script path. Set the working directory to the example directory. In the **Script parameters** field, enter only the arguments below. Download the PyCharm script (Guide target: `code/ide_pycharm.py`)

```text
--data ide-structured-v1.bin --output output/pycharm.png --size 10000
```

To run the same example from a terminal, use the complete command:

```bash
python ide_pycharm.py --data ide-structured-v1.bin --output output/pycharm.png --size 10000
```

For PyCharm Pro's integrated Plots workflow, enable **Show plots in tool window** under **Settings → Python → Plots**, add `--show` to the parameters, and open the **Plots** tool window after running the script. An interactive Matplotlib backend is needed for on-screen display. You can also open the exported PNG in the IDE or any image viewer. Native PNG export works in the free and Pro versions. [PyCharm Plots settings](https://www.jetbrains.com/help/pycharm/python-plots.html) · [JetBrains Matplotlib display troubleshooting](https://support.jetbrains.com/hc/en-us/articles/40035707528594-Matplotlib-plots-not-shown-plt-show-completes-without-errors-no-plot-window-appears)

Unified PyCharm, introduced in 2025.1, includes basic Jupyter notebook support in its free core features. Use the notebook below if you prefer to work through the example in cells. [Unified PyCharm](https://www.jetbrains.com/help/pycharm/unified-pycharm.html)

## 16.2 RStudio

Install the R package with `install.packages("reticulate")`. In a fresh RStudio session, set `RETICULATE_PYTHON` to the executable of the same Python environment before reticulate first initializes Python. Set the working directory to the example directory, then source the script. It saves the PNG and displays it in the Plots pane using R grid graphics. [Reticulate interpreter selection](https://rstudio.github.io/reticulate/articles/versions.html#providing-hints) · Download the RStudio script (Guide target: `code/ide_rstudio.R`)

```r
Sys.setenv(RETICULATE_PYTHON = "/path/to/python")
Sys.setenv(TILESIG_DATA_PATH = "ide-structured-v1.bin", TILESIG_OUTPUT_PNG = "output/rstudio.png")
source("ide_rstudio.R")
```

The script passes execution to the shared Python helper through reticulate. To run without the RStudio window, set the same interpreter and use the command below. `--show` is available for a session with a graphics device.

```bash
Rscript ide_rstudio.R --data ide-structured-v1.bin --output output/rstudio.png --size 10000
```

## 16.2.1 Seurat: PBMC 3K tutorial data

This example is for readers who use Seurat in R and want to draw TileSig heatmaps from their existing analysis. All user-facing steps run in R. The script downloads the processed PBMC 3K object distributed by the Seurat team, selects normalized RNA expression and cell identities, and passes the expression matrices to TileSig through reticulate. A Python environment with TileSig installed is required.

The PBMC 3K dataset is the starting example in Seurat's guided clustering tutorial. Here we use its processed `pbmc3k.final` object from `pbmc3k.SeuratData` version `3.1.4`, including the tutorial's existing cell labels. The R script extracts that object directly from the official data archive; installing SeuratData is unnecessary. The first download is about 94 MB, so keep the local cache for later runs. [Seurat PBMC 3K tutorial](https://satijalab.org/seurat/articles/pbmc3k_tutorial.html) · [Official SeuratData project](https://github.com/satijalab/seurat-data) · [Official data archive](https://seurat.nygenome.org/src/contrib/pbmc3k.SeuratData_3.1.4.tar.gz)

The verified processed object contains **2,638 cells and 13,714 genes**. The main figure uses the **1,000 genes with the largest sample variance in normalized RNA expression**, measured over all 2,638 cells including implicit sparse zeros. It contains **2,638,000 expression values**, with row and column splits, pattern-based ordering within each split and actual BlockMean display reduction. A second figure shows **27 marker genes across all 2,638 cells**. The nine source identities are Naive CD4 T, Memory CD4 T, CD14+ Mono, B, CD8 T, FCGR3A+ Mono, NK, DC and Platelet. The script does not rerun cell clustering or infer cell types. This is a visualization workflow using tutorial annotations, not an independent cell-type validation.

## 16.2.2 Set up RStudio and run the complete example

Install the R packages once, if needed:

```r
install.packages(c("Seurat", "reticulate", "digest", "jsonlite"))
```

Install TileSig in a Python environment using Chapter 1.5 (Guide target: `index.html#intro-1-5`). Download and extract the Seurat example ZIP (Guide target: `development_environments/seurat_pbmc3k/tilesig-seurat-pbmc3k.zip`). The `seurat_pbmc3k.R` script is self-contained; the ZIP also includes the verified reference figure and its source/identity report. A separate R script download (Guide target: `code/seurat_pbmc3k.R`) is available.

The example requires Seurat and SeuratObject version 5 or later. It was checked with R 4.3.3, Seurat 5.5.0, SeuratObject 5.4.0 and reticulate 1.46.0; the downloaded report records the full Python and R environment.

After activating the Python environment used for installation, run this command in a terminal to obtain its exact executable path:

```bash
python -c "import sys; print(sys.executable)"
```

Start a fresh RStudio session. Set `RETICULATE_PYTHON` before reticulate first initializes Python, using that executable path. On Windows it may end in `python.exe`; on macOS and Linux it is typically `bin/python`. Open `seurat_pbmc3k.R`, choose **Session → Set Working Directory → To Source File Location**, and run:

```r
Sys.setenv(RETICULATE_PYTHON = "/absolute/path/to/python")
Sys.setenv(
  TILESIG_SEURAT_DATA_DIR = "data",
  TILESIG_SEURAT_OUTPUT = "output/seurat-pbmc3k"
)
source("seurat_pbmc3k.R")
```

The first run downloads and verifies the official data archive. Later runs reuse that file. Keep internet access available for the first run. If Python was already initialized with another interpreter, restart the R session before changing `RETICULATE_PYTHON`. To check the selection, use `reticulate::py_config()` after setting it. [Reticulate interpreter selection](https://rstudio.github.io/reticulate/articles/versions.html#providing-hints)

The script writes `seurat_pbmc3k_top1000.png`, `.pdf` and `.svg` for the large split heatmap, and `seurat_pbmc3k_markers.png`, `.pdf` and `.svg` for the marker panel. It also writes `cells.tsv`, `genes.tsv`, `large_genes.tsv`, `sessionInfo.txt` and `seurat_pbmc3k_report.json`. In an interactive RStudio session it displays the large heatmap in **Plots** using R grid graphics. For a terminal run, set the same environment variables and call `Rscript seurat_pbmc3k.R`; a plot window is unnecessary for file export.

## 16.2.3 Full R code

The code below is copied verbatim from the downloadable R script when the guide is built. Save it as `seurat_pbmc3k.R` and run the complete file with `source()` or RStudio's **Source** button. Its embedded Python block calls the existing TileSig API, so there is no separate Python file to edit or execute.

```r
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
```

## 16.2.4 Read the large split heatmap and marker panel

The 1,000 highest-variance normalized RNA genes across the Seurat PBMC 3K cells, with gene groups, cell groups, within-split SVD ordering and BlockMean reduction (Guide figure: `development_environments/seurat_pbmc3k/seurat_pbmc3k_top1000.png`)

Large heatmap PNG (Guide target: `development_environments/seurat_pbmc3k/seurat_pbmc3k_top1000.png`) · PDF (Guide target: `development_environments/seurat_pbmc3k/seurat_pbmc3k_top1000.pdf`) · SVG (Guide target: `development_environments/seurat_pbmc3k/seurat_pbmc3k_top1000.svg`) · Selected genes and row groups (Guide target: `development_environments/seurat_pbmc3k/large_genes.tsv`)

The main figure demonstrates both **`row_split` and `column_split`**. Columns are grouped by the original Seurat identities. Rows are grouped by the identity with the highest observed mean of that gene's z-scores, using all cells in each group, including measured zeros. This is a descriptive arrangement computed from these data, not a differential-expression result or a validated claim of gene specificity. The row ordering makes these group differences visible by construction. The DC and Platelet groups contain only 32 and 14 cells, respectively, so their group means are less stable than those of the larger groups.

Thin borders outline the split blocks and each contiguous group in the top and left annotation strips. The example uses `cluster_border_width=1` and annotation `border=True`, while per-cell borders remain disabled. This makes the block structure visible without drawing a grid around individual genes or cells.

Gene selection precedes scaling: sample variance is calculated on the stored normalized RNA values, and the 1,000 largest finite positive variances are retained, with source gene order breaking ties. This selects high-variance expression features for display; it is not Seurat's variance-stabilized `FindVariableFeatures()` ranking. One zero-variance source gene is ineligible.

Gene-wise scaling uses the mean and sample standard deviation over all source cells. The large heatmap passes normalized RNA values to TileSig with explicit `scale="row_zscore"`; the same all-cell moments are used in R to define the row groups. BlockMean averages the resulting unclipped z-scores before the large figure's colour mapping saturates at −1 and +1. This narrower display range makes the averaged structure readable; the separate marker figure uses −2 to +2. Ties in the largest group mean use the source group order.

**Both axes are ordered within their split blocks.** The large call sets `row_within_block_order="svd"` and `column_within_block_order="svd"`, with `random_state=42`. These use deterministic local angular SVD ordering of the gene and cell expression profiles before BlockMean. The original source groups are retained; this display ordering neither changes their labels nor defines a biological trajectory. `ordering=None` keeps the supplied between-block arrangement, while the two explicit within-block controls arrange the items. The exact final gene order and row group are saved in `large_genes.tsv`; cell identities and their final large-figure order are saved in `cells.tsv`.

**BlockMean is enabled for the large figure (`raster_resize_mat=True`).** Its 240 × 140 mm body at 180 dpi is smaller in pixels than the source matrix on both axes. The renderer averages neighbouring gene/cell values within each split to draw the raster; row and column group boundaries remain distinct. The report records the actual source and reduced shapes so the reduction can be checked. These are averages used for display, not a pseudobulk analysis or averages over an entire cell type. Increase the dimensions or dpi to retain more source detail, or use the marker panel below to inspect a small named gene set.

Marker expression in the official Seurat PBMC 3K tutorial object, drawn from R through reticulate (Guide figure: `development_environments/seurat_pbmc3k/seurat_pbmc3k_markers.png`)

PNG (Guide target: `development_environments/seurat_pbmc3k/seurat_pbmc3k_markers.png`) · PDF (Guide target: `development_environments/seurat_pbmc3k/seurat_pbmc3k_markers.pdf`) · SVG (Guide target: `development_environments/seurat_pbmc3k/seurat_pbmc3k_markers.svg`) · Source and version report (Guide target: `development_environments/seurat_pbmc3k/seurat_pbmc3k_report.json`) · Cell identities (Guide target: `development_environments/seurat_pbmc3k/cells.tsv`) · Selected genes (Guide target: `development_environments/seurat_pbmc3k/genes.tsv`) · R session information (Guide target: `development_environments/seurat_pbmc3k/sessionInfo.txt`)

Each row in the marker panel is a selected marker gene and each source column is one retained tutorial cell. The colour strip and column groups use the supplied Seurat identities. This small panel keeps stable source order within each group; it is separate from the SVD-ordered large figure. Individual barcode labels are hidden for readability; `cells.tsv` retains cell identities, groups and the display positions for both figures.

The input is the explicitly selected normalized RNA `data` layer. Each gene is centred by its mean across all 2,638 cells and divided by its sample standard deviation; the colour range is clipped to −2 to +2 only for display. A red value means higher expression relative to the same gene's mean, not a fold change or a comparison of absolute abundance between different genes. The report records the exact scaling, limits, marker list and retained cell counts.

The example uses a 240 × 115 mm heatmap body at 300 dpi, with enough horizontal pixels to retain every cell column after the group gaps. Automatic BlockMean is disabled here (`raster_resize_mat=False`). PNG, PDF and SVG contain the native raster heatmap body; PDF/SVG export does not imply a vector rectangle for each individual cell. The guide preview may be scaled down by the browser; open the full PNG to inspect individual columns.

## 16.2.5 Use your own Seurat object

The complete script deliberately verifies the tutorial's download hashes, expected dimensions and provenance. For your own data, start from the extraction pattern below, then adapt the embedded rendering function to your matrix dimensions and title. Keep your own data-loading and reporting separate from the tutorial-specific checks. Use an object containing normalized expression and the annotations you intend to display.

```r
pbmc <- my_seurat_object  # Or readRDS("my_analysis.rds")
assay <- "RNA"
layer <- "data"
genes <- c("CD3D", "MS4A1", "NKG7", "LYZ")  # Your selected markers

stopifnot(assay %in% SeuratObject::Assays(pbmc))
stopifnot(layer %in% SeuratObject::Layers(pbmc[[assay]], search = NA))
selected <- SeuratObject::LayerData(pbmc[[assay]], layer = layer, features = genes)
stopifnot(all(genes %in% rownames(selected)))
selected <- selected[genes, , drop = FALSE]
cell_ids <- colnames(selected)
identities <- SeuratObject::Idents(pbmc)
stopifnot(!anyDuplicated(cell_ids), all(cell_ids %in% names(identities)))
cell_types <- as.character(identities[cell_ids])
stopifnot(!anyNA(cell_types))
metadata <- pbmc[[]][cell_ids, , drop = FALSE]
stopifnot(identical(rownames(metadata), cell_ids))
expression <- as.matrix(selected)  # Densify only the selected marker panel
```

For a metadata column instead of the active identities, use `cell_types <- as.character(metadata[["cell_type"]])` after checking that the column exists and contains no missing labels. In the rendering block, construct `pd.DataFrame(expression, index=genes, columns=cell_ids)` and a group Series indexed by those same `cell_ids`; do not rely on an unrelated metadata row order. Replace the tutorial's fixed shape and figure title with values derived from your own matrix.

- Select the assay and layer deliberately. The tutorial uses `RNA` and `data`; an SCT or integrated assay has its own meaning and available features. Use `SeuratObject::Layers(pbmc[["RNA"]])` to inspect layer names.
- Select features before converting a sparse matrix to a dense matrix. A marker panel across many cells is much smaller than the complete transcriptome.
- Align cell metadata to the extracted matrix's column names. Use `SeuratObject::Idents(pbmc)` for the current identities, or an explicitly selected metadata column for your own labels. Preserve stable gene and cell identifiers when constructing the Python DataFrame.
- Supply one annotation colour for every group in your object. The tutorial's palette covers its nine original groups; extend or replace it when your group set differs.
- If a Seurat v5 assay contains split layers such as `data.sample1` and `data.sample2`, select the intended layer and its cells explicitly. The example does not join layers automatically. Any intentional combination requires a separate data-preparation decision.
- Decide whether gene-wise z-scoring is appropriate for your input. The large example uses `scale="row_zscore"` on normalized RNA data. For values already scaled as intended, use the marker example's `z_score=False` pattern and choose colour limits in those values' units. Use one scaling control per call.

Reticulate can also convert ordinary R `Matrix` sparse matrices to SciPy sparse matrices. This example calculates gene selection and group summaries while sparse, then transfers dense matrices for the 1,000-gene main view and the small marker panel, with identifiers supplied separately. The main R matrix alone needs about 21 MB as double precision; Python conversion, scaling, ordering and rendering need additional RAM. BlockMean reduces the displayed raster, not the resident input matrix. For much larger datasets, choose an explicit sparse or bounded matrix-source workflow rather than assuming this dense example is a general disk-backed Seurat importer. [Reticulate sparse-matrix conversion](https://rstudio.github.io/reticulate/articles/calling_python.html#sparse-matrices)

## 16.2.6 Bulk RNA-seq: an FPKM data.frame with six sample groups

If your expression data already live in an R `data.frame`, you can pass them to TileSig without creating a Seurat object. This second RStudio example downloads and reads the data in R, keeps the expression table and sample annotations as R data.frames, then uses reticulate to call the native TileSig API. The complete script below produces the actual figure shown here.

We use **GSE114564**, a human bulk RNA-seq study with **118 liver tissue samples from 86 patients**. Its processed table contains **60,251 expression rows × 118 samples**, reported as FPKM. These are tissue samples, not single cells. The six groups below come directly from the GEO `disease state` metadata. The metadata and expression columns have different source orders, so the script joins them by the sample title and checks every identity. [GEO study record](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE114564) · [Example sample and FPKM processing](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSM3144913) · [FPKM table](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE114nnn/GSE114564/suppl/GSE114564_Liver_Cancer_FPKM.txt.gz) · [GEO sample metadata](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE114nnn/GSE114564/matrix/GSE114564_series_matrix.txt.gz)

| Original GEO disease state | Samples |
|---|---:|
| Normal | 15 |
| Chronic hepatitis | 20 |
| Liver Cirrhosis | 10 |
| Dysplastic nodule | 10 |
| Early HCC | 18 |
| Advanced HCC | 45 |

The heatmap contains the **10,000 genes with the largest sample variance of `log2(FPKM + 1)`**. The script preserves the downloaded FPKM table and calculates a separate log-expression matrix. It excludes 29 rows with ambiguous date-like symbols, then resolves duplicate symbols by retaining the source row with the largest mean log expression; exact ties retain the earliest source row. This leaves 58,236 distinct eligible symbols. It does not repair ambiguous symbols by guessing or combine duplicate rows. The gene table retains the original source-row identity and selection statistics.

For **Leiden gene clustering**, each selected gene is represented by its row z-scores across the 118 samples. The script explicitly runs 20-component PCA, constructs a binary union graph of 15 nearest neighbours in that embedding and runs Leiden with resolution `1.0` and seed `42`, using TileSig's public `run_algorithm` interface. Leiden membership defines the row splits; the six GEO disease groups define the column splits. Within each split, native SVD ordering makes local patterns easier to compare. Neither sample groups nor gene selection are inferred from the disease labels.

For the reference recipe, Python numerical libraries use one BLAS/OpenMP thread during PCA, Leiden, local ordering and rendering; the previous thread limits are restored when the function returns. The report records the effective pools and a checksum of the exact R-prepared gene profiles. This makes the reference computation explicit while retaining the caller's environment outside the function.

## 16.2.7 Set up and run the bulk example in RStudio

Install the R packages once:

```r
install.packages(c("reticulate", "jsonlite", "digest"))
```

In the terminal for your selected Python environment, install TileSig and its optional graph-clustering dependencies:

```bash
python -m pip install "tilesig[single-cell]"
```

The optional extra supplies `igraph` and `leidenalg`; the same graph algorithms can cluster gene profiles from bulk data. No Seurat installation is required for this example. Follow Chapter 1.5 (Guide target: `index.html#intro-1-5`) for the base environment setup, and obtain its Python executable with `python -c "import sys; print(sys.executable)"`.

Download and extract the complete bulk example ZIP (Guide target: `development_environments/bulk_geo_fpkm/tilesig-bulk-geo-fpkm.zip`), or download the standalone R script (Guide target: `code/bulk_geo_fpkm.R`). Open `bulk_geo_fpkm.R` in RStudio and choose **Session → Set Working Directory → To Source File Location**. In a fresh RStudio session, set the Python executable before the first Python call, then run:

```r
Sys.setenv(
  RETICULATE_PYTHON = "/absolute/path/to/your/environment/bin/python",
  TILESIG_BULK_DATA_DIR = "data/GSE114564",
  TILESIG_BULK_OUTPUT = "output/GSE114564"
)
source("bulk_geo_fpkm.R")
```

On Windows, the executable may end in `python.exe`. The script downloads the approximately 11 MB compressed FPKM table and the small GEO metadata file in R on the first run, verifies their SHA-256 checksums and reuses the local cache. It writes the PNG, PDF and SVG, `genes.tsv`, `samples.tsv`, `sessionInfo.txt` and `bulk_geo_fpkm_report.json`. The report records selection, preprocessing, PCA/Leiden parameters, graph backend, software versions and file hashes. An interactive RStudio session also displays the native result in **Plots** through R grid graphics. For file-only export, use the same environment variables with `Rscript bulk_geo_fpkm.R`.

## 16.2.8 Full R code for the bulk data.frame example

Save the complete code as `bulk_geo_fpkm.R`, or use the identical downloadable script. R performs the download, table import, metadata alignment and gene selection. Its embedded Python function calls TileSig's existing PCA, Leiden and heatmap APIs; there is no separate Python source file to maintain.

```r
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
```

## 16.2.9 Read the 10,000-gene bulk heatmap

Top 10,000 variable genes in 118 bulk liver RNA-seq samples, with Leiden gene communities, six original GEO sample groups and local SVD ordering (Guide figure: `development_environments/bulk_geo_fpkm/bulk_geo_fpkm_top10000.png`)

PNG (Guide target: `development_environments/bulk_geo_fpkm/bulk_geo_fpkm_top10000.png`) · PDF (Guide target: `development_environments/bulk_geo_fpkm/bulk_geo_fpkm_top10000.pdf`) · SVG (Guide target: `development_environments/bulk_geo_fpkm/bulk_geo_fpkm_top10000.svg`) · Selected genes and Leiden memberships (Guide target: `development_environments/bulk_geo_fpkm/genes.tsv`) · Sample identities and source groups (Guide target: `development_environments/bulk_geo_fpkm/samples.tsv`) · Source and algorithm report (Guide target: `development_environments/bulk_geo_fpkm/bulk_geo_fpkm_report.json`) · R session information (Guide target: `development_environments/bulk_geo_fpkm/sessionInfo.txt`)

Blue and red show relatively lower and higher expression for each gene after row z-scoring of `log2(FPKM + 1)`; white marks that gene's mean. The colour limits are **−2 to +2 z-scores**. Colours compare each gene across samples, rather than representing absolute FPKM differences between genes. BlockMean averages the ordered, unclipped z-scores into the available row pixels before applying the colour limits. All 118 sample columns remain individually represented; the 10,000 rows are reduced for display, with split boundaries respected.

The reference run produces **10 Leiden gene communities**, identified in the left annotation. The top annotation and column splits retain the six source disease groups, and thin borders outline split blocks and annotation groups without drawing a grid around individual samples. Local SVD ordering changes the arrangement inside each group; it does not change group membership. The 10,000 rows become 1,203 numeric row bins in this export, while all 118 samples remain distinct.

These are exploratory expression communities, not validated pathways or disease classes. The sample groups describe the original study, and 118 samples do not imply 118 independent patients. The heatmap is a visualisation example; neither row scaling nor the displayed patterns constitute a differential-expression test or establish a progression trajectory. Leiden results depend on representation, graph settings, resolution and software versions, which the report makes explicit.

## 16.2.10 Use expression and annotations already loaded in R

The reusable function accepts a numeric, nonnegative **FPKM** table with a first column named `Gene` and one column per sample. The annotation data.frame must contain `sample_id` matching those sample-column names and a nonmissing `disease_state` group for every sample. Rows may arrive in a different order: the function joins by sample ID and rejects missing or duplicate matches.

Source only the functions, then pass your existing objects:

```r
Sys.setenv(
  RETICULATE_PYTHON = "/absolute/path/to/your/environment/bin/python",
  TILESIG_BULK_AUTORUN = "no"
)
source("bulk_geo_fpkm.R")

# fpkm: your numeric genes-by-samples FPKM matrix or data.frame,
# with gene symbols as row names. metadata contains sample_id and disease_state.
expression_df <- data.frame(
  Gene = rownames(fpkm),
  as.data.frame(fpkm, check.names = FALSE),
  check.names = FALSE
)
sample_annotation <- metadata[, c("sample_id", "disease_state"), drop = FALSE]

bulk_result <- render_bulk_dataframe(
  expression_df = expression_df,
  sample_annotation = sample_annotation,
  output_dir = "output/my-bulk-heatmap",
  top_n = 10000L
)
```

If your data.frame already contains `Gene` followed by the sample columns, pass it directly as `expression_df`. Use unique sample IDs, preserve the original numeric FPKM values and supply the intended group labels explicitly. The function applies the documented symbol handling, log transform, variance selection and Leiden pipeline to your data. Change `top_n` if fewer genes are appropriate; at least that many eligible, variable genes must be available. Do not pass an already log-transformed or z-scored table into this FPKM-specific function. For other expression units or preprocessing, adapt the transformation and selection deliberately.

The complete 10,000 × 118 selected double-precision matrix contains about 9.4 MB of numeric values. The full imported FPKM table, R transformations, reticulate conversion, PCA, graph and rendering require additional memory. BlockMean reduces the displayed raster, not the resident input matrix.

## 16.3 Jupyter notebook

If your environment has no notebook tools, use `python -m pip install jupyterlab ipykernel`. Open the `.ipynb` from the example directory and choose a Python kernel with TileSig installed. Run the cells in order. The notebook writes the native PNG before displaying it inline. Change the input, output path or size in the first code cell or through the documented environment variables. Download the notebook (Guide target: `code/ide_notebook.ipynb`)

For a quick run, use size `32` and the separate input `ide-structured-v1-smoke.bin`. The R and Python scripts accept `--size 32`; the RStudio session and notebook can set `TILESIG_MATRIX_SIZE` to `32`. Use `TILESIG_DATA_PATH` to select the smaller file.

## 16.4 Compare the same 10,000 × 10,000 PNG export

**From loaded data to PNG** measures the workflow from the loaded DataFrame through PNG file close. PyCharm and RStudio plot panes and notebook inline display are outside this interval.

The measured clients were a **Python script**, **Rscript with reticulate**, and a **headless Jupyter kernel**. All three used the same Python helper and the `ide-structured-v1` fixture. Its 4 × 4 grid of blocks has positive and negative offsets, smooth linear gradients within the blocks, and seeded normal noise with a standard deviation of `0.35`. The generator uses seed `1001` and stores the 400 MB matrix as little-endian `float32` in column-major order. Each client loads it into the same DataFrame representation.

To generate the fixture or verify an existing copy before running a client, use the command below. The helper checks the fixture metadata and file hash before reuse. If an existing file fails validation, choose a fresh path so the previous file is preserved.

```bash
python -c "from ide_common import ensure_fixture; ensure_fixture('ide-structured-v1.bin', size=10000, seed=1001)"
```

The heatmap uses unscaled values in fixed input order, with clustering, labels and item trees disabled. The blue–white–red mapping uses stops at −3, 0 and 3 in `space="RGB"`, with explicit display limits `vmin=-3` and `vmax=3`. CPU tiled rendering uses two requested computation threads and automatic block means, with a 2,048 × 2,048 pixel heatmap body at 160 dpi and native PNG compression level 6. The decoded PNG pixels and both source-axis orders agree across all measured runs. Open the common PNG (Guide target: `development_environments/common_heatmap.png`)

The common native heatmap produced by the three clients (Guide figure: `development_environments/common_heatmap.png`)

The overview shows the blue and red blocks and the gradual changes within each block. Automatic block means reduce the cell-level noise while preserving those larger patterns.

The timing includes colour mapping, `Heatmap` construction, automatic BlockMean, drawing, PNG encoding and file close. Process-tree RSS is sampled every 10 ms. The baseline is the post-load memory immediately before rendering. The additional peak is the within-window maximum minus that baseline for each run. The absolute peak includes the loaded matrix and runtime. Imports, input validation and loading, interpreter and kernel startup, and image validation are outside the measured interval.

There was one warm-up per client, followed by six serial technical repeats per client with a fresh process or kernel for each run. The table shows medians and observed ranges. These measurements describe the PNG export path on the recorded host under the same synthetic workload.

| Guide example | Measured execution | Runs | From loaded data to PNG (s) | Post-load RSS (MiB) | Peak RSS (MiB) | Additional peak RSS (MiB) |
| --- | --- | --- | --- | --- | --- | --- |
| PyCharm | Python script | 6 | 1.923 (1.914–1.939) | 645.6 (645.3–645.9) | 1879.4 (1879.1–1879.7) | 1233.8 (1233.7–1233.8) |
| RStudio | Rscript + reticulate | 6 | 1.980 (1.947–1.999) | 830.2 (829.8–830.6) | 2063.3 (2062.9–2063.8) | 1233.1 (1233.1–1233.3) |
| Jupyter notebook | Headless Jupyter kernel | 6 | 1.941 (1.918–1.964) | 665.7 (665.5–666.0) | 1899.3 (1899.1–1899.6) | 1233.6 (1233.6–1233.7) |

The additional peak medians span 1233.11–1233.76 MiB (about 1.20 GiB), a difference of 0.66 MiB. The memory panel uses a narrow numerical axis to show these small differences.

From loaded data to PNG and additional peak RAM for the three measured execution paths (Guide figure: `development_environments/benchmark.png`)

Benchmark chart PNG (Guide target: `development_environments/benchmark.png`) · SVG (Guide target: `development_environments/benchmark.svg`) · PDF (Guide target: `development_environments/benchmark.pdf`) · All raw runs (Guide target: `development_environments/runs.csv`) · Summary JSON (Guide target: `development_environments/summary.json`) · Environment (Guide target: `development_environments/environment.json`) · Protocol and hashes (Guide target: `development_environments/protocol.json`)

suppressPackageStartupMessages(library(edgeR))

args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2L, args[[2]] %in% c("all15", "sensitivity14"))
base <- normalizePath(args[[1]])
data_dir <- file.path(base, "data")
early_type <- "Early tip/stalk/airway progenitor"

peaks <- read.delim(file.path(data_dir, "peak_catalog.tsv.gz"), check.names = FALSE)
samples <- read.delim(file.path(data_dir, "pseudobulk_metadata.tsv"), check.names = FALSE)
tracks <- read.delim(file.path(data_dir, "track_manifest.tsv"), check.names = FALSE)
stopifnot(identical(peaks$feature_id, seq_len(nrow(peaks))))
stopifnot(identical(unique(samples$cell_type), tracks$cell_type), nrow(tracks) == 15L)

path <- file.path(base, "work", "counts.int32.bin")
num_counts <- nrow(peaks) * nrow(samples)
stopifnot(file.info(path)$size == 4 * num_counts)
counts <- matrix(
    readBin(path, what = "integer", n = num_counts, size = 4L, endian = "little"),
    nrow = nrow(peaks), dimnames = list(NULL, samples$pseudobulk)
)
stopifnot(identical(colSums(counts), setNames(as.numeric(samples$peak_matrix_library_size), samples$pseudobulk)))

fit_types <- function(name, min_cells, cell_types) {
    meta <- samples[samples$n_cells >= min_cells & samples$cell_type %in% cell_types, ]
    donor_groups <- table(meta$donor)
    meta <- meta[meta$donor %in% names(donor_groups[donor_groups > 1L]), ]
    meta$donor <- factor(meta$donor)
    meta$cell_type <- factor(meta$cell_type, levels = cell_types)
    stopifnot(all(table(meta$cell_type) >= 2L))
    design <- model.matrix(~ donor + cell_type, data = meta)
    rank <- qr(design)$rank
    type_coef <- which(attr(design, "assign") == 2L)
    stopifnot(rank == ncol(design), length(type_coef) == length(cell_types) - 1L, nrow(design) > rank)
    cat(sprintf("%s: %d pseudobulks, %d donors, %d types, %d nuclei, design rank %d\n",
                name, nrow(meta), nlevels(meta$donor), length(cell_types), sum(meta$n_cells), rank))
    flush.console()

    # Estimate composition factors on the full fixed catalog before testing the epithelial mask.
    dge <- DGEList(counts = counts[, meta$pseudobulk, drop = FALSE], group = meta$cell_type)
    dge <- calcNormFactors(dge, method = "TMM")
    candidates <- dge[peaks$candidate == 1L, , keep.lib.sizes = TRUE]
    rm(dge)
    keep <- filterByExpr(candidates, group = meta$cell_type)
    feature_pos <- which(peaks$candidate == 1L)[keep]
    dge <- candidates[keep, , keep.lib.sizes = TRUE]
    rm(candidates)
    gc()
    cat(sprintf("%s: %d peaks with enough counts\n", name, length(feature_pos)))
    flush.console()
    fit <- glmQLFit(dge, design, robust = TRUE, legacy = FALSE)
    test <- glmQLFTest(fit, coef = type_coef)
    result <- test$table
    stopifnot(nrow(result) == length(feature_pos), all(is.finite(result$F)), all(is.finite(result$PValue)))

    # These are donor-adjusted fitted subtype effects relative to the first subtype.
    # Only their ordering and total range enter the display annotation.
    effects <- cbind(0, fit$coefficients[, type_coef, drop = FALSE] / log(2))
    winner <- max.col(effects, ties.method = "first")
    minimum <- max.col(-effects, ties.method = "first")
    effect_range <- effects[cbind(seq_len(nrow(effects)), winner)] -
        effects[cbind(seq_len(nrow(effects)), minimum)]
    out <- cbind(
        peaks[feature_pos, c("feature_id", "chrom", "start", "end", "plot_eligible")],
        logCPM = result$logCPM, F = result$F, p_value = result$PValue,
        fdr = p.adjust(result$PValue, method = "BH"), strongest_subtype = cell_types[winner],
        fitted_log2_range = effect_range
    )
    out <- out[order(out$p_value, -out$F, out$feature_id), ]
    out$rank <- seq_len(nrow(out))
    out <- out[, c("rank", setdiff(colnames(out), "rank"))]
    filename <- file.path(data_dir, paste0(name, "_ranked_peaks.tsv.gz"))
    connection <- gzfile(paste0(filename, ".tmp"), open = "w")
    write.table(out, connection, sep = "\t", quote = FALSE, row.names = FALSE)
    close(connection)
    stopifnot(file.rename(paste0(filename, ".tmp"), filename))

    meta$tmm_factor <- dge$samples$norm.factors
    write.table(meta, file.path(data_dir, paste0(name, "_design_samples.tsv")),
                sep = "\t", quote = FALSE, row.names = FALSE)
    write.table(cbind(pseudobulk = meta$pseudobulk, design), file.path(data_dir, paste0(name, "_design.tsv")),
                sep = "\t", quote = FALSE, row.names = FALSE)
    cat(sprintf("%s: %d peaks at FDR < 0.05\n", name, sum(out$fdr < .05)))
    flush.console()
    data.frame(
        analysis = name, minimum_nuclei_per_pseudobulk = min_cells, nuclei = sum(meta$n_cells),
        donors = nlevels(meta$donor), subtypes = length(cell_types), pseudobulks = nrow(meta),
        model_rank = rank, residual_design_df = nrow(meta) - rank,
        tested_peaks = nrow(out), q_lt_0_05 = sum(out$fdr < .05),
        test_df = length(type_coef), edgeR_version = as.character(packageVersion("edgeR"))
    )
}

analysis <- args[[2]]
if (analysis == "all15") {
    overview <- fit_types(analysis, min_cells = 2L, cell_types = tracks$cell_type)
    writeLines(capture.output(sessionInfo()), file.path(data_dir, "edgeR_session.txt"))
} else {
    overview <- fit_types(analysis, min_cells = 10L, cell_types = setdiff(tracks$cell_type, early_type))
}
write.table(overview, file.path(data_dir, paste0(analysis, "_summary.tsv")),
            sep = "\t", quote = FALSE, row.names = FALSE)

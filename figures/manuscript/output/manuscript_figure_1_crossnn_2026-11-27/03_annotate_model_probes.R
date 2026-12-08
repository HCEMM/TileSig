args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2L)
probes <- readLines(args[[1]])
stopifnot(length(probes) > 0L, !anyDuplicated(probes))

suppressPackageStartupMessages(library(minfi))
suppressPackageStartupMessages(library(IlluminaHumanMethylation450kanno.ilmn12.hg19))
annotation <- getAnnotation(IlluminaHumanMethylation450kanno.ilmn12.hg19)
stopifnot(!anyDuplicated(rownames(annotation)))
fields <- c(
    chr = "chr",
    hg19_position_1based = "pos",
    strand = "strand",
    refseq_gene_names = "UCSC_RefGene_Name",
    refseq_accessions = "UCSC_RefGene_Accession",
    refseq_context = "UCSC_RefGene_Group",
    cpg_island = "Islands_Name",
    island_relation = "Relation_to_Island"
)
matched <- match(probes, rownames(annotation))
selected <- as.data.frame(annotation[matched, unname(fields)])
names(selected) <- names(fields)
out <- data.frame(probe_id = probes, hm450k_annotated = !is.na(matched), selected, row.names = NULL)
con <- gzfile(args[[2]], open = "wt")
write.table(out, con, sep = "\t", quote = FALSE, row.names = FALSE, na = "")
close(con)
cat("IlluminaHumanMethylation450kanno.ilmn12.hg19", as.character(packageVersion("IlluminaHumanMethylation450kanno.ilmn12.hg19")), "\n")
cat(sum(out$hm450k_annotated), "/", nrow(out), "model CpGs annotated; sites in annotated islands:",
    sum(out$island_relation == "Island", na.rm = TRUE), "\n")

suppressPackageStartupMessages(library(GenomicRanges))

args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 4L)
project <- readRDS(args[1])
gene_annotation <- attr(project, "geneAnnotation")
source_genes <- gene_annotation$genes
source_genes <- source_genes[as.character(strand(source_genes)) %in% c("+", "-")]

ordered <- read.delim(args[2], check.names = FALSE)
arrow <- read.delim(args[3], check.names = FALSE)
stopifnot(!anyDuplicated(ordered$gene), !anyDuplicated(arrow$gene))
selected <- arrow[match(ordered$gene, arrow$gene), ]

# Arrow stores the 5-prime gene coordinate in start on both strands.
chromosome <- as.character(seqnames(source_genes))
positive <- as.character(strand(source_genes)) == "+"
five_prime <- ifelse(positive, start(source_genes), end(source_genes))
three_prime <- ifelse(positive, end(source_genes), start(source_genes))
annotated_keys <- paste(source_genes$symbol, chromosome, five_prime, three_prime,
                        ifelse(positive, 1L, 2L), sep = "|")
arrow_keys <- with(selected, paste(gene, chrom, start, end, strand_code, sep = "|"))
matches <- match(arrow_keys, annotated_keys)
stopifnot(!anyNA(selected$gene), !anyNA(matches), !anyDuplicated(matches))
selected_ranges <- source_genes[matches]
stopifnot(identical(as.character(selected_ranges$symbol), ordered$gene))

# Use GenomicRanges promoter defaults around the 5-prime end scored by ArchR.
prom <- trim(promoters(selected_ranges, upstream = 2000L, downstream = 200L))
chr_sizes <- unname(seqlengths(prom)[as.character(seqnames(prom))])
stopifnot(all(!is.na(chr_sizes)), all(start(prom) >= 1), all(end(prom) <= chr_sizes))

result <- data.frame(
    row_index = seq_len(nrow(ordered)) - 1L,
    gene = ordered$gene,
    module = ordered$gene_Leiden,
    entrez_id = selected_ranges$gene_id,
    chrom = as.character(seqnames(prom)),
    promoter_start = start(prom) - 1L,
    promoter_end = end(prom),
    strand = as.character(strand(prom)),
    tss_0based = five_prime[matches] - 1L,
    chromosome_length = chr_sizes
)
write.table(result, args[4], sep = "\t", quote = FALSE, row.names = FALSE)
cat(nrow(result), "promoters matched by symbol, chromosome, strand and both Arrow endpoints\n")
cat("GenomicRanges", as.character(packageVersion("GenomicRanges")), "\n")

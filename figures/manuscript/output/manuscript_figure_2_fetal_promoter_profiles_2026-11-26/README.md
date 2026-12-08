# 2. ábra — Fetal lung RNA-seq, GeneScore és promóterközeli ATAC-profilok

A PDF első oldala a galéria automatikusan rendezett RNA-seq/GeneScore ábrája. A GeneScore és az RNA külön sejtpopuláció, közös 9 820 génnel és 12 RNA-alapú Leiden-modullal. A többi oldalon 66 külön ATAC-jelprofil látható, a GeneScore sejttípusainak galériabeli sorrendjében. Az adat az emberi magzati tüdőatlasz scATAC-seq részéből származik. [He és munkatársai, Cell 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC7618435/)

## Promóterek és horgonyok

- A génsorrendet a galéria mentett automatikus permutációja adja. Modulrendje L10 → L5 → L11 → L7 → L1 → L2 → L6 → L9 → L0 → L3 → L8 → L4.
- Mind a 9 820 gén egyezett az eredeti ArchR-projekt hg38 génannotációjával génszimbólum, kromoszóma, szál és mindkét génvég szerint. A promóter a GeneScore-ban szereplő gén 5′ végéhez rögzül. A GenomicRanges alapértelmezett ablaka 2 000 bp upstream és 200 bp a TSS-től downstream irányban. [GenomicRanges](https://bioconductor.org/packages/release/bioc/html/GenomicRanges.html)
- A 63 elérhető BED-katalógusból a promóterekkel metsző teljes peak-intervallumokat tartottuk meg. A ténylegesen átfedő peakeket a 63 katalóguson együtt vontuk össze. A CD5+ és CD5− mature B peaknév a forrásban közös írásmódra esik, és csak egy ilyen BED szerepel a könyvtárban. Az aDC és a Squamous típushoz nincs külön BED. Mind a négy típus saját bigWig-je elérhető, és ugyanezeket a közös horgonyokat használja. [bedtools intersect](https://bedtools.readthedocs.io/en/latest/content/tools/intersect.html) · [bedtools merge](https://bedtools.readthedocs.io/en/latest/content/tools/merge.html)
- Génenként a promóterrel legtöbb bázispáron átfedő összevont peak a nyertes. Holtversenyben a TSS-hez közelebbi felezőpont, majd a kisebb genomi koordináta dönt. A kiválasztott teljes peak egész báziskoordinátára lefelé kerekített felezőpontja rögzíti mind a 66 panel közepét.
- 9 542 génhez tartozik kiválasztott peak és teljes ±2 500 bp-os ablak. A 278 csúcsátfedés nélküli gén státusza látszik a teljes koordinátatáblában. A felezőpont 532 esetben a promóterhatáron kívül esik. Mind a 9 542 megjelenített ablak metszi a hozzá tartozó promótert.

## ATAC-jel és megjelenítés

Az egyedi ablakok 0-alapú, félig nyílt BED-koordináták. A jelprofilok 50 darab 100 bp-os binből állnak. A binérték az eredeti, ReadsInTSS-normalizált bigWig-jel bázishosszon átlagolt értéke. Negatív szálon a binek sorrendje megfordul, így az upstream a bal oldalon van. A mátrixok a jelek mellett a megfigyelt bázisok számát is tartalmazzák. [pyBigWig](https://github.com/deeptools/pyBigWig#retrieve-values-for-individual-bases)

A TileSig SignalHeatmap a 12 mentett génblokkot és az azokon belüli génsorrendet használja. A raszteres heatmap block mean megjelenítésű. Fent modulonként egy görbe mutatja a gének számtani átlagát. A 66 panel közös lineáris színskálát kapott, amelynek felső határa a nyers binértékek együttes 99,5. percentilisétől a következő 0,05-ös értékre kerekül. A pontos skálahatárok a `data/figure_receipt.json` fájlban vannak.

## Kimenetek

| Fájl | Tartalom |
|---|---|
| `figure2_RNA_GeneScore_and_ATAC_profiles.pdf` | A galériaábra és mind a 66 ATAC-panel |
| `figure2_ATAC_profile_preview.png` | AT1/AT2, Alveolar fibro és SPP1+ Mac példapanel |
| `data/pdf_panel_index.tsv` | PDF-oldal, sejttípus, sejtcsalád, sejtszám |
| `data/gene_anchors.tsv` | A teljes 9 820-as génlista, promóterek, nyertes peakek, felezőpontok és státusz |
| `data/merged_promoter_peaks.bed`, `data/signal_windows.bed` | Összevont peakek és a kiolvasási ablakok |
| `data/tracks/` | 66 per-sejttípus numerikus mátrix és forrásellenőrzés |
| `data/verification.json` | Koordináta-, mátrix- és PDF-ellenőrzés |

Az előkészítés a munkaterület Python-környezetéből és a csatolt NAS-ról futtatható. A nagy forrásfájlok a NAS-on vannak. A `pyBigWig` használható a fő Python-környezetből vagy az opcionális `FIG2_PYBIGWIG_MODULE_DIR` beállításon keresztül. A promóterszámításhoz R és GenomicRanges, az összevonáshoz bedtools szükséges.

```bash
.venv/bin/python output/manuscript_figure_2_fetal_promoter_profiles_2026-11-26/profile_data.py prepare
.venv/bin/python output/manuscript_figure_2_fetal_promoter_profiles_2026-11-26/profile_data.py extract --workers 6
.venv/bin/python output/manuscript_figure_2_fetal_promoter_profiles_2026-11-26/render_profiles.py
.venv/bin/python output/manuscript_figure_2_fetal_promoter_profiles_2026-11-26/verify_profiles.py
```

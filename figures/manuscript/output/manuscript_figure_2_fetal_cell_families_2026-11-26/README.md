# 2. ábra — Közös sejtcsaládok, teljes BED-merge

A PDF első oldalán az RNA-seq és a GeneScore block-mean ábrapár látható, mindkét heatmap mellett színes génmodulsávval. A 9 820 gén, a 12 RNA-alapú Leiden-modul, a blokkértékek és a mentett galériasorrend azonos a forrásábrával. Az oldalsáv a SignalHeatmap-paneleken és az ábrapáron ugyanazt a modul–szín hozzárendelést használja.

A további négy oldalon a felső annotáció **12 közös sejtcsaládja** szerepel ugyanabban a sorrendben. A Chondrocyte az RNA-seq panel saját családja. A családonkénti jelpaletta a megfelelő felső annotáció pontos RGB-színét használja a közös skála 35%-ánál. A skála fehérből indul, a felső tartomány ugyanennek a színnek sötétebb árnyalata. A jobb oldali génmodulszínek a felül látható modulátlag-görbékhez is tartoznak. A 12 heatmap azonos numerikus színskálát és block-mean megjelenítést kap.

## Koordináták

1. A 63 teljes BED-katalógus 6 826 714 peakjéből 556 195 genomi intervallumot egyesítettünk. Az egyesítés legalább egy bázispárnyi átfedés mentén történt. [bedtools merge](https://bedtools.readthedocs.io/en/latest/content/tools/merge.html)
2. A már egyesített intervallumokat az eredeti hg38 ArchR génannotáció 9 820 promóteréhez illesztettük. A promóter a gén 5′ végéhez rögzített, 2 000 bp upstream és 200 bp downstream ablak.
3. Génenként a legtöbb közös bázispárral rendelkező teljes peak felezőpontja adja a közös nullpontot. A korábbi merge-sorrend összevetésével mind a 9 820 koordinátasor egyezett. Az ablak ±2 500 bp, az 50 jelbin egyenként 100 bp-os. Negatív szálon a binek a transzkripció irányába fordulnak.

A 12 signal panel **9 542 gént** mutat teljes bigWig-lefedettséggel. A 278 átfedés nélküli gén státusza a koordinátatáblában található. A teljes összevont peak felezőpontja miatt 184 kiolvasási ablak teljesen a promóteren kívülre esik.

## Sejtcsaládok jelének összesítése

A 66 sejttípushoz tárolt bigWig-eket a galéria `display_family` hozzárendelésével vontuk össze. Az ArchR bigWig normalizált jelének képlete a genomi tile-ban összeadott inszerciószám szorozva 10 000-rel és elosztva az exportált sejtek ReadsInTSS-összegével. Így a családon belüli átlagban a forrástrack normalizáló nevezője adja a súlyt. [ArchR GroupExport](https://github.com/GreenleafLab/ArchR/blob/master/R/GroupExport.R)

44 track normalizáló nevezője a teljes típusmetaadat ReadsInTSS-összegével egyezett. A maradék 22 track mind 1 000-nél több sejttel annotált típusból származott. Ezekhez a nevezőt a mentett bigWig pozitív jelértékeinek egyinszerciós lépéséből becsültük. A jel egész inszerciószámra visszavezethető skáláját két további genomi régióban is ellenőriztük. A `GeneScore_cells` a galéria teljes tagságát jelöli. A családi signal a ténylegesen exportált trackek jelét egyesíti.

## Kimenetek

| Fájl | Tartalom |
|---|---|
| `figure2_RNA_GeneScore_12_ATAC_families.pdf` | Módosított ábrapár és 12 családi signal heatmap |
| `figure2_RNA_GeneScore_modules.png` | Két génmodul-oldalsávos ábrapár |
| `figure2_ATAC_family_preview.png` | Vas endothelial, Epithelium, Fibroblast előnézet |
| `data/family_index.tsv` | Családok, színek, oldalszámok és sejtszámok |
| `data/family_track_weights.tsv` | A 66 bigWig normalizáló nevezője, súlya és ellenőrzése |
| `data/gene_anchors.tsv` | Promóterek, az összevont peakek, a közös nullpontok és státusz |
| `data/genome_merged_peaks.bed` | A teljes BED-merge kimenete |
| `data/family_profiles.npy` | A 12 család signal mátrixa az indexelt család- és génsorrendben |
| `data/verification.json` | Koordináta-, súly-, szín- és PDF-ellenőrzés |

A mentett promóterek és galériapermutációk az előző Figure 2 munkakészletből származnak. Az új összeállítást a `family_data.py` `prepare`, `extract`, `weights`, `pool` lépései, a `render_families.py` `pair` és `atlas` lépései, majd a `verify_families.py` futása állítja elő. A `pyBigWig` a fő Python-környezetből vagy a `FIG2_PYBIGWIG_MODULE_DIR` beállítással érhető el.

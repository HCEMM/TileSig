# 1. ábra · A pan-cancer CrossNN tanítómintáinak kiválasztása

A reprodukció munkamappája a szkripteket tartalmazó könyvtár. A bemenet a `pancan_devel_v5i.h5`, amelyben 8 382 minta, 178 eredeti `Dx` osztály és 281 232 CpG szerepel. A bemenet ellenőrzött MD5-értéke, `91e8739414913a464c53d11f35378b54`, egyezik a közzétett fájléval. [CrossNN-adatok a Zenodón](https://zenodo.org/records/14006255)

## Mintaválasztás

A küszöb osztályonként legalább 50 minta. Így 40 osztály és 5 789 jelölt minta marad. A balanszolt kvóta a legkisebb megtartott osztály méretének 0,90-szerese, felfelé kerekítve. Ez osztályonként 45 tanítóminta, összesen 1 800 minta. A manifest 3 989 további jelöltet és 2 593, a küszöb miatt kiszűrt mintát rögzít.

Az UMAP osztályonként, az összes CpG folyamatos β-értékéből készül. Az egyes próbák min–max skálázását standardizálás követi a kiválasztási ágon. Az UMAP a teljes próbapanelen számolt Pearson-korrelációs távolságot kapja. A beállítások 3 dimenzió, 5 szomszéd, `min_dist=0.1` és `seed=42`. Az euklideszi távolságokból complete linkage dendrogram készül a három UMAP-koordinátán. A Dynamic Tree Cut beállításai `minClusterSize=5` és `deepSplit=2`. A kvóta körönként egy helyet ad a még elérhető klasztereknek, az egyes klaszterekből a centroidhoz legközelebbi mintákat választva.

## Kimenetek

A `pancan_devel_v5i_umap_dtc` mappában az alábbi fájlok készülnek.

- `pancan_devel_v5i_balanced_train.h5` a négy CrossNN-mezővel, az eredeti CpG- és mintaazonosítókkal, valamint a kiválasztott minták eredeti `betaValues` értékeivel. Az export az eredeti H5 minta- és próbasorrendjét követi.
- `umap_dtc_selection.pdf` egy oldal minden megtartott osztályhoz. Balra az összes jelölt minta és a DTC-csoportok, jobbra a tanítóminták ugyanazon UMAP első két tengelyén.
- `umap_coordinates.tsv` mindhárom UMAP-koordinátával, DTC-csoporttal, centroidtávolsággal és a tanítóminták kiválasztási sorszámával.
- `sample_manifest.tsv` a forrás minden mintájának szerepével. A `remaining` jelölés a fejlesztőállományból fennmaradó mintákat jelöli.
- `class_counts.tsv`, `dtc_cluster_counts.tsv` és `summary.json` a csoportlétszámokkal, a beállításokkal és a mentett β-mátrix ellenőrzőösszegével.

## Futtatás

A szkripteket tartalmazó könyvtárból futtasd. A `CROSSNN_PYTHON` az előkészítéshez és a tanítási indítószkripthez használt Python-interpreter helyét adhatja meg. Az alapérték `python3`.

```bash
NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=8 OMP_NUM_THREADS=8 \
  "${CROSSNN_PYTHON:-python3}" -I -u \
  01_preprocess_pancan_methylation_umap_dtc.py
```

Az alapértékek a script melletti H5-fájlt és kimeneti mappát használják. A `--input` és `--output` külön futáshoz más fájlnevet, illetve egy új kimeneti mappát ad meg.

## A balanszolt CrossNN futás

A `02_train_crossnn_pancan_published.py` 1 800 mintán tanult, a 40 osztály mindegyikéből 45 mintával. A pan-cancer beállítás 3 000 epoch és 99,5% CpG-maszkolás. Az Adam learning rate és a weight decay egyaránt `1e-4`, a batchméret 32, a veszteség súlyozatlan cross-entropy. A bemeneti küszöb `β > 0.6`. A csak a tanítóállományon számolt konstansszűrés után 236 010 CpG maradt, batchenként 1 181 közös, véletlenül kiválasztott CpG-vel. [Közlemény](https://doi.org/10.1038/s43018-025-00976-5) · [A szerzők kódja](https://gitlab.com/euskirchen-lab/crossNN/-/blob/master/training.py)

A tanítási ciklus NVIDIA RTX 5090 GPU-n 96,0 másodperc volt. Az UMAP–DTC kiválasztás után ugyanabból a fejlesztő H5-ből fennmaradó 3 989 mintán 3 859 találat született. A pontosság 96,74%, a kiegyensúlyozott pontosság 97,72%, a makro-F1 0,9642. A publikált prediktorral három fennmaradó mintán, mintánként 3 483 közös CpG-vel egyezett a top predikció és a score-vektor, legfeljebb `2.98e-08` abszolút eltéréssel. A modell a `pancan_crossnn_published_balanced/pancan_balanced_crossnn.pkl` fájlban van. Az összesített és az osztályonkénti eredmény a `model_results` mappában érhető el.

## Az 1. ábra előnézetei

A TCGA szkriptek alapértelmezésben a `tcga_inputs` mappából olvassák a `tcga_mapped_fillna.csv` és a `TCGA-CDR_clinical_data.tsv` fájlokat. A `CROSSNN_TCGA_EXPRESSION` és `CROSSNN_TCGA_CLINICAL` környezeti változóval a két bemenet más helyről is megadható. A bemeneti állományokat külön kell előkészíteni.

A promóter-metiláció exportja alapértelmezésben a szkript mappájában keresi a tanító H5-fájlt és a `pancan_crossnn_published_balanced` futásmappát. Másik munkamappához állítsd be a `CROSSNN_WORK_DIR` változót. A `CROSSNN_TRAIN_H5` közvetlenül felülírja a H5 helyét. Az RNA-előkészítés `figure1_inputs` mappájából másold a `crossnn_promoter_top_genes.tsv` és `crossnn_promoter_top_gene_cpgs.tsv` fájlt a futásmappába, majd a generált `crossnn_promoter_beta.npz` fájlt helyezd vissza a `figure1_inputs` mappába az ábra rendereléséhez.

- A TCGA-mintaazonosítókra ellenőrzött megfeleltetés 21 CrossNN-osztályt és 22 TCGA-projektet tartalmaz. A `CO-READ` a `COAD` és `READ` projekteket fogja össze, a `MELAN` a `SKCM`-hez illeszkedik. A megfeleltetés a `figure1_inputs/tcga_crosswalk.tsv` fájlban van.
- A `figure1_methylation_preview.pdf` osztályonként a tíz legnagyobb pozitív CrossNN-súllyal rendelkező CpG eredeti β-értékeit mutatja. A 210 sor 205 különböző CpG-t tartalmaz, az oszlopokon 945 balanszolt tanítóminta van. A TileSig automatikus mintacsoport-sorrendje közös a két tengelyen, az egyes sorcsoportokon belül a súlyrangsor adja a sorrendet. Egy megjelenített blokk egy CpG 15 tanítómintán vett átlaga. [CrossNN 3b ábra](https://pmc.ncbi.nlm.nih.gov/articles/PMC12296554/#Fig3)
- A kétpaneles `figure1_crossnn_tcga_preview.pdf` osztályonként tíz gént mutat. Az Illumina 450K hg19 annotációból a CpG-szigetbe eső, `TSS200` vagy `TSS1500` jelölésű próbák adják a gén–sziget párokat. Egy párhoz legalább két modell-CpG kell. A párokat az adott osztályhoz tartozó előjeles CpG-súlyok átlaga rangsorolja, génenként a legmagasabb pozitív pontszámú szigetet választva. A TCGA-mátrixban pontos névegyezéssel szereplő, változó expressziójú gének jelennek meg. A bal oldali csoportcímkében az első helyezett gén neve látszik. [Illumina 450K annotáció](https://doi.org/10.18129/B9.bioc.IlluminaHumanMethylation450kanno.ilmn12.hg19)
- A két panel génsorrendje és tumortípus-sorrendje egyezik. A metilációs érték az adott sorhoz rendelt promóter-CpG-k eredeti β-értékeinek átlaga. Az RNA-érték a SurvSig TCGA-mátrix `max(log2(x+1), 0)` transzformációja után, génenként a teljes 10 205 profilból számolt populációs z-score. A kirajzolt 8 277 RNA-profil és a 945 metilációs minta saját mintatengelyen szerepel. Osztályonként öt mintablokk átlaga jelenik meg, az adott osztály minden elérhető mintájával és a forrás szerinti sorrenddel.
- A jelöltek, a kiválasztott CpG-k és az összes modell-CpG szigetenkénti súlyátlagai a `figure1_inputs` mappában vannak. A szigetenkénti tábla 56 293 CpG-t fog össze 19 648 szigetben, 40 osztályhoz, a súlyok előjeles átlagával és abszolútérték-átlagával.

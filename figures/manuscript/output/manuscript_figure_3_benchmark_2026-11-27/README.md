# 3. ábra · Heatmap benchmark

## Végleges 3. ábra

A főtábla a 10 000 × 10 000-es szintetikus PNG- és PDF/SVG-exportméréseket és a 71 752 sejtes fetal lung RNA-benchmarkot mutatja. A PNG-időt a betöltött bemenettől a fájl lezárásáig mérjük. A fetal lung összevetésben mindhárom csomag kiszámítja és alkalmazza ugyanazt a Ward-sorrendet a mért időben. A táblázat ebből méretenként és csomagonként egy futást közöl. A PDF és SVG raszteres exportjánál mindhárom csomag elvégzi ugyanazt a BlockMean-redukciót. [3. ábra PDF](final_figure/figure3.pdf) · [PNG, 300 dpi](final_figure/figure3.png)

Az S1–S4 ábrákat a saját táblázataik követik. Az S1 és S3 skálázási ábrán a feliratok sorozatonként a maximumot jelölik. Az S2 export- és S4 rendezési ábrán minden kirajzolt pont mellett szerepel a mérési érték. Az exportot megszakító memóriahatár elérésekor megfigyelt értékeket kereszt jelöli. [Supplementary PDF](final_figure/figure3_supplementary.pdf) · [Excel-táblák](final_figure/figure3_tables.xlsx) · [Forrásjegyzék](final_figure/source_sha256.json)

A `render_guide_selection.py` ellenőrzi a műveletek és a bemeneti ellenőrzőösszegek egyezését, elkészíti a forrásjegyzéket és az Excel-táblák adatmodelljét. Az Excel-fájl elkészítése után a `render_guide_selection.py --final` állítja elő a kézirat ábráit és a User Guide mérési CSV-it.

## Korábbi kéziratváltozat

[Főábra PDF](figure3_benchmark.pdf) · [PNG](figure3_benchmark.png) · [Futásonkénti mérések](figure3_run_measurements.csv) · [A pontok és az IQR-ek értékei](figure3_summary.csv)

## A–B · Szintetikus mátrixok

A CPU-s TileSig, PyComplexHeatmap és R ComplexHeatmap ugyanazt a seed 1001-gyel előállított, sűrű `float32` normál mátrixot kapta méretenként. A mátrixok oldalhossza 10, 100, 1 000, 2 500, 5 000 és 10 000. A három technikai ismétléshez külön folyamat indult. A hőtérkép törzse minden esetben 2 048 × 2 048 px. Az idő az input beolvasásától a PNG lezárásáig terjed.

## C–D · Fetal lung GeneScore

A rögzített bemenet 8 166 gént, 11 génmodult és 66 sejtcsoportot tartalmaz. A mérés 2 500, 5 000, 10 000 és a teljes 100 940 sejtet használja. Az eredeti GeneScore binárisból minden futás külön számítja ki az azonos, 2 028 × 1 918 értékű, csoporthatárokon belüli blokkátlagokat. Ezek azonos színskálán jelennek meg egy 2 048 × 2 048 px törzsű PNG-ben. Az időmérés a forrás megnyitásától a lezárt PNG igazolásáig tart, a blokkátlagok számításával, átadásával és újbóli beolvasásával együtt. A csomagok betöltése az időmérés előtt történik. A sorrend rögzített. Minden méret–csomag párhoz három külön folyamat indult. [Előkészített mátrixok és sejtkiválasztás](../../validation/fetal_genescore_split_benchmark_2026-11-25/METHODS.md)

A pontok a három ismétlés mediánját, a függőleges vonalak az első és a harmadik kvartilist mutatják. A halvány jelölők az egyedi futások. A vízszintes tengelyeken a mért méretek kategóriaként szerepelnek. A csúcs-RSS a folyamatfa rezidens memóriájának 20 ms-onként mintavett maximuma a teljes folyamatélettartam alatt. Az R-es GeneScore-mérésben a közös Python-előkészítő és az R-megjelenítő együtt szerepel a folyamatfában. A futások sorosan, két kért számítási szállal zajlottak. Az operációs rendszer fájlgyorsítótárának kezelése a szokásos rendszerbeállítást követte. [Szintetikus környezet](synthetic/benchmark_environment.json) · [GeneScore környezet](genescore/benchmark_environment.json)

## Kiegészítő · Rendezés és BlockMean

A 10 000 sejtes GeneScore-bemeneten négy beállítás szerepel, mindegyikhez három könyvtárral. A mérési pontok a november 25-i archívumból származnak. Összesen 12 megfigyelés van, kombinációnként egy. Az első panel a közös rendezés és blokkátlagolás, a rajzoló bemenetének beolvasása és a PNG elkészítése külön rögzített idejeinek összegét mutatja. Az archivált memóriaadat a rajzoló folyamatfához tartozik. [PDF](figure3_supplement_workflow.pdf) · [PNG](figure3_supplement_workflow.png) · [Mért értékek](figure3_workflow_measurements.csv)

## Kiegészítő · bigWig-munkamenet

A 2C panel 15 eredeti ArchR-normalizált bigWig-trackjén a korábban rögzített 10 000 ablak változatlan sorrendjét és 50 darab 100 bp-os binjét használtuk. Az első szakasz a fájlok NAS-ról helyi munkaterületre másolását, a jel kiolvasását, a binátlagokat és a tömörített számtáblák mentését foglalja magában. Négy worker olvassa a trackeket. A következő szakaszok a profilmátrixok betöltése és előkészítése, a PDF kirajzolása és a 300 dpi-s PNG exportja. Mindhárom ismétlésben az eredeti bigWig-fájlok és az új profilmátrixok egyezését ellenőriztük. [PDF](figure3_supplement_bigwig.pdf) · [PNG](figure3_supplement_bigwig.png) · [Futásonkénti mérések](bigwig/benchmark_runs.csv)

## Újrafuttatás

A mérések az előkészített workspace-adatokat és a csomagkörnyezetet használják. A bigWig-méréshez szükséges az eredeti NAS-megosztás. A `FIG2_PYBIGWIG_MODULE_DIR` a meglévő pyBigWig telepítést adja meg a korábbi 2C ábrával azonos módon.

```bash
bench_dir=output/manuscript_figure_3_benchmark_2026-11-27
.venv/bin/python -m benchmarks.synthetic.run --config "$bench_dir/synthetic_config.json" --output "$bench_dir/synthetic"
.venv/bin/python "$bench_dir/benchmark_genescore.py"
.venv/bin/python "$bench_dir/benchmark_bigwig.py"
.venv/bin/python "$bench_dir/render_benchmark_figures.py"
```

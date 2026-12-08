# TileSig AI helper

This pack targets **TileSig 0.1.3** and accompanies the User Guide at
[tilesig.hcemm.eu](https://tilesig.hcemm.eu/index.html#intro-1-11).
It contains all 16 User Guide chapter texts, an updated installation chapter
and an API catalog generated from the same 89 Python modules as the matching
`0.1.3` wheel. The website HTML, styling and navigation are hosted separately.

Use the helper to give a coding assistant the public TileSig API for a particular build, with runnable examples and local lookup. Run the resulting plotting code in an environment with TileSig installed.

## Choose what to share

- **A chat with file attachments.** Attach the standalone Markdown guide or paste its full text. Describe the matrix orientation, source IDs, metadata fields, value transformation, required grouping or order, and output format. A small safe sample is enough to explain the input schema. [Standalone guide](../TILESIG_AI_GUIDE.md)
- **A coding assistant with workspace access.** Extract `tilesig-ai-helper-<version>.zip` from `releases/` in the full checkout, or download **TileSig AI helper ZIP** from Chapter 1 of the illustrated guide. Give the assistant the extracted `tilesig/` path and ask it to read `SKILL.md`. In a client that has made the skill available, invoke `$tilesig`. The source checkout also has the same skill folder. [Project skill](../ai/tilesig/SKILL.md)
- **The offline English User Guide.** Extract the complete guide ZIP and open `index.html`. The helper links in Chapter 1 use files inside the extracted guide. `llms.txt` links text-capable tools to the guide and catalogs.

Name the chapter, section, example or figure you want to adapt, or include its guide URL with the `#anchor`. The full pack includes a chapter index at `references/user-guide.md` and the chapter text. For a chat using only the standalone Markdown, attach the relevant guide excerpt, script or figure if the assistant cannot open it.

## Look up and check the build locally

Run these commands from the extracted `tilesig/` directory or from `ai/tilesig/` in the source checkout.

```bash
python scripts/tilesig_help.py lookup Heatmap.save
python scripts/tilesig_help.py search "dendrogram" --limit 5 --json
python scripts/tilesig_help.py recipes
python scripts/tilesig_help.py recipe split_groups
python scripts/tilesig_help.py verify
python scripts/tilesig_help.py doctor --json
python recipes/split_groups.py example-output
```

`recipe` displays a script for inspection. The final command runs that recipe and needs TileSig installed in the active environment. `verify` checks pack files against their manifest. `doctor` imports the installed package and compares its version and Python-module fingerprint with the catalog. If the fingerprint differs, use the live signatures or a helper generated from that build. [Lookup details](../ai/tilesig/references/lookup.md)

## Használat magyarul

Egyszerű chatben csatold a `TILESIG_AI_GUIDE.md` fájlt, vagy másold be a teljes szövegét. A ZIP-et olyan kódoló asszisztenssel használd, amely hozzáfér a kicsomagolt mappához. Add meg a mappa elérési útját, és kérd meg, hogy a `SKILL.md` fájlból induljon. Ha a kliensben elérhető a skill, `$tilesig` néven hívhatod meg. A fenti parancsokat a kicsomagolt `tilesig/` mappából futtasd. [Önálló Markdown útmutató](../TILESIG_AI_GUIDE.md)

Add meg a fejezet vagy ábra címét, a szakasz számát vagy a linkjét. Példaüzenet az útmutató mellé.

> A TileSig útmutató 3.1 szakasza alapján írj futtatható példát a `matrix.tsv` fájlhoz. A sorok gének, az oszlopok minták. A `sample_groups.tsv` `sample_id` mezőjét illeszd a mátrix oszlopazonosítóihoz, és a `group` oszlopból készíts felső annotációt. Az értékek már normalizáltak. Tartsd meg a mátrix bemeneti sorrendjét, ments SVG-t és PNG-t, és ellenőrizd a megjelenített mintaazonosítókat.

## Rebuild from this source-only repository

The website is hosted separately. The included helper retains its verified
16 chapter texts and chapter/section index, so rebuilding does not require the
website HTML or its figure assets. From the repository root, with TileSig installed:

```bash
python tools/build_ai_helper.py --check
python tools/build_ai_helper.py
```

The first command verifies freshness; the second rebuilds the matching helper.
When a full rendered guide is available in the original authoring workspace,
the builder continues to validate its HTML and chapter sources instead.

# TileSig User Guide chapter map

Name a chapter or exact section number, title, or `index.html#anchor` from the illustrated guide. With the full helper pack, read the matching bundled chapter text and verify calls against `api.json`. With this document alone, use the map to identify the section and request its text or example when needed. A section reference identifies a workflow; it does not give the assistant access to your browser or data.

The complete User Guide contains the figures and downloadable scripts referenced by these texts. Supply the relevant figure or script when an exact visual example is required. Paths beginning `index.html`, `assets/` or `code/` are relative to that full guide, not this helper.

## Chapters

- [1: Introduction and installation](chapters/chapter-01.md)
- [2: Build and control a heatmap](chapters/chapter-02.md)
- [3: Add context around the matrix](chapters/chapter-03.md)
- [4: Compose aligned views](chapters/chapter-04.md)
- [5: Explain colours and symbols](chapters/chapter-05.md)
- [6: Add marks to resolved views](chapters/chapter-06.md)
- [7: Read multi-event patterns](chapters/chapter-07.md)
- [8: Explore set overlaps](chapters/chapter-08.md)
- [9: Take TileSig into other workflows](chapters/chapter-09.md)
- [10: Compare distributions and build summary panels](chapters/chapter-10.md)
- [11: Add depth to a heatmap](chapters/chapter-11.md)
- [12: Map signals along chromosomes](chapters/chapter-12.md)
- [13: Build complete analytical figures](chapters/chapter-13.md)
- [14: Keep heatmap comparisons consistent](chapters/chapter-14.md)
- [15: Signal-profile heatmaps](chapters/chapter-15.md)
- [16: Development environments](chapters/chapter-16.md)

## Chapter 1: Introduction and installation

[Read the bundled chapter](chapters/chapter-01.md).

- **1.1 What is a complex heatmap?** — `index.html#intro-1-1`
- **1.2 Speed and memory efficiency** — `index.html#intro-1-2`
- **1.3 Package names and requirements** — `index.html#intro-1-3`
- **1.4 Create a Python environment** — `index.html#intro-1-4`
- **1.5 Install from PyPI** — `index.html#intro-1-5`
- **1.6 GitHub, source and local wheel installation** — `index.html#intro-1-6`
- **1.7 Check the installation** — `index.html#intro-1-7`
- **1.8 Your first heatmap** — `index.html#intro-1-8`
- **1.9 Common installation questions** — `index.html#intro-1-9`
- **1.10 Continue through the guide** — `index.html#intro-1-10`
- **1.11 TileSig AI helper** — `index.html#intro-1-11`

## Chapter 2: Build and control a heatmap

[Read the bundled chapter](chapters/chapter-02.md).

- **2.1 Choose what the colours mean** — `index.html#ch2-2-1-choose-what-the-colours-mean`
- **2.1.1 Scale either axis and label the cells** — `index.html#ch2-2-1-1-scale-either-axis-and-label-the-cells`
- **2.1.2 Use a named continuous palette** — `index.html#ch2-2-1-2-use-a-named-continuous-palette`
- **2.2 Give the figure context** — `index.html#ch2-2-2-give-the-figure-context`
- **2.3 Decide what clustering should compare** — `index.html#ch2-2-3-decide-what-clustering-should-compare`
- **2.3.1 Distances: names, a matrix function or a pairwise function** — `index.html#ch2-2-3-1-distances-names-a-matrix-function-or-a-pairwise-function`
- **2.3.2 Hierarchies and external clustering** — `index.html#ch2-2-3-2-hierarchies-and-external-clustering`
- **2.3.3 Position and style the hierarchy** — `index.html#ch2-2-3-3-position-and-style-the-hierarchy`
- **2.3.4 Rotate branches without changing the hierarchy** — `index.html#ch2-2-3-4-rotate-branches-without-changing-the-hierarchy`
- **2.3.5 Automatically order split and unsplit matrices** — `index.html#ch2-2-3-5-automatically-order-split-and-unsplit-matrices`
- **2.3.6 Order items within a fixed split** — `index.html#ch2-2-3-6-order-items-within-a-fixed-split`
- **2.4 Supply an exact row or column order** — `index.html#ch2-2-4-supply-an-exact-row-or-column-order`
- **2.5 Compute an order from neighbouring-profile similarity** — `index.html#ch2-2-5-compute-an-order-from-neighbouring-profile-similarity`
- **2.6 Separate readable labels from stable IDs** — `index.html#ch2-2-6-separate-readable-labels-from-stable-ids`
- **2.7 Build explicit groups without losing individual items** — `index.html#ch2-2-7-build-explicit-groups-without-losing-individual-items`
- **2.7.1 Partition profiles with repeated k-means** — `index.html#ch2-2-7-1-partition-profiles-with-repeated-k-means`
- **2.7.2 Split by one or several metadata variables** — `index.html#ch2-2-7-2-split-by-one-or-several-metadata-variables`
- **2.7.3 Cut a global tree** — `index.html#ch2-2-7-3-cut-a-global-tree`
- **2.7.4 Control the sequence of groups** — `index.html#ch2-2-7-4-control-the-sequence-of-groups`
- **2.7.5 Write useful group titles** — `index.html#ch2-2-7-5-write-useful-group-titles`
- **2.7.6 Style grouped labels and titles** — `index.html#ch2-2-7-6-style-grouped-labels-and-titles`
- **2.7.7 Choose gaps and borders** — `index.html#ch2-2-7-7-choose-gaps-and-borders`
- **2.7.8 Keep annotation tracks aligned** — `index.html#ch2-2-7-8-keep-annotation-tracks-aligned`
- **2.8 Choose how much detail reaches the output** — `index.html#ch2-2-8-choose-how-much-detail-reaches-the-output`
- **2.8.1 Average the values covered by each pixel** — `index.html#ch2-2-8-1-average-the-values-covered-by-each-pixel`
- **2.8.2 Compare means and shares on a fixed grid** — `index.html#ch2-2-8-2-compare-means-and-shares-on-a-fixed-grid`
- **2.9 Add graphical rules to the heatmap body** — `index.html#ch2-2-9-add-graphical-rules-to-the-heatmap-body`
- **2.9.1 Draw cell by cell** — `index.html#ch2-2-9-1-draw-cell-by-cell`
- **2.9.2 Draw whole layers or use the new slice context** — `index.html#ch2-2-9-2-draw-whole-layers-or-use-the-new-slice-context`
- **2.10 Specify physical dimensions** — `index.html#ch2-2-10-specify-physical-dimensions`
- **2.11 Prepare, render and save deliberately** — `index.html#ch2-2-11-prepare-render-and-save-deliberately`
- **2.12 Recover orders and hierarchies** — `index.html#ch2-2-12-recover-orders-and-hierarchies`
- **2.13 Select part of an existing heatmap** — `index.html#ch2-2-13-select-part-of-an-existing-heatmap`

## Chapter 3: Add context around the matrix

[Read the bundled chapter](chapters/chapter-03.md).

- **3.1 Attach metadata to the correct axis** — `index.html#ch3-3-1-attach-metadata-to-the-correct-axis`
- **3.2 Encode categories and continuous metadata** — `index.html#ch3-3-2-encode-categories-and-continuous-metadata`
- **3.2.1 Add symbols inside metadata cells** — `index.html#ch3-3-2-1-add-symbols-inside-metadata-cells`
- **3.3 Reserve a band for a later drawing** — `index.html#ch3-3-3-reserve-a-band-for-a-later-drawing`
- **3.4 Give groups their own graphical regions** — `index.html#ch3-3-4-give-groups-their-own-graphical-regions`
- **3.4.1 Label the groups actually being displayed** — `index.html#ch3-3-4-1-label-the-groups-actually-being-displayed`
- **3.4.2 Draw a summary inside each block** — `index.html#ch3-3-4-2-draw-a-summary-inside-each-block`
- **3.5 Place small local images beside observations** — `index.html#ch3-3-5-place-small-local-images-beside-observations`
- **3.6 Put measurements on a point scale** — `index.html#ch3-3-6-put-measurements-on-a-point-scale`
- **3.7 Show trends across the displayed item sequence** — `index.html#ch3-3-7-show-trends-across-the-displayed-item-sequence`
- **3.8 Distinguish counts, signed offsets and proportions** — `index.html#ch3-3-8-distinguish-counts-signed-offsets-and-proportions`
- **3.9 Retain replicate variation with boxes** — `index.html#ch3-3-9-retain-replicate-variation-with-boxes`
- **3.10 Make histogram binning explicit** — `index.html#ch3-3-10-make-histogram-binning-explicit`
- **3.11 Choose a density encoding deliberately** — `index.html#ch3-3-11-choose-a-density-encoding-deliberately`
- **3.12 Use overlap to compare distribution profiles** — `index.html#ch3-3-12-use-overlap-to-compare-distribution-profiles`
- **3.13 Fold ordered traces into horizon bands** — `index.html#ch3-3-13-fold-ordered-traces-into-horizon-bands`
- **3.14 Give text enough space and a clear anchor** — `index.html#ch3-3-14-give-text-enough-space-and-a-clear-anchor`
- **3.15 Combine a number with its bar length** — `index.html#ch3-3-15-combine-a-number-with-its-bar-length`
- **3.16 Assign your own graphics to explicit states** — `index.html#ch3-3-16-assign-your-own-graphics-to-explicit-states`
- **3.17 Mark a few observations without labelling every row** — `index.html#ch3-3-17-mark-a-few-observations-without-labelling-every-row`
- **3.18 Connect item groups to a separate panel** — `index.html#ch3-3-18-connect-item-groups-to-a-separate-panel`
- **3.19 Use measured text boxes for longer notes** — `index.html#ch3-3-19-use-measured-text-boxes-for-longer-notes`
- **3.19.1 Construct and measure the note** — `index.html#ch3-3-19-1-construct-and-measure-the-note`
- **3.19.2 Connect notes to displayed row groups** — `index.html#ch3-3-19-2-connect-notes-to-displayed-row-groups`
- **3.20 Summarise items or orthogonal slices** — `index.html#ch3-3-20-summarise-items-or-orthogonal-slices`
- **3.21 Assemble and control complete annotation collections** — `index.html#ch3-3-21-assemble-and-control-complete-annotation-collections`
- **3.21.1 Set common appearance and track visibility** — `index.html#ch3-3-21-1-set-common-appearance-and-track-visibility`
- **3.21.2 Choose physical band sizes** — `index.html#ch3-3-21-2-choose-physical-band-sizes`
- **3.21.3 Set display headings without changing track IDs** — `index.html#ch3-3-21-3-set-display-headings-without-changing-track-ids`
- **3.22 Inspect and reuse annotation objects** — `index.html#ch3-3-22-inspect-and-reuse-annotation-objects`
- **3.23 Build a reusable annotation from a small Python rule** — `index.html#ch3-3-23-build-a-reusable-annotation-from-a-small-python-rule`
- **3.23.1 Use one callback for every displayed item** — `index.html#ch3-3-23-1-use-one-callback-for-every-displayed-item`

## Chapter 4: Compose aligned views

[Read the bundled chapter](chapters/chapter-04.md).

- **4.1 Establish which observations the panels share** — `index.html#ch4-4-1-establish-which-observations-the-panels-share`
- **4.1.1 Match source identities rather than source positions** — `index.html#ch4-4-1-1-match-source-identities-rather-than-source-positions`
- **4.1.2 Assemble a variable number of views** — `index.html#ch4-4-1-2-assemble-a-variable-number-of-views`
- **4.2 Choose the reference for ordering and groups** — `index.html#ch4-4-2-choose-the-reference-for-ordering-and-groups`
- **4.2.1 Keep panel placement while changing the ordering source** — `index.html#ch4-4-2-1-keep-panel-placement-while-changing-the-ordering-source`
- **4.2.2 Propagate a partition through every view** — `index.html#ch4-4-2-2-propagate-a-partition-through-every-view`
- **4.2.3 Configure the analysis before arranging the figure** — `index.html#ch4-4-2-3-configure-the-analysis-before-arranging-the-figure`
- **4.3 Budget physical space for the cells** — `index.html#ch4-4-3-budget-physical-space-for-the-cells`
- **4.3.1 Separate cell-body dimensions from total component dimensions** — `index.html#ch4-4-3-1-separate-cell-body-dimensions-from-total-component-dimensions`
- **4.3.2 Allocate a body-width budget by weights** — `index.html#ch4-4-3-2-allocate-a-body-width-budget-by-weights`
- **4.3.3 Set clearances between neighbouring components** — `index.html#ch4-4-3-3-set-clearances-between-neighbouring-components`
- **4.4 Give the composition a clear heading** — `index.html#ch4-4-4-give-the-composition-a-clear-heading`
- **4.5 Keep context tracks and cell bodies aligned** — `index.html#ch4-4-5-keep-context-tracks-and-cell-bodies-aligned`
- **4.5.1 Preserve physical track sizes** — `index.html#ch4-4-5-1-preserve-physical-track-sizes`
- **4.5.2 Place long annotation names before adding empty space** — `index.html#ch4-4-5-2-place-long-annotation-names-before-adding-empty-space`
- **4.6 Treat metadata as independent components** — `index.html#ch4-4-6-treat-metadata-as-independent-components`
- **4.6.1 Compose a metadata-only overview** — `index.html#ch4-4-6-1-compose-a-metadata-only-overview`
- **4.7 Stack views along a shared column axis** — `index.html#ch4-4-7-stack-views-along-a-shared-column-axis`
- **4.7.1 Move observation identity onto the column axis** — `index.html#ch4-4-7-1-move-observation-identity-onto-the-column-axis`
- **4.7.2 Combine independent column tracks with attached row context** — `index.html#ch4-4-7-2-combine-independent-column-tracks-with-attached-row-context`
- **4.8 Select observations and components explicitly** — `index.html#ch4-4-8-select-observations-and-components-explicitly`
- **4.8.1 Select rows and panels in a horizontal composition** — `index.html#ch4-4-8-1-select-rows-and-panels-in-a-horizontal-composition`
- **4.8.2 Select panels and columns in a vertical composition** — `index.html#ch4-4-8-2-select-panels-and-columns-in-a-vertical-composition`
- **4.9 Render the figure and inspect its resolved structure** — `index.html#ch4-4-9-render-the-figure-and-inspect-its-resolved-structure`
- **4.9.1 Save files or obtain SVG text** — `index.html#ch4-4-9-1-save-files-or-obtain-svg-text`
- **4.9.2 Recover source positions, IDs and linkage arrays** — `index.html#ch4-4-9-2-recover-source-positions-ids-and-linkage-arrays`
- **4.10 Apply visual defaults within a controlled context** — `index.html#ch4-4-10-apply-visual-defaults-within-a-controlled-context`
- **4.11 Add final margins without stretching the data** — `index.html#ch4-4-11-add-final-margins-without-stretching-the-data`

## Chapter 5: Explain colours and symbols

[Read the bundled chapter](chapters/chapter-05.md).

- **5.1 Start with the colour mapping** — `index.html#ch5-5-1-start-with-the-colour-mapping`
- **5.1.1 Separate colour anchors from reading marks** — `index.html#ch5-5-1-1-separate-colour-anchors-from-reading-marks`
- **5.1.2 Keep category identity and missingness explicit** — `index.html#ch5-5-1-2-keep-category-identity-and-missingness-explicit`
- **5.2 Make a numeric key readable** — `index.html#ch5-5-2-make-a-numeric-key-readable`
- **5.2.1 Control the bar body and orientation** — `index.html#ch5-5-2-1-control-the-bar-body-and-orientation`
- **5.2.2 Style the text that carries the meaning** — `index.html#ch5-5-2-2-style-the-text-that-carries-the-meaning`
- **5.2.3 Resolve nearby labels without moving their values** — `index.html#ch5-5-2-3-resolve-nearby-labels-without-moving-their-values`
- **5.2.4 Choose tick bands and precision** — `index.html#ch5-5-2-4-choose-tick-bands-and-precision`
- **5.3 Explain deliberate changes in scale geometry** — `index.html#ch5-5-3-explain-deliberate-changes-in-scale-geometry`
- **5.3.1 Reverse presentation while retaining the mapping** — `index.html#ch5-5-3-1-reverse-presentation-while-retaining-the-mapping`
- **5.3.2 Give intervals equal or weighted visual lengths** — `index.html#ch5-5-3-2-give-intervals-equal-or-weighted-visual-lengths`
- **5.3.3 Distinguish a colour threshold from a data claim** — `index.html#ch5-5-3-3-distinguish-a-colour-threshold-from-a-data-claim`
- **5.4 Arrange named keys for categories** — `index.html#ch5-5-4-arrange-named-keys-for-categories`
- **5.4.1 Sample reference colours without binning the matrix** — `index.html#ch5-5-4-1-sample-reference-colours-without-binning-the-matrix`
- **5.4.2 Fill rows or columns in a predictable order** — `index.html#ch5-5-4-2-fill-rows-or-columns-in-a-predictable-order`
- **5.4.3 Allow descriptions to occupy multiple lines** — `index.html#ch5-5-4-3-allow-descriptions-to-occupy-multiple-lines`
- **5.5 Match the marks used in the figure** — `index.html#ch5-5-5-match-the-marks-used-in-the-figure`
- **5.5.1 Use symbols with distinct visual roles** — `index.html#ch5-5-5-1-use-symbols-with-distinct-visual-roles`
- **5.5.2 Draw an explicit custom key** — `index.html#ch5-5-5-2-draw-an-explicit-custom-key`
- **5.6 Pack and measure a complete explanation** — `index.html#ch5-5-6-pack-and-measure-a-complete-explanation`
- **5.6.1 Wrap complete legends within physical bounds** — `index.html#ch5-5-6-1-wrap-complete-legends-within-physical-bounds`
- **5.6.2 Measure the object that will actually be exported** — `index.html#ch5-5-6-2-measure-the-object-that-will-actually-be-exported`
- **5.7 Attach keys to their source tracks** — `index.html#ch5-5-7-attach-keys-to-their-source-tracks`
- **5.7.1 Configure numeric and categorical context together** — `index.html#ch5-5-7-1-configure-numeric-and-categorical-context-together`
- **5.7.2 Hide a key while retaining its observations** — `index.html#ch5-5-7-2-hide-a-key-while-retaining-its-observations`
- **5.7.3 Change automatic key presentation without changing cells** — `index.html#ch5-5-7-3-change-automatic-key-presentation-without-changing-cells`
- **5.8 Place and share explanations across panels** — `index.html#ch5-5-8-place-and-share-explanations-across-panels`
- **5.8.1 Separate the location from each key's direction** — `index.html#ch5-5-8-1-separate-the-location-from-each-key-s-direction`
- **5.8.2 Move annotations into the matrix-key region** — `index.html#ch5-5-8-2-move-annotations-into-the-matrix-key-region`
- **5.8.3 Share only definitions that mean the same thing** — `index.html#ch5-5-8-3-share-only-definitions-that-mean-the-same-thing`
- **5.9 Add and reuse custom explanations** — `index.html#ch5-5-9-add-and-reuse-custom-explanations`
- **5.9.1 Add semantic keys for complex marks** — `index.html#ch5-5-9-1-add-semantic-keys-for-complex-marks`
- **5.9.2 Extract a key from a configured source** — `index.html#ch5-5-9-2-extract-a-key-from-a-configured-source`

## Chapter 6: Add marks to resolved views

[Read the bundled chapter](chapters/chapter-06.md).

- **6.1 Register marks on an object** — `index.html#ch6-6-1-register-marks-on-an-object`
- **6.1.1 Separate preparation from drawing** — `index.html#ch6-6-1-1-separate-preparation-from-drawing`
- **6.1.2 Discover the regions that actually exist** — `index.html#ch6-6-1-2-discover-the-regions-that-actually-exist`
- **6.2 Choose the coordinate system deliberately** — `index.html#ch6-6-2-choose-the-coordinate-system-deliberately`
- **6.2.1 Draw rectangles, lines, circles and text** — `index.html#ch6-6-2-1-draw-rectangles-lines-circles-and-text`
- **6.2.2 Relate fractions to physical measurements** — `index.html#ch6-6-2-2-relate-fractions-to-physical-measurements`
- **6.2.3 Inset a frame and give it numeric domains** — `index.html#ch6-6-2-3-inset-a-frame-and-give-it-numeric-domains`
- **6.2.4 Match the scale of an existing numeric track** — `index.html#ch6-6-2-4-match-the-scale-of-an-existing-numeric-track`
- **6.3 Target the final order and selected slices** — `index.html#ch6-6-3-target-the-final-order-and-selected-slices`
- **6.3.1 Locate an observation by source identity** — `index.html#ch6-6-3-1-locate-an-observation-by-source-identity`
- **6.3.2 Select a row slice, column slice or tile** — `index.html#ch6-6-3-2-select-a-row-slice-column-slice-or-tile`
- **6.3.3 Follow visible name envelopes** — `index.html#ch6-6-3-3-follow-visible-name-envelopes`
- **6.3.4 Keep slice titles attached to their own slice** — `index.html#ch6-6-3-4-keep-slice-titles-attached-to-their-own-slice`
- **6.3.5 Explain spans in an existing hierarchy** — `index.html#ch6-6-3-5-explain-spans-in-an-existing-hierarchy`
- **6.4 Annotate the context bands precisely** — `index.html#ch6-6-4-annotate-the-context-bands-precisely`
- **6.4.1 Let each annotation follow its own axis** — `index.html#ch6-6-4-1-let-each-annotation-follow-its-own-axis`
- **6.4.2 Disambiguate repeated track labels** — `index.html#ch6-6-4-2-disambiguate-repeated-track-labels`
- **6.4.3 Draw brackets in a reserved side band** — `index.html#ch6-6-4-3-draw-brackets-in-a-reserved-side-band`
- **6.5 Add explanations to complete compositions** — `index.html#ch6-6-5-add-explanations-to-complete-compositions`
- **6.5.1 Use the same target in horizontal and vertical layouts** — `index.html#ch6-6-5-1-use-the-same-target-in-horizontal-and-vertical-layouts`
- **6.5.2 Reserve margins before adding headings** — `index.html#ch6-6-5-2-reserve-margins-before-adding-headings`
- **6.5.3 Make the summary calculation explicit** — `index.html#ch6-6-5-3-make-the-summary-calculation-explicit`
- **6.6 Keep marks consistent with exported data** — `index.html#ch6-6-6-keep-marks-consistent-with-exported-data`
- **6.6.1 Place distribution quantiles on value bins** — `index.html#ch6-6-6-1-place-distribution-quantiles-on-value-bins`
- **6.6.2 Export the full page or a measured crop** — `index.html#ch6-6-6-2-export-the-full-page-or-a-measured-crop`
- **6.6.3 Make repeated exports reproducible** — `index.html#ch6-6-6-3-make-repeated-exports-reproducible`
- **6.7 Drawing contract and practical limits** — `index.html#ch6-6-7-drawing-contract-and-practical-limits`

## Chapter 7: Read multi-event patterns

[Read the bundled chapter](chapters/chapter-07.md).

- **7.1 Understand what a cell and a summary count** — `index.html#ch7-7-1-understand-what-a-cell-and-a-summary-count`
- **7.1.1 Start with a named event table** — `index.html#ch7-7-1-1-start-with-a-named-event-table`
- **7.1.2 Separate type occurrences from affected runs** — `index.html#ch7-7-1-2-separate-type-occurrences-from-affected-runs`
- **7.1.3 Read an OncoPrint of gene alterations** — `index.html#ch7-7-1-3-read-an-oncoprint-of-gene-alterations`
- **7.2 Choose an input representation** — `index.html#ch7-7-2-choose-an-input-representation`
- **7.2.1 Parse scalar strings deliberately** — `index.html#ch7-7-2-1-parse-scalar-strings-deliberately`
- **7.2.2 Use a binary matrix for each type** — `index.html#ch7-7-2-2-use-a-binary-matrix-for-each-type`
- **7.2.3 Align incomplete identity sets explicitly** — `index.html#ch7-7-2-3-align-incomplete-identity-sets-explicitly`
- **7.2.4 Import a local tabular source without losing labels** — `index.html#ch7-7-2-4-import-a-local-tabular-source-without-losing-labels`
- **7.2.5 Build an OncoPrint from long-form event records** — `index.html#ch7-7-2-5-build-an-oncoprint-from-long-form-event-records`
- **7.3 Design event marks and their explanation** — `index.html#ch7-7-3-design-event-marks-and-their-explanation`
- **7.3.1 Generate rectangles and circles** — `index.html#ch7-7-3-1-generate-rectangles-and-circles`
- **7.3.2 Make the layer order visible** — `index.html#ch7-7-3-2-make-the-layer-order-visible`
- **7.3.3 Distinguish the base field from a background callback** — `index.html#ch7-7-3-3-distinguish-the-base-field-from-a-background-callback`
- **7.3.4 Handle the whole active combination in one callback** — `index.html#ch7-7-3-4-handle-the-whole-active-combination-in-one-callback`
- **7.3.5 Preview the combinations before building a large view** — `index.html#ch7-7-3-5-preview-the-combinations-before-building-a-large-view`
- **7.4 Add secondary information without double-counting it** — `index.html#ch7-7-4-add-secondary-information-without-double-counting-it`
- **7.4.1 Select the primary types for bars and percentages** — `index.html#ch7-7-4-1-select-the-primary-types-for-bars-and-percentages`
- **7.4.2 Batch callbacks with the same semantics** — `index.html#ch7-7-4-2-batch-callbacks-with-the-same-semantics`
- **7.4.3 Interpret optional indices after layout** — `index.html#ch7-7-4-3-interpret-optional-indices-after-layout`
- **7.5 Control the displayed structure** — `index.html#ch7-7-5-control-the-displayed-structure`
- **7.5.1 Give names and percentages their own space** — `index.html#ch7-7-5-1-give-names-and-percentages-their-own-space`
- **7.5.2 Filter empty display axes with a stated denominator** — `index.html#ch7-7-5-2-filter-empty-display-axes-with-a-stated-denominator`
- **7.5.3 Choose input, pattern or explicit order** — `index.html#ch7-7-5-3-choose-input-pattern-or-explicit-order`
- **7.5.4 Use named groups and physical gaps** — `index.html#ch7-7-5-4-use-named-groups-and-physical-gaps`
- **7.6 Configure the event summaries** — `index.html#ch7-7-6-configure-the-event-summaries`
- **7.6.1 Select types and dimensions independently on each axis** — `index.html#ch7-7-6-1-select-types-and-dimensions-independently-on-each-axis`
- **7.6.2 Read stacked fractions as co-occurring type fractions** — `index.html#ch7-7-6-2-read-stacked-fractions-as-co-occurring-type-fractions`
- **7.6.3 Move a summary and reverse its numeric axis** — `index.html#ch7-7-6-3-move-a-summary-and-reverse-its-numeric-axis`
- **7.6.4 Combine summaries with identity-bound metadata** — `index.html#ch7-7-6-4-combine-summaries-with-identity-bound-metadata`
- **7.7 Assemble related panels with matching identities** — `index.html#ch7-7-7-assemble-related-panels-with-matching-identities`
- **7.7.1 Compare events with a numeric module panel** — `index.html#ch7-7-7-1-compare-events-with-a-numeric-module-panel`
- **7.7.2 Compare events with numeric run metrics** — `index.html#ch7-7-7-2-compare-events-with-numeric-run-metrics`
- **7.7.3 Apply shared row groups to the composition** — `index.html#ch7-7-7-3-apply-shared-row-groups-to-the-composition`
- **7.7.4 Preserve source meaning through object operations** — `index.html#ch7-7-7-4-preserve-source-meaning-through-object-operations`
- **7.7.5 Rebuild when the intended cohort changes** — `index.html#ch7-7-7-5-rebuild-when-the-intended-cohort-changes`
- **7.8 Export and inspect the source contract** — `index.html#ch7-7-8-export-and-inspect-the-source-contract`

## Chapter 8: Explore set overlaps

[Read the bundled chapter](chapters/chapter-08.md).

- **8.1 Start with a small overlap view** — `index.html#ch8-8-1-start-with-a-small-overlap-view`
- **8.2 Prepare membership and its universe** — `index.html#ch8-8-2-prepare-membership-and-its-universe`
- **8.2.1 Use lists or a binary source table** — `index.html#ch8-8-2-1-use-lists-or-a-binary-source-table`
- **8.2.2 Specify known outside identities** — `index.html#ch8-8-2-2-specify-known-outside-identities`
- **8.2.3 Supply an outside count when IDs are unavailable** — `index.html#ch8-8-2-3-supply-an-outside-count-when-ids-are-unavailable`
- **8.3 Give each query a precise meaning** — `index.html#ch8-8-3-give-each-query-a-precise-meaning`
- **8.3.1 Compare distinct, intersect and union** — `index.html#ch8-8-3-1-compare-distinct-intersect-and-union`
- **8.3.2 Use a measure other than item count** — `index.html#ch8-8-3-2-use-a-measure-other-than-item-count`
- **8.4 Inspect, select and align combination matrices** — `index.html#ch8-8-4-inspect-select-and-align-combination-matrices`
- **8.4.1 Separate bits, measures and source membership** — `index.html#ch8-8-4-1-separate-bits-measures-and-source-membership`
- **8.4.2 Filter displayed queries** — `index.html#ch8-8-4-2-filter-displayed-queries`
- **8.4.3 Rebuild queries when the selected sets change** — `index.html#ch8-8-4-3-rebuild-queries-when-the-selected-sets-change`
- **8.4.4 Include empty sets and absent queries** — `index.html#ch8-8-4-4-include-empty-sets-and-absent-queries`
- **8.4.5 Normalize several sources to shared queries** — `index.html#ch8-8-4-5-normalize-several-sources-to-shared-queries`
- **8.5 Control orientation, order and marks** — `index.html#ch8-8-5-control-orientation-order-and-marks`
- **8.5.1 Set the plot orientation explicitly** — `index.html#ch8-8-5-1-set-the-plot-orientation-explicitly`
- **8.5.2 Build complete display permutations** — `index.html#ch8-8-5-2-build-complete-display-permutations`
- **8.5.3 Style dots, connectors and backgrounds** — `index.html#ch8-8-5-3-style-dots-connectors-and-backgrounds`
- **8.5.4 Highlight named query patterns** — `index.html#ch8-8-5-4-highlight-named-query-patterns`
- **8.6 Design summaries and companion panels** — `index.html#ch8-8-6-design-summaries-and-companion-panels`
- **8.6.1 Give bars explicit scales and label space** — `index.html#ch8-8-6-1-give-bars-explicit-scales-and-label-space`
- **8.6.2 Choose the side and count direction** — `index.html#ch8-8-6-2-choose-the-side-and-count-direction`
- **8.6.3 Combine size bars with metadata** — `index.html#ch8-8-6-3-combine-size-bars-with-metadata`
- **8.6.4 Share one dot field across several measures** — `index.html#ch8-8-6-4-share-one-dot-field-across-several-measures`
- **8.6.5 Add a native overlay to resolved geometry** — `index.html#ch8-8-6-5-add-a-native-overlay-to-resolved-geometry`
- **8.6.6 Align set rows with a numeric companion** — `index.html#ch8-8-6-6-align-set-rows-with-a-numeric-companion`
- **8.6.7 Align query columns with a numeric companion** — `index.html#ch8-8-6-7-align-query-columns-with-a-numeric-companion`
- **8.6.8 Distinguish a display edit from a new source** — `index.html#ch8-8-6-8-distinguish-a-display-edit-from-a-new-source`
- **8.7 Compare groups from a local task table** — `index.html#ch8-8-7-compare-groups-from-a-local-task-table`
- **8.7.1 Import a reproducible source** — `index.html#ch8-8-7-1-import-a-reproducible-source`
- **8.7.2 Compare counts with shared ranges** — `index.html#ch8-8-7-2-compare-counts-with-shared-ranges`
- **8.7.3 Compare fractions with named denominators** — `index.html#ch8-8-7-3-compare-fractions-with-named-denominators`
- **8.7.4 Inspect measurements within each query** — `index.html#ch8-8-7-4-inspect-measurements-within-each-query`
- **8.8 Work with covered ranges** — `index.html#ch8-8-8-work-with-covered-ranges`
- **8.8.1 Count coverage rather than input records** — `index.html#ch8-8-8-1-count-coverage-rather-than-input-records`
- **8.8.2 Clip to known coordinates and extract the outside ranges** — `index.html#ch8-8-8-2-clip-to-known-coordinates-and-extract-the-outside-ranges`
- **8.8.3 Add range-level summaries and readable units** — `index.html#ch8-8-8-3-add-range-level-summaries-and-readable-units`
- **8.8.4 Declare coordinate, strand and budget policies** — `index.html#ch8-8-8-4-declare-coordinate-strand-and-budget-policies`
- **8.9 Export and use the function reference** — `index.html#ch8-8-9-export-and-use-the-function-reference`

## Chapter 9: Take TileSig into other workflows

[Read the bundled chapter](chapters/chapter-09.md).

- **9.1 Build a heatmap with pheatmap** — `index.html#ch9-9-1-build-a-heatmap-with-pheatmap`
- **9.1.1 Cluster and label a calibration matrix** — `index.html#ch9-9-1-1-cluster-and-label-a-calibration-matrix`
- **9.1.2 Map familiar arguments to TileSig** — `index.html#ch9-9-1-2-map-familiar-arguments-to-tilesig`
- **9.1.3 Inspect the order and compare a reference** — `index.html#ch9-9-1-3-inspect-the-order-and-compare-a-reference`
- **9.2 Align a Matplotlib chart with a heatmap** — `index.html#ch9-9-2-align-a-matplotlib-chart-with-a-heatmap`
- **9.2.1 Match the profile to the matrix columns** — `index.html#ch9-9-2-1-match-the-profile-to-the-matrix-columns`
- **9.2.2 Export the assembled figure** — `index.html#ch9-9-2-2-export-the-assembled-figure`
- **9.3 Style text in native figures** — `index.html#ch9-9-3-style-text-in-native-figures`
- **9.3.1 Titles and slice titles** — `index.html#ch9-9-3-1-titles-and-slice-titles`
- **9.3.2 Row and column names** — `index.html#ch9-9-3-2-row-and-column-names`
- **9.3.3 Annotation titles** — `index.html#ch9-9-3-3-annotation-titles`
- **9.3.4 Annotation text** — `index.html#ch9-9-3-4-annotation-text`
- **9.3.5 Legend text** — `index.html#ch9-9-3-5-legend-text`
- **9.3.6 Format separate segments in a text box** — `index.html#ch9-9-3-6-format-separate-segments-in-a-text-box`
- **9.4 Display a static heatmap in Streamlit** — `index.html#ch9-9-4-display-a-static-heatmap-in-streamlit`
- **9.4.1 Run the example app** — `index.html#ch9-9-4-1-run-the-example-app`
- **9.4.2 Hand an SVG to the app** — `index.html#ch9-9-4-2-hand-an-svg-to-the-app`
- **9.5 Draw directly in the RStudio Plots pane** — `index.html#ch9-9-5-draw-directly-in-the-rstudio-plots-pane`
- **9.5.1 Pass an R matrix to TileSig** — `index.html#ch9-9-5-1-pass-an-r-matrix-to-tilesig`
- **9.5.2 Memory after loading a large matrix in R** — `index.html#ch9-9-5-2-memory-after-loading-a-large-matrix-in-r`

## Chapter 10: Compare distributions and build summary panels

[Read the bundled chapter](chapters/chapter-10.md).

- **10.1 Read distributions on a common scale** — `index.html#ch10-10-1-read-distributions-on-a-common-scale`
- **10.1.1 Show shape, quantiles and the mean** — `index.html#ch10-10-1-1-show-shape-quantiles-and-the-mean`
- **10.1.2 Cluster samples and align an observation count** — `index.html#ch10-10-1-2-cluster-samples-and-align-an-observation-count`
- **10.1.3 Choose histogram counts, proportions or densities** — `index.html#ch10-10-1-3-choose-histogram-counts-proportions-or-densities`
- **10.1.4 Set the support, units and colours** — `index.html#ch10-10-1-4-set-the-support-units-and-colours`
- **10.1.5 Compare threshold exceedance rates** — `index.html#ch10-10-1-5-compare-threshold-exceedance-rates`
- **10.2 Build a multi-metric summary by shared identity** — `index.html#ch10-10-2-build-a-multi-metric-summary-by-shared-identity`
- **10.2.1 Keep time, volume and proportions legible** — `index.html#ch10-10-2-1-keep-time-volume-and-proportions-legible`
- **10.2.2 Align rows, groups and legend keys** — `index.html#ch10-10-2-2-align-rows-groups-and-legend-keys`
- **10.3 Two more views for common summary questions** — `index.html#ch10-10-3-two-more-views-for-common-summary-questions`
- **10.3.1 Show paired changes alongside observed levels** — `index.html#ch10-10-3-1-show-paired-changes-alongside-observed-levels`
- **10.3.2 Show the denominator behind a rate** — `index.html#ch10-10-3-2-show-the-denominator-behind-a-rate`
- **10.3.3 Further plot ideas** — `index.html#ch10-10-3-3-further-plot-ideas`
- **10.4 Show categories on a dot heatmap** — `index.html#ch10-10-4-show-categories-on-a-dot-heatmap`
- **10.4.1 Map columns from a long table** — `index.html#ch10-10-4-1-map-columns-from-a-long-table`
- **10.4.2 Read colour, area and shape separately** — `index.html#ch10-10-4-2-read-colour-area-and-shape-separately`

## Chapter 11: Add depth to a heatmap

[Read the bundled chapter](chapters/chapter-11.md).

- **11.1 Read values through colour and height** — `index.html#ch11-11-1-read-values-through-colour-and-height`
- **11.1.1 Compare the same matrix in two views** — `index.html#ch11-11-1-1-compare-the-same-matrix-in-two-views`
- **11.1.2 Choose the base behind the prisms** — `index.html#ch11-11-1-2-choose-the-base-behind-the-prisms`
- **11.1.3 Understand local normalization and clipping** — `index.html#ch11-11-1-3-understand-local-normalization-and-clipping`
- **11.2 Control prism geometry and physical size** — `index.html#ch11-11-2-control-prism-geometry-and-physical-size`
- **11.2.1 Allocate width, height and depth** — `index.html#ch11-11-2-1-allocate-width-height-and-depth`
- **11.2.2 Set a fixed projection angle** — `index.html#ch11-11-2-2-set-a-fixed-projection-angle`
- **11.2.3 Give the maximum front height in millimetres** — `index.html#ch11-11-2-3-give-the-maximum-front-height-in-millimetres`
- **11.2.4 Separate page resolution from body dimensions** — `index.html#ch11-11-2-4-separate-page-resolution-from-body-dimensions`
- **11.2.5 Keep titles and keys outside the cell footprints** — `index.html#ch11-11-2-5-keep-titles-and-keys-outside-the-cell-footprints`
- **11.3 Retain matrix structure and context** — `index.html#ch11-11-3-retain-matrix-structure-and-context`
- **11.3.1 Decide whether to show the clustering trees** — `index.html#ch11-11-3-1-decide-whether-to-show-the-clustering-trees`
- **11.3.2 Use named slices and unequal gaps** — `index.html#ch11-11-3-2-use-named-slices-and-unequal-gaps`
- **11.3.3 Add independent metadata on the margins** — `index.html#ch11-11-3-3-add-independent-metadata-on-the-margins`
- **11.3.4 Append a native drawing layer** — `index.html#ch11-11-3-4-append-a-native-drawing-layer`
- **11.3.5 Align a numeric companion along sensor rows** — `index.html#ch11-11-3-5-align-a-numeric-companion-along-sensor-rows`
- **11.3.6 Stack a flat and projected view along passes** — `index.html#ch11-11-3-6-stack-a-flat-and-projected-view-along-passes`
- **11.3.7 Copy, subset and rename a projected object** — `index.html#ch11-11-3-7-copy-subset-and-rename-a-projected-object`
- **11.4 Project a distribution matrix** — `index.html#ch11-11-4-project-a-distribution-matrix`
- **11.4.1 Distinguish smoothed density from binned frequency** — `index.html#ch11-11-4-1-distinguish-smoothed-density-from-binned-frequency`
- **11.4.2 Choose count, proportion or density** — `index.html#ch11-11-4-2-choose-count-proportion-or-density`
- **11.4.3 State edge membership for explicit bins** — `index.html#ch11-11-4-3-state-edge-membership-for-explicit-bins`
- **11.5 Draw custom prisms through the native primitives** — `index.html#ch11-11-5-draw-custom-prisms-through-the-native-primitives`
- **11.5.1 Use explicit front-face coordinates** — `index.html#ch11-11-5-1-use-explicit-front-face-coordinates`
- **11.5.2 Place prisms from ordinary cell callbacks** — `index.html#ch11-11-5-2-place-prisms-from-ordinary-cell-callbacks`
- **11.6 Assemble a small ordered application** — `index.html#ch11-11-6-assemble-a-small-ordered-application`
- **11.6.1 Preserve a time-like axis and selected labels** — `index.html#ch11-11-6-1-preserve-a-time-like-axis-and-selected-labels`
- **11.6.2 Check input and scene budgets** — `index.html#ch11-11-6-2-check-input-and-scene-budgets`
- **11.7 Export and inspect the callable contracts** — `index.html#ch11-11-7-export-and-inspect-the-callable-contracts`

## Chapter 12: Map signals along chromosomes

[Read the bundled chapter](chapters/chapter-12.md).

- **12.1 Define the coordinate axis** — `index.html#ch12-12-1-define-the-coordinate-axis`
- **12.1.1 Tile a named assembly** — `index.html#ch12-12-1-1-tile-a-named-assembly`
- **12.1.2 Convert coordinates explicitly** — `index.html#ch12-12-1-2-convert-coordinates-explicitly`
- **12.2 Measure signal and coverage separately** — `index.html#ch12-12-2-measure-signal-and-coverage-separately`
- **12.2.1 Choose a numeric overlap summary** — `index.html#ch12-12-2-1-choose-a-numeric-overlap-summary`
- **12.2.2 Keep missing windows distinct from zero** — `index.html#ch12-12-2-2-keep-missing-windows-distinct-from-zero`
- **12.2.3 Discrete states and overlap flags** — `index.html#ch12-12-2-3-discrete-states-and-overlap-flags`
- **12.3 Align tracks on the same genome** — `index.html#ch12-12-3-align-tracks-on-the-same-genome`
- **12.3.1 Stack measurements, segment states and annotations** — `index.html#ch12-12-3-1-stack-measurements-segment-states-and-annotations`
- **12.3.2 Match landmarks and choose an orientation** — `index.html#ch12-12-3-2-match-landmarks-and-choose-an-orientation`
- **12.3.3 Align accessibility and CpG methylation** — `index.html#ch12-12-3-3-align-accessibility-and-cpg-methylation`
- **12.4 Zoom and compare** — `index.html#ch12-12-4-zoom-and-compare`
- **12.4.1 See strand-specific signal in one locus** — `index.html#ch12-12-4-1-see-strand-specific-signal-in-one-locus`
- **12.4.2 Require coverage before showing a difference** — `index.html#ch12-12-4-2-require-coverage-before-showing-a-difference`
- **12.5 Input and output checklist** — `index.html#ch12-12-5-input-and-output-checklist`

## Chapter 13: Build complete analytical figures

[Read the bundled chapter](chapters/chapter-13.md).

- **13.1 Read expression timing in context** — `index.html#ch13-13-1-read-expression-timing-in-context`
- **13.1.1 Pair relative patterns with observed levels** — `index.html#ch13-13-1-1-pair-relative-patterns-with-observed-levels`
- **13.1.2 Align feature categories and lengths** — `index.html#ch13-13-1-2-align-feature-categories-and-lengths`
- **13.2 Follow incidents over time** — `index.html#ch13-13-2-follow-incidents-over-time`
- **13.2.1 Keep the time axis chronological** — `index.html#ch13-13-2-1-keep-the-time-axis-chronological`
- **13.2.2 Read totals on both margins** — `index.html#ch13-13-2-2-read-totals-on-both-margins`
- **13.3 Link single-cell detail to group summaries** — `index.html#ch13-13-3-link-single-cell-detail-to-group-summaries`
- **13.3.1 Retain variation within known groups** — `index.html#ch13-13-3-1-retain-variation-within-known-groups`
- **13.3.2 Encode mean and detection separately** — `index.html#ch13-13-3-2-encode-mean-and-detection-separately`
- **13.4 Align methylation with another assay** — `index.html#ch13-13-4-align-methylation-with-another-assay`
- **13.4.1 Preserve paired sample identities** — `index.html#ch13-13-4-1-preserve-paired-sample-identities`
- **13.4.2 Add a descriptive association panel** — `index.html#ch13-13-4-2-add-a-descriptive-association-panel`
- **13.5 Read methylation profiles around an anchor** — `index.html#ch13-13-5-read-methylation-profiles-around-an-anchor`
- **13.5.1 Use an explicit anchor and signed offsets** — `index.html#ch13-13-5-1-use-an-explicit-anchor-and-signed-offsets`
- **13.5.2 Include the amount of supporting data** — `index.html#ch13-13-5-2-include-the-amount-of-supporting-data`
- **13.6 Compare paired trials and their distributions** — `index.html#ch13-13-6-compare-paired-trials-and-their-distributions`
- **13.6.1 Keep changes paired by trial** — `index.html#ch13-13-6-1-keep-changes-paired-by-trial`
- **13.6.2 Put two boxplots beside each row** — `index.html#ch13-13-6-2-put-two-boxplots-beside-each-row`
- **13.7 Three additional applications** — `index.html#ch13-13-7-three-additional-applications`
- **13.7.1 Draw a signed correlation triangle** — `index.html#ch13-13-7-1-draw-a-signed-correlation-triangle`
- **13.7.2 Read classification errors with their denominators** — `index.html#ch13-13-7-2-read-classification-errors-with-their-denominators`
- **13.7.3 Align overlapping events with a measured signal** — `index.html#ch13-13-7-3-align-overlapping-events-with-a-measured-signal`

## Chapter 14: Keep heatmap comparisons consistent

[Read the bundled chapter](chapters/chapter-14.md).

- **14.1 Fix the physical size of each cell** — `index.html#ch14-14-1-fix-the-physical-size-of-each-cell`
- **14.1.1 Size the body from the displayed matrix** — `index.html#ch14-14-1-1-size-the-body-from-the-displayed-matrix`
- **14.1.2 Check the geometry at export** — `index.html#ch14-14-1-2-check-the-geometry-at-export`
- **14.2 Carry a reference order to another measurement** — `index.html#ch14-14-2-carry-a-reference-order-to-another-measurement`
- **14.2.1 Save the baseline order as IDs** — `index.html#ch14-14-2-1-save-the-baseline-order-as-ids`
- **14.2.2 Match the follow-up on both axes** — `index.html#ch14-14-2-2-match-the-follow-up-on-both-axes`
- **14.3 Make exceptions visible on a fixed scale** — `index.html#ch14-14-3-make-exceptions-visible-on-a-fixed-scale`
- **14.3.1 Label readings beyond the colour limits** — `index.html#ch14-14-3-1-label-readings-beyond-the-colour-limits`
- **14.3.2 Draw missing cells as an explicit state** — `index.html#ch14-14-3-2-draw-missing-cells-as-an-explicit-state`
- **14.4 Export a figure with its settings and order** — `index.html#ch14-14-4-export-a-figure-with-its-settings-and-order`
- **14.4.1 Choose how much to include** — `index.html#ch14-14-4-1-choose-how-much-to-include`
- **14.4.2 Verify the files and read the displayed order** — `index.html#ch14-14-4-2-verify-the-files-and-read-the-displayed-order`

## Chapter 15: Signal-profile heatmaps

[Read the bundled chapter](chapters/chapter-15.md).

- **15.1 One signal and a pooled mean profile** — `index.html#16_signal_single`
- **15.1.1 Read the figure** — `index.html#ch15-1-read`
- **15.1.2 Run the example** — `index.html#ch15-1-run`
- **15.2 Known groups across three aligned signals** — `index.html#16_signal_groups`
- **15.2.1 Read the figure** — `index.html#ch15-2-read`
- **15.2.2 Run the example** — `index.html#ch15-2-run`
- **15.3 Wide parent matrix and an exact centre crop** — `index.html#16_signal_windows`
- **15.3.1 Read the figure** — `index.html#ch15-3-read`
- **15.3.2 Run the example** — `index.html#ch15-3-run`
- **15.4 K-means groups from region-level signal means** — `index.html#16_signal_kmeans`
- **15.4.1 Read the figure** — `index.html#ch15-4-read`
- **15.4.2 Run the example** — `index.html#ch15-4-run`
- **15.5 Separate and shared scales from one preparation** — `index.html#16_signal_scales`
- **15.5.1 Read the figure** — `index.html#ch15-5-read`
- **15.5.2 Run the example** — `index.html#ch15-5-run`
- **15.6 Trace where a paired signal moves** — `index.html#16_signal_paired_change`
- **15.6.1 Read the figure** — `index.html#ch15-6-read`
- **15.6.2 Run the example** — `index.html#ch15-6-run`
- **15.7 Orient opposing signals to the same direction** — `index.html#16_signal_direction`
- **15.7.1 Read the figure** — `index.html#ch15-7-read`
- **15.7.2 Run the example** — `index.html#ch15-7-run`
- **15.8 Reveal the main pulse and its echo by sorting the rows** — `index.html#16_signal_peak_order`
- **15.8.1 Read the figure** — `index.html#ch15-8-read`
- **15.8.2 Run the example** — `index.html#ch15-8-run`

## Chapter 16: Development environments

[Read the bundled chapter](chapters/chapter-16.md).

- **16.1 PyCharm** — `index.html#development-16-1`
- **16.2 RStudio** — `index.html#development-16-2`
- **16.2.1 Seurat: PBMC 3K tutorial data** — `index.html#development-16-2-1`
- **16.2.2 Set up RStudio and run the complete example** — `index.html#development-16-2-2`
- **16.2.3 Full R code** — `index.html#development-16-2-3`
- **16.2.4 Read the large split heatmap and marker panel** — `index.html#development-16-2-4`
- **16.2.5 Use your own Seurat object** — `index.html#development-16-2-5`
- **16.2.6 Bulk RNA-seq: an FPKM data.frame with six sample groups** — `index.html#development-16-2-6`
- **16.2.7 Set up and run the bulk example in RStudio** — `index.html#development-16-2-7`
- **16.2.8 Full R code for the bulk data.frame example** — `index.html#development-16-2-8`
- **16.2.9 Read the 10,000-gene bulk heatmap** — `index.html#development-16-2-9`
- **16.2.10 Use expression and annotations already loaded in R** — `index.html#development-16-2-10`
- **16.3 Jupyter notebook** — `index.html#development-16-3`
- **16.4 Compare the same 10,000 × 10,000 PNG export** — `index.html#development-16-4`

# Intermediate evidence schema

`index.json` version 2 is an extraction artifact. Translate its relevant evidence into the actual task's requested schema; never overwrite an evaluator contract with this schema. Version 1 fields remain, with additional explicit structure and provenance fields.

- `source`, `source_sha256`: actual input filename and bytes hash.
- `status`: `extracted` means text extraction completed without a recognized unresolved condition; `partial` means truncation, OCR uncertainty or a page-level limitation; `failed` means the input could not be opened/processed. It is not a scientific correctness grade.
- `warnings`: specific failures and limits. OCR output always needs verification. Pages with little text are not automatically called blank.
- `page_count`, `processed_pages`: total and completed page count.
- `pages[]`: physical `page` (1-based), dimensions, `method`, `column_cuts` (zero, one or two cuts), backward-compatible `gutter_x` for one cut, `lines`, `tables`, `images`, `glyphs`, and `warnings`. `source_word_count` and `indexed_word_count` permit checking retention of extracted words, not completeness of the PDF's scientific content.
- `lines[]`: page-local id, extracted text, bbox, role candidate, source words and `order`. Body lines also have `column`/`band`, `formatted_text` and geometric script `spans`. Reading-order correction reorders source words; spatial joining can attach adjacent super/subscript fragments. Raw source word strings remain unchanged in `words`. Table and rotated text are retained as separately labelled index lines after prose, not claimed to form one unified page-wide reading order.
- `tables[]`: table bbox, raw row-major cell matrix and `cells[]` with row/column/bbox/text plus geometry-derived `rowspan`/`colspan`. Null covered positions remain null and have null spans. Physical cells have `grid_x`/`grid_y` boundary indices and escaped HTML. Row/column indices are 0-based. No inferred cross-page or borderless table spans.
- `glyphs[]`: source characters, font, size and bounds for checking scientific symbols. No inferred LaTeX.
- `images[]`: raster image bounds when detectable, not inferred figure semantics.

`summary.json` is the small first-read inventory: extraction status, limits, per-page counts/warnings and section candidates. `structure.json` holds candidate sections with `parent_id`, level, source page/line/bbox, and paragraphs with `section_id`, `line_ids`, text and bbox. Paragraphs do not join across pages or columns automatically. These are geometry/numbering candidates; verify them before populating the case's final structural fields.

`reading.md` retains line IDs without repeating all coordinates, excludes repeated margins/table duplicates from prose, and lists rotated fragments separately. Per-table `pN-tM.html` contains actual extracted text and merged-cell spans. `inspect_evidence.py` reads the raw index and returns bounded exact-text matches plus source coordinates and optional tables; `truncated` indicates incomplete search output.

Coordinates are `[x0, top, x1, bottom]` with origin at the physical page's top left. PDF printed labels can differ from the physical page number; report both only after identifying the printed label. Cropped/rotated pages and OCR retain pdfplumber's displayed page coordinate system and must be checked against previews.

The script preserves the raw source in the original file and hashes it; it never mutates the PDF. It records encryption/corruption errors, missing dependencies, rendering failures, OCR failures and budget limits without producing guessed content. Exit 0 means an index was produced (possibly partial); exit 2 means extraction failed. Inspect `status` in either case.

Scientific boundaries: column/section/paragraph detection is heuristic; unusual fonts, multi-line titles and more than three columns are unproven. Repeated margin classification requires multiple pages. Borderless/rotated/cross-page tables are manual review cases, raster regions omit vector-only drawings, and hidden OCR layers can contain incorrect text. No formula-recognition model or OCR engine is bundled. An apparently nonempty text layer is not proof the visual page was read correctly. `--pages` preserves physical source numbers and always marks incomplete document scope as partial.

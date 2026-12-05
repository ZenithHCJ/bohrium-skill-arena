---
name: paper-evidence-parser
description: Parses scientific PDFs into traceable text, section and paragraph candidates, merged-cell tables and page coordinates, then answers questions about that material with a page and region for every key result. Use when a research answer must be grounded in an actual PDF, including two/three-column layouts, wide tables, superscripts, rotated margins or uncertain scans. Do not use when no document is supplied, or to invent a symbol, number or page the page does not show; an unreadable region is reported as unreadable, not guessed.
---

# Scientific PDF evidence extraction

Use the actual input PDF as the source of truth. This skill builds a searchable evidence index, not a prepared answer. Its primary capabilities are column-aware reading order, ruling-line table spans, geometric superscript/subscript candidates and source-linked section/paragraph candidates. These are extraction aids; scientific meaning and irregular layouts still need visual review.

## Establish the task

Read the supplied task and output contract before running anything. In the competition environment read `/input/case.json`, the actual `task.md`, and `environment/resources.yaml` where provided. Resolve the material paths from those files, not from topic labels. Preserve the original `case_id` and every required output field. The extractor's intermediate JSON is NOT a replacement for the case's result contract.

Work in `/app/work` and put actual deliverables in `/app/output` in the evaluation environment. Elsewhere use the user's output directory. Locate this skill relative to its installation directory (the platform uses `/skills/weekly-skill`); do not depend on the development computer's paths.

## Extract and inspect

1. Check available Python tools first. The tested dependencies are in `requirements.txt`; reuse compatible installed tools. If dependencies are absent and installation is permitted, run `python -m pip install -r <skill>/requirements.txt`. If offline, use available PDF text/render tools and keep the same evidence/uncertainty discipline rather than failing silently.
2. Run `python <skill>/scripts/parse_pdf.py INPUT.pdf --out OUTPUT/evidence --ocr --preview-pages 1`. If the task requests a known physical page range, add `--pages 2,4-6`; omitted pages are explicitly outside extraction scope. Do not narrow a full-document task to a few pages and claim completeness. OCR is attempted only for near-empty text pages and only if Tesseract is installed. Use `--ocr-lang eng+chi_sim` only when both language packs are available. Without OCR, unreadable pages remain unresolved.
3. Read `summary.json` FIRST for status, processed pages, section candidates and warnings, then `structure.json` for source-linked paragraphs. Do not dump the full `index.json` into the context: it retains verbose raw glyph/word evidence. Locate requested evidence with `python <skill>/scripts/inspect_evidence.py OUTPUT/evidence/index.json --search "requested term" --limit 12` or `--page 2 --tables`. A truncated search is explicitly marked; narrow the query or inspect the actual file rather than treating the first hits as exhaustive.
4. Use `reading.md` for source-order reading. Each line/table has a stable page-local ID and a physical PDF page; the index preserves top-left-origin PDF-point bounding boxes and source words. `source_sha256` identifies the input. `structure.json` carries section parent candidates and paragraph-to-line links. Font size and numbering are heuristics: verify titles, author blocks, footnotes and unusual section styles before making them final fields. Rotated text is retained separately so a vertical sidebar cannot bridge unrelated body lines.
5. Render relevant pages with `--preview-pages 2,5` (comma-separated physical PDF pages). Inspect the original page around a requested answer, spanning heading, table, formula, figure or suspected reading-order error. The detector supports ordinary two/three-column bands, including full-width separators; irregular sidebars, disconnected blocks and changing column widths need region-by-region inspection. Recover errors from source coordinates and record corrections. Avoid joining a line-end hyphen without checking the original word.
6. Ruling-line tables retain raw matrices/null placeholders, per-cell boxes, `rowspan`/`colspan`, grid coordinates and an actual HTML file per table. Null placeholders are not missing numerical observations: inspect the spanning cell. Table text remains in the raw index but is excluded from prose duplication. Borderless/image tables and cross-page continuation are manual-review cases; merge only when headers, units, identity and alignment match. Preserve captions, notes, units, significant digits and missing-value notation. Raster image boxes do not imply scientific understanding; vector figures may need direct visual inspection.
7. The line `formatted_text` can mark geometric `<sup>`/`<sub>` candidates while `spans` and raw glyphs preserve the source evidence. These are NOT semantic LaTeX formula recognition. Verify exponents, minus signs, inequalities and Greek letters against the page. Use a source crop plus uncertainty when transcription is not defensible. Retain source glyph text when correcting spacing or reading order; do not change a number merely to make it plausible.

## Answer using evidence

For each requested result, include a short supporting source excerpt and its page/region (or table/cell). Separate source facts, calculations and interpretation. Keep original and translated text distinguishable. An absent report is `not_reported`, an unreadable source is `unreadable`, and conflicting sources are `conflict`; none is numeric zero. If a requested field is outside the material, report that boundary instead of inventing a value.

Save an early partial deliverable, then improve it. In the competition runtime the total budget is 900 seconds and 64 model calls; prioritize relevant source pages rather than OCRing an entire large document. The extractor defaults to at most 80 pages and a 120-second soft processing budget; increase only when the case requires it. Both truncation and OCR uncertainty make the extraction status partial. A successful extraction still requires checking the task-specific output before declaring the task complete.

Write the case-required `result.json` with its original fields and `case_id`, honest status, evidence sources, uncertainty and change records. Validate JSON parsing and resolve all cited artifacts. Read the saved answer against the input contract. If asked for an editable Office artifact, generate the editable file and actual rendered previews with available tools. Do not claim previews, execution, benchmark uplift or formal scores that were not produced.

Before finishing, map every requested field to an actual result, evidence locator and confidence boundary. A paragraph index alone is not a complete answer when the case asks for title/authors, section hierarchy, tables or equation locations. Conversely, do not invent semantic formulas or metadata merely to fill the requested field. If an output is partial, specify the missing pages/regions and what an operator should inspect next.

## Focused validation and delivery

Treat the extractor as an evidence index, not an answer. Read `summary.json` first for status, processed pages and warnings; use `structure.json` for section/paragraph candidates and `reading.md` for source order. Repeated page-margin text is tagged `repeated_margin_candidate` and excluded from prose assembly, so it must not be quoted as body text. Ruling-line tables keep raw matrices, null placeholders and `rowspan`/`colspan`; a null is not a missing observation until the spanning cell is inspected. Geometric `<sup>`/`<sub>` markers are candidates, not LaTeX. Borderless tables, cross-page continuation and irregular sidebars stay manual-review items, and any OCR or page-limit truncation makes the run `partial`.

## Minimal example (illustrative only)

Input: a local two-column research PDF, plus the request “extract the method and report where it appears.”

```text
python scripts/parse_pdf.py paper.pdf --out work/evidence --preview-pages 1
```

The script writes `summary.json`, `structure.json`, `index.json`, `reading.md`, per-table HTML when detected, and a real `page-1.png` if rendering succeeds. An illustrative evidence locator is `{"page": 1, "id": "p1-l4", "bbox": [40, 120, 280, 132]}`; it is not a result for any formal case. Read the actual line and page before answering. For a bounded follow-up: `python scripts/inspect_evidence.py work/evidence/index.json --page 1 --search "method" --limit 10`.

Dependencies and limits: Python 3.10+, pdfplumber for text/layout, PDFium for previews, optional Tesseract executable/language packs for scans. No external API, model Key or author-specific file is required. See `references/output-schema.md` for the intermediate schema and failure interpretation.

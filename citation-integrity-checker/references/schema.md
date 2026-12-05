# Intermediate evidence schema (not the final case contract)

`corpus.json`: `{"sources":[{"source_id":"paper-A","sha256":"actual file digest","metadata":{"title":"as supplied","doi":null},"blocks":[{"paragraph_id":"sec2-p3","section":"Methods","text":"Exact original text.","locator_kind":"original_jats_paragraph"}]}]}`.
Source IDs must be unique and blocks unique within a source. `page` is optional and only an actual physical PDF page may populate it. Retain metadata separately per paper. Preserve original manifests, versions and licensing information; missing DOI/author/year stays missing. Quotation matching cannot validate a miscopied corpus, so inspect the corpus against the actual input first.

An evidence reference is `{"source_id":"paper-A","paragraph_id":"sec2-p3","quote":"Exact original text."}`. Use the shortest sufficient excerpt without dropping a qualification. Add actual page/bbox only when supplied or extracted from an actual PDF. Quote presence is a structural check; the Agent must verify entailment, direction, scope, conditions and attribution.

A claim record has `id`, `text`, `status` (`supported`, `inference`, `conflict`, `not_reported`, `unreadable`, `not_applicable`) and `evidence` (list of references). Supported, inferred and conflicting claims require evidence. For inference explain the reasoning; for conflict retain both sides; for absent information explain which source scope was searched. IDs are stable within a run, never recycled to mean different claims.

For UTF-8 plain text only, `python scripts/evidence.py index-text paper.txt --source-id paper-A --out corpus.json` splits blank-line paragraphs into explicitly generated locators; this is not an official JATS adapter. For structured material map original fields directly. `python scripts/evidence.py audit corpus.json records.json --out evidence-audit.json` accepts a list or an object with `records`, and returns exit 1 for structural defects. It cannot certify scientific truth.

`citations.json` has `manuscript` (symbolic markers), `references` (list with unique `id`, `title`, `authors`, `year`, optional `doi`, `version`, `verification`), optional `confirmed_aliases` (`old_id:canonical_id`) and `merge_reasons` (`old_id:reason`). Verification must describe an actual lookup or source comparison, not “verified” by assumption. Alias chains/cycles are rejected; use a direct canonical map after review.

Illustrative manuscript: “A result [@b] was compared with another [@a; @b].” With records a/b this becomes “A result [1] was compared with another [2, 1].” Number map is b→1, a→2 and the bibliography order is b,a. Retain the complete original reference records for final style rendering.

Optional `citation_sites` bypasses symbolic-marker detection. Illustrative source `Study [8].` has a site `{"start":6,"end":9,"original":"[8]","reference_ids":["paper-B"]}`. All sites must be explicit, exact, ordered, non-overlapping and mapped to known references. Missing sites are not automatically discovered. Numeric scientific intervals outside these sites are left unchanged.

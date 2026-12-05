# Intermediate evidence schema (not the final case contract)

`corpus.json`: `{"sources":[{"source_id":"paper-A","sha256":"actual file digest","metadata":{"title":"as supplied","doi":null},"blocks":[{"paragraph_id":"sec2-p3","section":"Methods","text":"Exact original text.","locator_kind":"original_jats_paragraph"}]}]}`.
Source IDs must be unique and blocks unique within a source. `page` is optional and only an actual physical PDF page may populate it. Retain metadata separately per paper. Preserve original manifests, versions and licensing information; missing DOI/author/year stays missing. Quotation matching cannot validate a miscopied corpus, so inspect the corpus against the actual input first.

An evidence reference is `{"source_id":"paper-A","paragraph_id":"sec2-p3","quote":"Exact original text."}`. Use the shortest sufficient excerpt without dropping a qualification. Add actual page/bbox only when supplied or extracted from an actual PDF. Quote presence is a structural check; the Agent must verify entailment, direction, scope, conditions and attribution.

A claim record has `id`, `text`, `status` (`supported`, `inference`, `conflict`, `not_reported`, `unreadable`, `not_applicable`) and `evidence` (list of references). Supported, inferred and conflicting claims require evidence. For inference explain the reasoning; for conflict retain both sides; for absent information explain which source scope was searched. IDs are stable within a run, never recycled to mean different claims.

For UTF-8 plain text only, `python scripts/evidence.py index-text paper.txt --source-id paper-A --out corpus.json` splits blank-line paragraphs into explicitly generated locators; this is not an official JATS adapter. For structured material map original fields directly. `python scripts/evidence.py audit corpus.json records.json --out evidence-audit.json` accepts a list or an object with `records`, and returns exit 1 for structural defects. It cannot certify scientific truth.

`draft-map.json` has common claim `records` plus `role` (`background`, `related_work`, `gap`, `contribution`). Related-work records add `comparison_group`; gaps add `derived_from` (IDs of supporting records); contributions add `own_work_evidence` (evidence references to actual own-work materials). Keep the finished prose as an editable separate artifact and map its sentences to these records.

Illustrative gap: two supplied studies report only simulated data. A defensible scope is “The supplied studies do not establish performance on the intended real-data setting,” with both source anchors. “No one has studied real data” is not supported. Run the audit command after preparing all four roles; empty or evidence-free prose is not a complete result.

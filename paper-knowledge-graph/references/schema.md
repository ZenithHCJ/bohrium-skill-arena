# Intermediate evidence schema (not the final case contract)

`corpus.json`: `{"sources":[{"source_id":"paper-A","sha256":"actual file digest","metadata":{"title":"as supplied","doi":null},"blocks":[{"paragraph_id":"sec2-p3","section":"Methods","text":"Exact original text.","locator_kind":"original_jats_paragraph"}]}]}`.
Source IDs must be unique and blocks unique within a source. `page` is optional and only an actual physical PDF page may populate it. Retain metadata separately per paper. Preserve original manifests, versions and licensing information; missing DOI/author/year stays missing. Quotation matching cannot validate a miscopied corpus, so inspect the corpus against the actual input first.

An evidence reference is `{"source_id":"paper-A","paragraph_id":"sec2-p3","quote":"Exact original text."}`. Use the shortest sufficient excerpt without dropping a qualification. Add actual page/bbox only when supplied or extracted from an actual PDF. Quote presence is a structural check; the Agent must verify entailment, direction, scope, conditions and attribution.

A claim record has `id`, `text`, `status` (`supported`, `inference`, `conflict`, `not_reported`, `unreadable`, `not_applicable`) and `evidence` (list of references). Supported, inferred and conflicting claims require evidence. For inference explain the reasoning; for conflict retain both sides; for absent information explain which source scope was searched. IDs are stable within a run, never recycled to mean different claims.

For UTF-8 plain text only, `python scripts/evidence.py index-text paper.txt --source-id paper-A --out corpus.json` splits blank-line paragraphs into explicitly generated locators; this is not an official JATS adapter. For structured material map original fields directly. `python scripts/evidence.py audit corpus.json records.json --out evidence-audit.json` accepts a list or an object with `records`, and returns exit 1 for structural defects. It cannot certify scientific truth.

`graph.json`: `nodes` have `id`, `label`, `type`, `evidence`; `edges` have `id`, `subject` (node ID), `predicate`, `object` (node ID), `conditions`, `evidence`, `confidence_basis`. Use the relation vocabulary in `knowledge.py` or supply `relation_definitions`. Optional aliases belong in nodes; do not use aliases as implicit new IDs.

`alignment_decisions` entries record candidate IDs, `decision` (`merge` or `keep_separate`), `reason`, and evidence. Retain discarded IDs in an explicit redirect/history map if merging an incremental graph. `queries` must contain at least 3 actual executable specifications, each with `id` and at least one filter from `source_id`, `predicate`, `node_id`. Multiple filters are ANDed. Query output includes matching nodes/edges and their original evidence.

Illustrative queries: `{"id":"q1","source_id":"paper-A"}`, `{"id":"q2","node_id":"method-X"}`, `{"id":"q3","predicate":"compares_with"}`. These are query forms, not claimed results. Same term “model” in two papers does not justify merging two trained instances.

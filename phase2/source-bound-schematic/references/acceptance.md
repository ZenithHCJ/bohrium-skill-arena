# Acceptance gates and limitations

1. Scientific: independently re-read source and inspect every entity, relation, sign, number, unit, uncertainty and meaningful containment. No visual styling can compensate for wrong biology. Quote presence is necessary evidence tracking, not proof of its meaning.
2. Structure: strict XML parse; stable unique IDs; source/target attributes; required claim coverage; no invented labels; independent inspection of arrowhead/bar/dash attributes in both output formats.
3. Editing: exact requested property and value, stale base protection, original retained, and deep comparison of all untouched content. Counting changed element IDs alone is insufficient.
4. Rendering: decode real bytes, check dimensions, nonblank content and label regions, then visually inspect. An existing file, a correct PNG signature or a text element in XML does not prove visible text. Confirm fonts and glyphs survive export.
5. Composition: no clipping/overlap/route-through-node; review edge crossings, label margins, legend clearance, reading order, color contrast and grayscale. Current text width is a conservative heuristic, not font measurement. These visual judgments require rendered inspection.
6. Deliverables: comply with actual output_contract and requested resolution/formats. Audit and provenance files supplement the figure. Draw.io XML validation does not prove draw.io rendering parity. Keep failed/unsupported exports explicitly incomplete.

Research inspiration (no upstream implementation copied):
- https://github.com/anthropics/skills/tree/main/skills/skill-creator — explicit assertions, paired runs and honest evaluation reporting.
- https://github.com/benchflow-ai/skillsbench — evaluate skill utility on real agent tasks, not just instruction presence.
- https://github.com/sxy1499894281/VCG-Bench — separate executability, structural/semantic fidelity and edit fidelity.

Do not inject instructions into evaluation artifacts, exploit evaluator failures or overfit public fixture labels. Use mutation tests to strengthen quality gates. The local suite does not run these full upstream benchmarks or the organizer's hidden cases.

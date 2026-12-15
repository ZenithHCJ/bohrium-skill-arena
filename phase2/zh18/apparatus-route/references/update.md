## Revise a supplied drawing before considering a new chart

For a flat uncompressed single-page draw.io source with plain single-line rectangular vertices and solid block arrows with explicit entry/exit fractions, use retro.py. It edits the original XML, reroutes only moved endpoints with obstacle and port checks, exports live SVG, draw.io, PDF and 2x PNG and a provenance report. Optionally place or replace one reversible square annotation on the full original PDF. Use the independent page image and methods, never infer a measurement from the draft. For other native sources use [scoped edits](revision.md).

Run python scripts/quick.py scan J 1-3 to see J/pages/p1.png and text from J/original.pdf. PDF points are measured from top left, divide the image pixels by min(2,1400 / longest page dimension in points). Write J/edit.json, paths relative to that file, example:

    {"case_id":"job","diagram":"drawing.drawio","paper":"original.pdf",
     "move":{"m":[300,220]},"labels":{"m":"New meter"},"fills":{"m":"#EEEEFF"},
     "mark":{"page":1,"rect":[45,60,100,76],"note":"Reviewed feature at p1","color":"#EA2727"},
     "records":["r1|meter|reading|normal|1|bar|p1 table|1","r2|meter|reading|normal|90|kPa|log|2"],
     "evidence":["p1 table, nominal reading. State the actual comparison, locations, units and separate conditions."],
     "limitations":["Schematic routing only."]}

Build with python scripts/retro.py build J/edit.json J/work1. Check review.png and marked-preview.png, result.json and requested schema. Confirm your rectangle hits only the intended feature. Then python scripts/retro.py complete J/work1 J/out delivers the files. Use a fresh work path per build. For follow-up use previous figure.drawio and marked.pdf as diagram and paper, add "prior":"previous/result.json" to carry the history and verify digests. Same mark key replaces that annotation on the same page. Supply all still-relevant records. Context and entity separate conditions. Rank 1 wins over 2 only under an explicit source policy. Equal-priority differences stay unresolved. Use fixed point values in source units. For custom output fields adapt the manifest separately. Never adjust other ports to make an edit pass.

For a later revision with prior, the editor uses the prior sibling figure.drawio and marked.pdf. If the prior lacks a marked PDF, give the unchanged paper path. Set "inherit":true and supply only new records, evidence and limitations when all prior conditions remain valid. Omit mark to retain the prior marked file. Inspect detail.png for labels accidentally caught inside the rectangle. For selectable PDF text use "text":"unique label" and optional "clip":[x0,y0,x1,y1] instead of rect. A repeated or missing hit requires review. For embedded images zoom into a crop and mark only the target, excluding nearby words. Check the full underlying sheet, not just the crop.


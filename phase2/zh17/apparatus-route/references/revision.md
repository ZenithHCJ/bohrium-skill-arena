**Load When Editing** · 仅当修改已有 SVG / draw.io / PPTX 原件时读。

# Small revisions to existing artwork

Read the original SVG or uncompressed draw.io XML and choose the smallest stable ID containing each requested edit. Review the instruction and the neighboring objects before writing a plan. Keep a copy of the original. Use one input per format. Compute SHA256 from the original bytes with hashlib.sha256(Path(path).read_bytes()).hexdigest().

Example plan.json for a single supplied SVG:

    {
      "request": "Change the display name in panel A only",
      "files": [
        {"source":"old.svg","sha256":"replace with original digest",
         "edits":[["label-17",">Old<",">New<"]]}
      ]
    }

Run `python scripts/revision.py apply plan.json fresh-directory`. Paths in the plan are relative to that file. For a second format add an entry with its own hash and exact serialized fragments, for example the draw.io value attribute. A color edit should name the specific fill attribute or style fragment. Use XML escaping. The tool applies exact changes inside the selected IDs and compares object order, parents and connection endpoints. It preserves bytes outside those fragments. Read changes.json before using any output. For one file, unrelated edits can succeed independently. For multiple formats, all edits stay together by default. To allow separate changes in both formats, put a groups list alongside edits in each file record, e.g. ["title","caption"]. All fragments of a group must succeed in every format. Use the same ID for interdependent edits. Unresolved groups yield draft.* with status partial, or only the log if blocked. A changed original is never used. Set strict to true at the top level to stop at the first error. Never deliver staging files.

For a requested reroute, update the original native connectors and inspect both endpoints separately. For a raster original, retain the image and use an editable overlay or a disclosed reconstruction as appropriate. A new drawing from scratch cannot stand in for a requested local edit.

Render both SVGs with the same fonts, viewport and renderer. If Inkscape is available, use `inkscape figure.svg --export-type=pdf --export-filename=figure.pdf` and `inkscape figure.svg --export-width=1600 --export-filename=figure.png` with the requested width. Inspect both exports. If the renderer is unavailable, use another compatible installed renderer and disclose the difference.

Before comparing, choose a small pixel rectangle per requested visible edit using the original layout and expected new extent. Store them in boxes.json as a list of [left, top, right, bottom] with right and bottom excluded. Run `python scripts/revision.py compare old.png new.png boxes.json`. Save the JSON output with the review record. Each box should contain a change and all other pixels should match. A global render difference calls for checking fonts and settings. Inspect changed areas for clipping or altered meanings. A matching pixel region alone does not prove the new text is correct.


## Multi-round updates
**Load When Mode** · 仅多轮更新与版本对齐读。

## Revise a supplied drawing before considering a new chart

For a flat uncompressed single-page draw.io source with plain single-line rectangular vertices and solid block arrows with explicit entry/exit fractions, use retro.py. It edits the original XML, reroutes only moved endpoints with obstacle and port checks, exports live SVG, draw.io, PDF and 2x PNG and a provenance report. Optionally place or replace one reversible square annotation on the full original PDF. Use the independent page image and methods, never infer a measurement from the draft. For other native sources use the scoped edits above.

Run python scripts/quick.py scan J 1-3 to see J/pages/p1.png and text from J/original.pdf. PDF points are measured from top left, divide the image pixels by min(2,1400 / longest page dimension in points). Write J/edit.json, paths relative to that file, example:

    {"case_id":"job","diagram":"drawing.drawio","paper":"original.pdf",
     "move":{"m":[300,220]},"labels":{"m":"New meter"},"fills":{"m":"#EEEEFF"},
     "mark":{"page":1,"rect":[45,60,100,76],"note":"Reviewed feature at p1","color":"#EA2727"},
     "records":["r1|meter|reading|normal|1|bar|p1 table|1","r2|meter|reading|normal|90|kPa|log|2"],
     "evidence":["p1 table, nominal reading. State the actual comparison, locations, units and separate conditions."],
     "limitations":["Schematic routing only."]}

Build with python scripts/retro.py build J/edit.json J/work1. Check review.png and marked-preview.png, result.json and requested schema. Confirm your rectangle hits only the intended feature. Then python scripts/retro.py complete J/work1 J/out delivers the files. Use a fresh work path per build. For follow-up use previous figure.drawio and marked.pdf as diagram and paper, add "prior":"previous/result.json" to carry the history and verify digests. Same mark key replaces that annotation on the same page. Supply all still-relevant records. Context and entity separate conditions. Rank 1 wins over 2 only under an explicit source policy. Equal-priority differences stay unresolved. Use fixed point values in source units. For custom output fields adapt the manifest separately. Never adjust other ports to make an edit pass.

For a later revision with prior, the editor uses the prior sibling figure.drawio and marked.pdf. If the prior lacks a marked PDF, give the unchanged paper path. Set "inherit":true and supply only new records, evidence and limitations when all prior conditions remain valid. Omit mark to retain the prior marked file. Inspect detail.png for labels accidentally caught inside the rectangle. For selectable PDF text use "text":"unique label" and optional "clip":[x0,y0,x1,y1] instead of rect. A repeated or missing hit requires review. For embedded images zoom into a crop and mark only the target, excluding nearby words. Check the full underlying sheet, not just the crop.


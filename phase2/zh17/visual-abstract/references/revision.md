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

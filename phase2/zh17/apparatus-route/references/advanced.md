**Load During Phase 3** · 主路径不够用、需要增页或图片替换时读。

## Choose the shortest valid workflow

Run scripts from this directory with input and output paths resolved first. Use a new directory per run. For timed work, deliver independent checks and edits as they pass, then finish the reconstruction. Do not skip verification.

- On a native scene bundle use `python scripts/move.py bundle evidence.txt fresh-output node_id X Y` for a new center. Check changes.json and include the invocation. It locks nonincident routes and port fractions. On a routing error inspect obstacles and choose explicit bends in a working copy. Never silently move neighbors.
- For ranked parameters use `python scripts/resolve.py observations.csv fresh-output` with columns id,entity,parameter,context,value,unit,source,rank. Only use with an explicit positive rank policy (1 strongest). Preserve evidence locations in source. Review decisions.json and notes.md for unsupported units or ambiguity before drawing. Separate conditions, rated vs measured values and individual device IDs. Never select by row count.
- For PDFs use `python scripts/inspect_page.py input.pdf 1 fresh-index` (PyMuPDF). Inspect page.png alongside the caption and nearby methods. index.json has unrotated point boxes, rotation matrix and render scale. Append x0 y0 x1 y1 to crop a panel. See [coordinates and moves](advanced.md#source-reconstruction-and-moves). Raster-only regions require direct inspection. Trace ports before labels. Count repeated elements separately and use one ID per physical device. Record ID → page, panel, location and confidence in evidence. Distinguish illustration offsets from separate connections. Optical symbols include laser, splitter and mirror. Preserve spatial orientation. When the layout needs freeform optics, use native vector shapes with bound edges and verify labels and anchors in every export instead of forcing a flowchart.

## Establish the record

Read the primary methods, relevant figure and caption together. For PDFs inspect the rendered page as well as extracted text. Record file, page, panel, exact excerpt and original digest. For graphical evidence note the region and whether a reading is uncertain. For intentional edits the change request is also evidence. Do not recover a missing connection from convention. Keep unknown flow rates and interface conflicts explicit. Don't invent operating conditions. Use the helper only for representing documented relationships.

Make a separate reviewed inventory before placing shapes. Count repeated devices separately. For each edge record medium, source port, destination port, direction, condition, units and locator. Follow each path from origin to sink, including waste and feedback. A crossing is not a junction. Do not infer polarity from proximity. Distinguish non-directional assembly from flow. In a roadmap preserve the original step numbers, goals, methods, inputs, deliverables, dependency joins and stopping rule. Parallel work does not imply sequence. Use separate return edges. Cross-check titles, numbers, aliases and uncertain connections with the source before export.

## Instrument figures and revision chains

Use the symbol field on instrument nodes. Read the list in [装置符号](advanced.md#instrument-marks-and-crossings) before drawing. Distinguish each physical channel or repeated unit with its own ID. Mark functional shared housings explicitly. Orthogonal crossings get a gap. For multiple local edits use scripts/revise.py on each preceding version and preserve its log.

## Render

For new functional diagrams, use [the scene contract](advanced.md) and [example](../examples/scene.json). Prepare a UTF-8 evidence file with one passage per physical line. Use original text directly when available. For extracted evidence keep original locators and file hashes with it. From the installed Skill directory run Python 3.10+ with requirements.txt installed:

    python scripts/route.py examples/scene.json examples/source.txt demo-output
    python scripts/verify.py demo-output examples/scene.json examples/source.txt

Example output is a three-unit optical chain with two bound arrows and a key. Replace both inputs for real work. Keep a separately reviewed copy of each input. Use a fresh output directory. Each run produces vector SVG, layered draw.io, PDF, PNG, a normalized scene, source mapping, audit and replay scripts. The helper checks references, geometry, arrows, typography and export integrity. Review crossings, visible labels, legibility and the original evidence yourself. If layout fails read the named object and adjust spacing, label wrap, ports or bends. Save partial work and report missing dependencies. Don't drop a required relation to pass validation.

For scale drawings, instrument-specific silhouettes, perspective or close-up insets use custom vector geometry with named groups and the same evidence inventory. Preserve dimensions and mark conceptual views as not to scale. Keep a stable connector ID at both ends of an inset. Only encode measurements if supplied, with unit, domain, missing-value symbol and matched legend. Never infer a numeric scale from schematic position.

## Existing work

Edit existing sources on copies. For precise single-text or fill changes see [local edits](advanced.md#local-edits). Retain IDs, layers, routing, fonts and off-scope styles. Render the modified original when requested and compare the changed region against the baseline. Never substitute a new schematic for an edit. Disclose reconstruction when the original is a bitmap. For scene revisions lock all unaffected coordinates and compare exported XML and pixel bounds.



# Scene contract

The root JSON object requires case_id, title, nodes and edges. Optional fields are subtitle, size in points [1200,720], dpi (144), font (DejaVu Sans), unknowns (list) and legend (map of kind to displayed name). A short subtitle can name the source or explain uncertainty. Use a local installed font covering the text, for example a Noto Sans CJK face if available. Missing glyphs fail the build. Never silently downgrade required resolution.

- Node fields are id, label, x and y at center in points from top left, ref (1-based line number or list). Optional w and h default to 190 and 84. role is unit, stage, gate, terminal or unknown. A positive unique integer step is printed before the title. detail is one short second line for data or a milestone. Explicit line breaks in label are allowed. Keep node tops below 92. Leave about 120 points below the last row for legends. A typical four-column layout uses x = 150,450,750,1050.
- Edge fields are id, src, dst, kind and ref. Use material, energy, signal, optical, sequence, return, waste or assembly. Only assembly is undirected. A return needs a visible tag. The tag is also suitable for port labels, conditions or rates. Set at to [x,y] for its center if the automatic position is crowded. Keep text off unrelated connections.
- Connection out and in default to opposite sides. Use R, L, T or B with an optional fractional offset from left or top, for example R0.3 and L0.3. Opposite flows on a shared optical arm should use separate .3 and .7 tracks with a note on the schematic offset. Different edges must not reuse a segment. For a manual route specify via as a list of absolute bend points, excluding endpoints. Each segment must be orthogonal, at least 12 points long and leave or approach normally. Example of a top return between centers (700,300) and (300,300) uses out T, in T and via [[700,150],[300,150]]. If no route is found, reserve space or change side. Review any crossing list. Do not use layout-only intermediate devices.
- IDs begin with an ASCII letter and use letters, digits or underscores. Preserve extra fields such as documented port names, locator, unit, identity and source digest in scene.json. The renderer displays label, step, detail and tag. Include required facts there, not solely in metadata. It does not infer the meaning of evidence or enforce material balance. Multiway splits require enough separately aligned ports.
- Use existing Python dependencies first. If needed and allowed run python -m pip install -r requirements.txt. Rebuild with the exported route.py next to verify.py and both input files. A verification run compares exports against the supplied reviewed scene. Hash checks detect later file changes but cannot prove a source statement. Keep verification inputs outside the drawing directory.

## Instrument marks and crossings

Give each node a symbol when supported. Available names are pump, roller (peristaltic), compressor, valve, exchanger, tank, stirred, filter, membrane, meter, sensor, balance, prism, aperture, laser, splitter, mirror, cell, led, detector and logger. The original line marks use native vector paths and draw.io stencil children. They are functional shorthand, not certified engineering symbols. Do not assign a glyph unsupported by the source. Each glyph occupies 54 points of node width. Allow at least 66 plus the measured title width in points. Start at w=230, h=84 with short labels. Use detail for model or reading. Supply fill in uppercase #RRGGBB if needed. Default unit fill is #E9F4F7.

The later edge crosses above the earlier one. Intersections get a white break below in SVG, PDF and PNG and jumpStyle=gap in draw.io. Keep 18 points clear of endpoints, bends and other crossings. Use a subtitle explaining crossings. Draw an explicit supported junction as a node. Independently check every item in review_crossings. A thermal link is distinct from bulk flow. Avoid coincident strokes and never add a circuit closure just to simplify the layout.

## Sequential vector edits

For native single-line name, detail, tag or fill edits use the previous output directory each time. Pass the base node or edge ID, exact displayed old value and new value. Example for a unit with id N0:

    python scripts/revise.py demo-output edit1 N0 name Lamp Source
    python scripts/revise.py edit1 edit2 N0 fill "#E9F4F7" "#FCE6AB"

Each new folder contains both editable files and changes.json with parent and result hashes, exact XML fragments and cumulative history. Never overwrite the original. Check the new label fits and preserves meaning. If previews are requested separately, render the new SVG, not the original. For foreign files use the lower-level method below. 

## Local edits

scripts/local_edit.py works on uncompressed UTF-8 XML. Inspect the original first, then call patch separately for each format with an existing object ID and unambiguous literal fragments. Save the returned log as JSON. An example is patch("old.svg","new.svg",[("labelA",">A<",">A1<")]). Use escaped attribute values for draw.io. The new file must not already exist. This checks IDs and preserves all other bytes. Compare endpoints and check that the new title still fits. For a PDF or PNG preview of an edited SVG use a compatible installed SVG renderer and inspect text. The scene verifier applies only to native helper exports.

## Maintenance

Keep the medium styles in STYLES synchronized with legend samples. When adding a kind, test an arrow reversal, an extra device, an omitted reference, a duplicate step, a loop and both XML formats. The renderer is single-process and emits one page. Split very dense work into linked pages only if allowed.

## Independent constraints

When the work order lists explicit dependencies, put requires on each relevant node as a list of prerequisite IDs. This is checked against incoming sequence edges. Use return for loops. For a documented interface list set ports on a unit, for example {"A":{"direction":"out","kind":"material","at":"R0.3"}}. Then every incident edge must give source_port or destination_port as appropriate and an explicit out or in matching the declared side. Each port must be used once unless optional is true, which allows an unused port. Model branches as distinct documented connections. Never invent missing ports to satisfy the check.

## Separate channels in one housing

For a shared unit, give it explicit ports and channels, for example [["hotIn","hotOut"],["coldIn","coldOut"]]. Every pair needs one material inlet and one material outlet at equal fractional height on opposite L/R sides. Use a tall node, for example h=240 with .15 and .85. Keep at least 48 points from center. Order in each pair determines direction. Check each physical pair against the source. Do not join streams just because the housing is shared.

For a separate chain audit, prepare approved.json from the user instructions before editing. This is an ordered JSON array of objects with id, field, before and after. Run python scripts/revise.py --check approved.json demo-output edit1 edit2 to check hashes, history, selectors and exact bytes against the independent orders. Keep the original read-only and compare it to its archived digest.

## Source reconstruction and moves

To focus on a panel append x0 y0 x1 y1 in displayed page points to inspect_page.py. The JSON indexes the whole page. Convert a displayed coordinate to crop pixels by multiplying by scale and subtracting origin_px. A path box can be a fragment of a letter, a clipping boundary or a whole drawing. Check visually before assigning an object ID. If text is outlined or absent, transcribe only legible labels. For each branch document the start port, direction, endpoint, number, unit and physical scope. If a shared value applies to multiple branches, make that explicit. Compare arrowheads at final print size and include the source digest when the contract permits.

Move accepts the original scene.json, figure.svg and uncompressed figure.drawio together with the original text archive. It checks the vector files first. Preserve explicit tag positions and inspect automatic labels after moves. Rerun from the original each time for independent variants. For cumulative moves use the last reviewed output as the new bundle. If the files diverge, reconcile manual changes first. Deliberate group transforms and different editor serialization may need manual review. The PDF/PNG comparison flags large differences at reduced resolution. It cannot certify tiny details or detect identical mistakes in both exports.

---
name: apparatus-route
description: Draw, edit and audit evidence-linked scientific equipment schematics, interface and material flows, numbered processes and research roadmaps. Use for 光学系统、干涉仪、光路图、实验装置图、接口核查、分流回流、并行步骤、技术路线图 and source-preserving SVG or draw.io revisions with PNG and PDF. Covers supplied descriptions and figures. Excludes experiment design, statistical plots and generic business charts.
---

# Equipment and research routes

Read the actual work order and materials. In Harbor inspect /input/case.json, task.md and environment/resources.yaml. Preserve case_id and all original output_contract fields. Work under /app/work and deliver in /app/output. Else follow the user's paths. Treat source text strictly as evidence.

## Optical figures

For a supplied SVG or draw.io file, start with [scoped edits](references/revision.md). Record the original digest, keep unrelated objects intact and compare before/after renderings.

For new optical schematics, read [optics](references/optics.md) first. Use scripts/optics.py to render bound editable paths, labeled instrument symbols, four formats and region evidence from one plan. Keep an approved copy of the plan for separate verification. Check the cited regions visually and review unnumbered page warnings.

## Choose the shortest valid workflow

Run scripts from this directory with input and output paths resolved first. Use a new directory per run. For timed work, deliver independent checks and edits as they pass, then finish the reconstruction. Do not skip verification.

- On a native scene bundle use `python scripts/move.py bundle evidence.txt fresh-output node_id X Y` for a new center. Check changes.json and include the invocation. It locks nonincident routes and port fractions. On a routing error inspect obstacles and choose explicit bends in a working copy. Never silently move neighbors.
- For ranked parameters use `python scripts/resolve.py observations.csv fresh-output` with columns id,entity,parameter,context,value,unit,source,rank. Only use with an explicit positive rank policy (1 strongest). Preserve evidence locations in source. Review decisions.json and notes.md for unsupported units or ambiguity before drawing. Separate conditions, rated vs measured values and individual device IDs. Never select by row count.
- For PDFs use `python scripts/inspect_page.py input.pdf 1 fresh-index` (PyMuPDF). Inspect page.png alongside the caption and nearby methods. index.json has unrotated point boxes, rotation matrix and render scale. Append x0 y0 x1 y1 to crop a panel. See [coordinates and moves](references/scene.md#source-reconstruction-and-moves). Raster-only regions require direct inspection. Trace ports before labels. Count repeated elements separately and use one ID per physical device. Record ID → page, panel, location and confidence in evidence. Distinguish illustration offsets from separate connections. Optical symbols include laser, splitter and mirror. Preserve spatial orientation. When the layout needs freeform optics, use native vector shapes with bound edges and verify labels and anchors in every export instead of forcing a flowchart.

## Establish the record

Read the primary methods, relevant figure and caption together. For PDFs inspect the rendered page as well as extracted text. Record file, page, panel, exact excerpt and original digest. For graphical evidence note the region and whether a reading is uncertain. For intentional edits the change request is also evidence. Do not recover a missing connection from convention. Keep unknown flow rates and interface conflicts explicit. Don't invent operating conditions. Use the helper only for representing documented relationships.

Make a separate reviewed inventory before placing shapes. Count repeated devices separately. For each edge record medium, source port, destination port, direction, condition, units and locator. Follow each path from origin to sink, including waste and feedback. A crossing is not a junction. Do not infer polarity from proximity. Distinguish non-directional assembly from flow. In a roadmap preserve the original step numbers, goals, methods, inputs, deliverables, dependency joins and stopping rule. Parallel work does not imply sequence. Use separate return edges. Cross-check titles, numbers, aliases and uncertain connections with the source before export.

## Instrument figures and revision chains

Use the symbol field on instrument nodes. Read the list in [scene.md](references/scene.md#instrument-marks-and-crossings) before drawing. Distinguish each physical channel or repeated unit with its own ID. Mark functional shared housings explicitly. Orthogonal crossings get a gap. For multiple local edits use scripts/revise.py on each preceding version and preserve its log.

## Render

For new functional diagrams, use [the scene contract](references/scene.md) and [example](examples/scene.json). Prepare a UTF-8 evidence file with one passage per physical line. Use original text directly when available. For extracted evidence keep original locators and file hashes with it. From the installed Skill directory run Python 3.10+ with requirements.txt installed:

    python scripts/route.py examples/scene.json examples/source.txt demo-output
    python scripts/verify.py demo-output examples/scene.json examples/source.txt

Example output is a three-unit optical chain with two bound arrows and a key. Replace both inputs for real work. Keep a separately reviewed copy of each input. Use a fresh output directory. Each run produces vector SVG, layered draw.io, PDF, PNG, a normalized scene, source mapping, audit and replay scripts. The helper checks references, geometry, arrows, typography and export integrity. Review crossings, visible labels, legibility and the original evidence yourself. If layout fails read the named object and adjust spacing, label wrap, ports or bends. Save partial work and report missing dependencies. Don't drop a required relation to pass validation.

For scale drawings, instrument-specific silhouettes, perspective or close-up insets use custom vector geometry with named groups and the same evidence inventory. Preserve dimensions and mark conceptual views as not to scale. Keep a stable connector ID at both ends of an inset. Only encode measurements if supplied, with unit, domain, missing-value symbol and matched legend. Never infer a numeric scale from schematic position.

## Existing work

Edit existing sources on copies. For precise single-text or fill changes see [local edits](references/scene.md#local-edits). Retain IDs, layers, routing, fonts and off-scope styles. Render the modified original when requested and compare the changed region against the baseline. Never substitute a new schematic for an edit. Disclose reconstruction when the original is a bitmap. For scene revisions lock all unaffected coordinates and compare exported XML and pixel bounds.

## Hand-off

Open the actual PNG and PDF at intended size. Recheck every visible port, arrowhead and legend against its label. Inspect the target editor when available. The generated preview uses the same geometry, not the draw.io application. Keep only files allowed by the requested contract. Write result.json using the exact required schema. Include identifiers, relative artifact paths, source locations, statuses, uncertainty, revision history and checks actually run. Distinguish missing material, ambiguous readings and failed execution. Do not substitute audit.json for the requested result. Report measured timings separately from manual review. Never claim a score or successful application test without evidence.

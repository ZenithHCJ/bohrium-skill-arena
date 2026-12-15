**Load When Mode** · 仅精细装配 / 剖面模式读。

## Fastest route for a new assembly or multi-stage roadmap

Use the column renderer first for ordered assemblies, grouped measurement chains and multi-branch routes. It automatically aligns exploded layers, wraps labels, binds decision text to edges and exports four formats. No Python authoring. Let J contain original.pdf and case.json (or override --source FILE --case FILE --dest DIR). Run from the Skill folder.

1. python scripts/quick.py scan J 1-4 7 for relevant pages. Read J/pages/p2.txt etc AND inspect the rendered source p2.png. Use quick.py find J "Figure 1" for a long paper. Reconcile figure, caption, methods, limitations and totals before drafting.
2. Write J/board.txt with one line per object. Example for an illustrative assembly with independent decision panel:

~~~
! Assembly order and incoming review
@ p1 drawing A
# Stack • top to bottom
lid plate Cover | Upper face
+shim frame Seal | Central opening
+disk mesh Porous insert | Active layer
+tray base Tray | Lower support
# Review
start dataset Inspection records
+test gate Dimensions valid?
ok end Archive
# Exceptions
.
bad end Hold for review
> test ok Yes
> test bad No
? Diagram is schematic.
~~~

3. python scripts/board.py build J then inspect the printed view.png and check every interface. Rebuilds get new folders, starting with board-work-2. After confirming source and appearance run python scripts/board.py complete J to create J/out with figure.svg, figure.drawio, figure.pdf, figure.png and result.json. For other schemas adapt the draft.

Each # starts a new aligned column. Use 2–4 columns. Each row is id type Title | detail | detail. No coordinates. Prefix id with + to connect automatically from the previous row of that column. Omit + for independent notes. A lone . skips a row. Use @ p2 Fig.1 panel B / p3 methods for all following rows and links until changed. Use > from to shortLabel for explicit arrows (label optional, keep under 10 letters). Gate exits both need distinct labels. Favor straight links down one row or across adjacent columns on the same row. One connection per side. Place failure branches beside decisions. Keep method, counts, milestones, proxies and key exclusions visible. Include a legend in a note for special conventions. Use ? for limitations, ~ for changes.

Types: plate, port (two openings), frame, cross (X spacer), mesh, gap, base, shell (nested layers), pair (opposed units around center), step, dataset, gate, end, note. For detailed sections use tiltL and tiltR for opposite inclinations, strips12 for a plate with 12 traces (1–64), bays2x3 for 2 columns × 3 rows (1–4 each), opposed for two axial modules with outer housings and a central insert, rack for two tiers, jacket for an insulated wall. Use a pattern only when it matches the source. Numbering on diagrams is illustrative unless supported. Separate layer order, physical contacts, transfers, measurement modes and control links. Mark mirrored parts, gaps, hidden faces, proxies and any conflicting specifications. For complex pipes, optics or exact port positions use quick.py below. For editable originals use scoped edits.

Shortcuts: +b:Yes step Proceed means connect the previous node to b with Yes on the edge. Side links sharing one port are spread automatically. For extra checks provide J/quotes.txt with one physical page number, space and short exact excerpt per line, and/or J/branches.json mapping decision IDs to their independently reviewed direct target lists. Both are optional. Run python scripts/check_board.py J/board-work original.pdf to recheck a saved build. Treat the footer as a locator. Add explicit panel references where needed. Inspect link labels and vertical ordering, especially at converging or returning paths.

For nested or mirrored hardware add a full-width section before the columns, under a matching @ source. Each optional inset is a single line, once per type. Use at least three columns if combining both. Keep the labels short. For example:

    = housing Enclosure | Upper deck | Jacket | Lower chamber
    = axial Mirrored assembly | End unit | Sensor | Centre | Gap unknown | Span unknown | Common rail

The housing shows the jacket around the lower chamber only. The axial view shows an opposed pair and central insert with clearance and overall dimension endpoints. Only use when supported by the actual view. For decision maps use gate for a diamond, exit for an excluded branch, end for a successful terminal and note for grey commentary. For numeric comparison use a table, e.g. `counts table Batch totals | Batch / Seen / Held | A / 20 / 5 | B / 18 / 4`. Keep equal columns, 2–6, with short cells. Prefer reading downwards. Do not align unrelated rows as implied equivalents. Use different headings for alternative modes.

An upward sequence can use -b:label to connect the new row b back to the row above. Never reverse a scientific link just to fit the page. In a long map label the reading direction, group optional examples separately from required computation, and keep validation examples near the outputs they qualify.


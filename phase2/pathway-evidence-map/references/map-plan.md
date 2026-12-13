# Fast panel plans

Read the source and check each assertion first. Use a UTF-8 file with a short citation or URL on physical line 1. The first passage on physical line 2 has index 1. Keep this file unchanged. Use short English labels and verify the result visually.

Run `python scripts/map_plan.py source.txt plan.txt new-dir` with paths resolved. Output includes figure.svg, figure.drawio, figure.png, figure.pdf, evidence.json and layout.json. If a contract only allows five files, keep the full bundle in work and copy the requested files.

    ! Short title
    : Explanatory subtitle
    @ First condition
    a 1 0 0 b Input
    b1 1 1 0 i Second|state
    c 2 2 0 a Output
    > 1 a inhibition b1 suppresses
    > 2 b1 effect? c possible influence
    ? Illustrative example

Each @ starts a separate band with fresh row indices. A node is ID, passage index, column 0–3, row 0–19, palette and text. Palette b blue, i orange, a green, n gray, g white, q dashed violet. A vertical bar separates lines, two or three short lines per box. A link is > passage sourceID kind targetID action description. Use activation, inhibition, binding, sequence, modification, transport, effect, release or retention. Append ? to the kind for a proposed path. The action goes into evidence. Put visible qualifications in the node text, headings or subtitle. Each ? line adds an evidence note. Automatic legends show each type and any dashed convention.

Use a typed palette token like b:protein, a:complex, n:condition or g:gene when the source supports the type. Plain colors record a generic entity. Use different IDs for occurrences and a line like `= shared_name id1 id2` to connect their identities. Put this line outside the node descriptions. Give different states explicit labels.

Group paths by condition. Keep branches near their targets. Check crossing gaps and heading clearance. A crossing is not a junction. For precise aliases, multiple source files, manual ports and free layouts use panels.py. Append the case ID and DPI as optional arguments, for example `python scripts/map_plan.py source.txt plan.txt output caseA 180`. Defaults are Map and 120 dpi. For revised plans, render to a fresh directory and compare all affected branches. For local edits to existing artwork, follow revision.md.

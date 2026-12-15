# Bent routes and multiple conditions

Use scripts/panels.py for hand-placed panels. Import from the scripts directory. Use a fresh output path. Render one scene at a time. UTF-8 file line 1 is a short citation and URL, each subsequent physical line is an evidence passage. Index 1 refers to the first passage after the citation. Store only excerpts permitted for redistribution. Read every passage before passing reviewed=True. The script records its exact text and hash. For other source formats adapt the ledger and verify independently.

    import panels as p
    p.start("example","Signal map","Synthetic example only",500,"source.txt","draft",reviewed=True)
    p.panel("left",30,115,1140,260,"A   Context")
    p.n("a",1,"A",210,245,140)
    p.n("b",1,"B",700,310,140)
    p.e("ab",1,"a","b","activates","activation","R","T",[(700,245)])
    p.legend(430,[("activation","Activation")])
    p.finish()

Synthetic example source.txt contains two lines, “Demo” then “A activates B.” Example output is a bent link from A to B plus legend and four figure formats, layout.json and evidence.json.

- Page width 1200 points with top 110 reserved. panel(id,left,top,width,height,title) sets the current group. n(id,line,text,center_x,center_y,width,h=58,p='b',ty='protein',identity=None,fs=20) creates a vertex. Use explicit newlines for long labels. Palette codes b blue, g white, a green, i red, q dashed violet, n gray. Keep the same identity across repeated occurrences. Add location and state as keyword fields. Use globally unique IDs avoiding item and generated suffixes.
- e(id,line,source,target,action,kind,s='B',t='T',via=(),q=False) joins ports T/B/L/R or fractional (x,y) in [0,1]. via is a list of absolute bend points. Segments must be horizontal or vertical. Only use line zero for non-evidence legend samples. Use activation, inhibition, binding, modification, sequence, transport, retention or release. Call label(x,y,text,size=17) for visible action text where symbols alone are ambiguous. Append ? to legend kinds for tentative links. Split long legends into multiple rows. Inspect orientation after editing inhibition lines.
- For a permitted alias repeat the same scene with a different output and rename=("a","A","Alias") in start. Keep the original. Run python scripts/preflight.py revised draft --archive source_directory. Check warnings and the target editor. Scripts assume DejaVu Sans, English or supported glyphs. For CJK or other fonts adapt font selection, width metrics and editor styles together.

## Multiple sources

Use a dictionary such as {"cap":"caption.txt","data":"results.txt"} as source. Give every file a unique basename. Instead of a passage index pass p.cite("cap", 3, "exact substring", "panel B") to n, e or swatch. The cite function uses physical lines starting at 1 including the citation. Plain integer indices still count passages after the header in the first file. For a long URL header use a short case ID.

Use finish(dpi=108) for a low-memory preview or an unconstrained large page. Default 180. Choose the requested final DPI explicitly and verify PNG pixel dimensions. Never lower required resolution silently. If memory is limited render each panel in its own process and close earlier previews.

## Relation review

Use kind=effect for a reported directed influence with no known sign. Keep the action in the label and use a separate neutral legend entry. Reserve 19 points or more on the last segment for directed markers. Pass q=True for proposed links.

For new panels.py figures run `python scripts/relations.py folder reviewed-evidence.json` after comparing the ledger with the original material. Omit the second argument for internal checks only. Keep the approved record separate from the generated files. For an authorized update, revise the approved record to describe the new state and keep the previous version.

The native verifier reads layout.json, evidence.json and all four exports. It checks labels, geometry, fill, marker position, bar offsets, route direction and proposed links. The PDF and PNG are checked against entity locations and colors. An exact preview digest also detects changes after export. When a deliberate edit invalidates the digest, review the diff against the request before creating a new approved version. For external vector artwork use the local revision workflow instead.

Use cite() to keep each locator tied to the file and physical line. Run preflight.py with --archive to compare against the archived source files. The line check cannot confirm that a free-text panel reference or scientific interpretation is correct. The action check flags conflicting standalone terms such as "inhibits" paired with an activation arrow. Read compound descriptions and negations in context. Do not infer polarity from an isolated word in a longer sentence.

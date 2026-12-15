**Load When Mode** · 仅光路 / 干涉仪模式读。

# Optical plan

Run `python scripts/optics.py plan.txt paper.pdf new-folder` from the skill directory, adjusting paths. See ../examples/optics.txt. Requires PyMuPDF. The source is hashed, not interpreted. Write UTF-8. One statement per line, no inline comments.

- `! Short title` once. `@ PDF p.3 Fig.2 left input` changes the region for following nodes and paths. `? Explanatory note` repeats. Include facts from captions, simplifications and uncertainties here. No paper-specific inference is automatic.
- `id symbol x y Visible label` uses grid units, right/down, 144 by 110 points, decimals allowed. Use simple alphanumeric IDs starting with letters. Optional preferred label side, e.g. lens:T or pbs:L. Labels follow the device as draw.io children. Use compact labels with units and split long explanations into notes.
- Symbols: input joint minus flat flatR curved curvedR up pair piezo_mirror delay laser led mirror splitter pbs lens hwp qwp bandpass dichroic crystal opo cavity pzt bd hd chip amp scope phase coinc detector prism aperture cell sensor meter logger. These are schematic pictograms. hd is a balanced receiver, bd a beam displacer, chip a coupler, scope an analyzer. Mark physical angle, ratio or orientation explicitly when supported, never infer it from the icon.
- `beam src lens1 bs d1` binds a chain. Choose one prefix per line from beam pump signal idler local control data. The last two are dashed electrical paths. Branch by repeating an ID on another line. Use `signal bs 2,0 4,0 det` for grid waypoints. Only named endpoints join. Opposite direct paths are offset automatically. For manually bent return paths specify distinct lanes. Use `$ probe #007568` to add a named solid path color before use. Proper interior crossings receive a visual gap. Review near-corner warnings and overlaps. Avoid coincident segments. Add real turning mirrors as nodes, not bends. The engine auto-fits nodes with margins, so keep waypoints near the node grid.
- For standalone annotations use `% 1.5 0.22 780 nm` after a region. Place labels clear of paths. flatR and curvedR reverse mirror orientation, up is an upward receiving detector, pair combines a quarter- and half-wave plate, minus is subtraction, joint means sum/difference, input denotes an incoming mode.
- The automatic check compares native geometry, path bindings, arrowheads and PDF preview. To repeat on an unchanged bundle in the same PyMuPDF environment run `python scripts/check_optics.py new-folder paper.pdf`. Exact raster checks can fail after re-export.
- Output figure.svg, figure.drawio, figure.pdf, figure.png and evidence.json. Keep the plan for regeneration. Review printed warnings, check region assignments and inspect the raster before delivery. Re-run to a fresh folder after editing grid positions. Automatic checks cannot determine physical truth or detect all line crossings.

## Native verification

Use `python scripts/check_optics.py new-folder paper.pdf approved-plan.txt` to compare against an independently kept plan. Include 1-based PDF page references such as p.2 or pp.4-6 after @. Page ranges are checked against the PDF page count. Missing page numbers are flagged for review. A valid page number does not establish scientific support. Check the actual figure and caption separately.

PDF fonts are embedded and subset. PNG uses a 144 dpi rendering of the saved PDF. Geometry, labels and rendered content are checked against the native export record. A clean export cannot detect an incorrect original plan. V5 checks expect V5 files. Manually edited or reserialized graphics may need separate review, especially if an editor adds CSS or transforms.

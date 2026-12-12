# Panels, selective edits and independent rendering

## Wide CSV → multiple panels

Run from the Skill root with Python 3.10+ and Matplotlib 3.7+.

    python scripts/panels.py study.csv panels.json output

Small synthetic example for a CSV with columns hour,mean,lower,upper,yield and records 0,3,2,5,40 and 2,6,5,8,70:

    {"columns":2,"dpi":200,"size_inches":[9,3.6],"palette":{"Sample":"#245780"},
     "panels":[
       {"id":"A","kind":"line","title":"Response","x":"hour","order":"x",
        "xlabel":"Time (h)","ylabel":"Signal (a.u.)","interval":"Supplied 95% CI",
        "series":[{"name":"Sample","y":"mean","low":"lower","high":"upper"}]},
       {"id":"B","kind":"bar","title":"Yield","x":"hour","order":"x",
        "xlabel":"Time (h)","ylabel":"Yield (%)","series":[{"name":"Sample","y":"yield"}]}]}

Expect a line through 3 and 6, with absolute endpoints [2,5] and [5,8], plus bars at 40 and 70. The script never estimates intervals. Set interval and both endpoint fields for all series in a panel, or omit all three. Use linear bar, line or scatter axes, with one complete observation per CSV record per series. Preserve missingness separately if records are incomplete. Use order "x" only for numeric sorting. The default preserves source order. Distinct panel IDs and series names are required within their scopes. Reordering series does not change their palette assignments. Choose columns, size_inches, font and optional per-panel bar rotation to resolve collisions. Check label readability and scientific units manually.

provenance.json maps each one-based data record and field set to a panel, SVG mark ID and zero-based point index. Keep input.csv, spec.json and panels.py together. Replay with python panels.py input.csv spec.json NEW_DIR. Provide the task-specific result.json separately.

## Edit a specific existing SVG mark

    python scripts/edit_svg.py original.svg guide stroke "#123456" "#275995" edited.svg

Use a unique element ID or group ID plus a single direct child, for example mark-B-0-0/path. Inspect the original first. Supported attributes are stroke, fill and stroke-width, set explicitly or in an inline style. Choose a fresh filename. The helper checks the old literal, preserves all other bytes, and records hashes and the change in edited.changes.json. CSS inheritance, shared symbols and stylesheet overrides can change the visible scope. Verify the rendered difference and any linked legend. Do not change an entire scientific series by editing just one mark. For series-wide changes update the generating palette, then regenerate all outputs. Keep the untouched original and record the edit command. Render the edited SVG to the requested companion formats before delivery.

## Compare exports

Render figure.svg independently at the exact PNG dimensions with matching fonts, for example with resvg. Then run:

    python scripts/compare_exports.py output svg-preview.png

Requires Pillow, NumPy and PyMuPDF. It checks PNG density, PDF page count and embedded fonts, SVG labels against PDF text, and blurred RGB differences normalized by visible ink on a white background. A global difference above 0.20 or a populated tile above 0.55 flags visual review. These are local heuristics, not competition thresholds. Inspect line styles, units, missing marks and transparency manually. Some math or substituted fonts require separate review. If an independent renderer is unavailable, report the unverified format. Never use a copy of the target PNG as the SVG render.

## Verify a panel export after generation

The helper checks the final linear SVG against input.csv and spec.json using the recorded axes and limits. It checks marker centers, four bar corners, series fill and interval endpoints. Recheck a helper-generated export from the output directory with:

    python -c "import panels; print(panels.verify_svg('.'))"

This assumes the helper's SVG structure, untransformed Cartesian marks and trusted axis calibration. It cannot establish whether the source table was transcribed correctly. After external edits, preserve the original, review authorized differences and check any transformed or inherited properties visually. Regenerate from source for changes to data or scales.

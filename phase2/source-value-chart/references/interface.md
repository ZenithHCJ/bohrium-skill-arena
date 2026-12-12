# Helper contract and synthetic example

Input data.json contains a rows array. Each row has a unique id and source locator plus named values. The source field should include original path, sheet/table, row/cell or paper page and the original file hash where available. Source locators are recorded, not automatically verified against the original; the calling agent must reconcile them.

Synthetic example only (not an official case or scientific evidence):

    {"rows":[
      {"id":"a","source":"synthetic fixture row 1","condition":"Control","value":2.5,"sd":0.2},
      {"id":"b","source":"synthetic fixture row 2","condition":"Treatment","value":4.0,"sd":0.4}
    ]}

Example spec.json:

    {"kind":"bar","x":"condition","y":"value","error":"sd",
     "error_meaning":"SD supplied in synthetic fixture",
     "xlabel":"Condition","ylabel":"Synthetic response (a.u.)",
     "series_label":"Response","size_inches":[6.4,4.2],"dpi":300}

Call: python scripts/chart.py data.json spec.json output

Expected example: two bars at 2.5 and 4.0 with the supplied errors, editable SVG labels, PNG/PDF, and mapping from bar IDs to a/b. These are illustrative outputs, not supplied formal answers.

Supported spec fields: kind (bar/line/scatter), x/y column names, series column name (optional), series_label, error column (optional), error_meaning, xlabel/ylabel, title, legend_title, colors (one explicit color per series), font (installed family), font_file (optional existing font), font_size, size_inches, dpi (72–1200), transparent, rotation (category labels), ylim, yscale (linear/log). No implicit unit conversion. Categories retain first appearance; line points preserve source order unless order is "x", then sort numerically and map their actual indices. Bar series use centered groups and preserve missing category-series combinations without inventing zeros. Log bars are intentionally unsupported.

For data or spec edits, use a new output directory. Re-running into an existing directory can leave old unrelated files; do not treat them as verified exports. Unexpected schema errors stop execution; inspect the original values rather than coercing invalid inputs to zero.

Single-chart helper limitations: symmetric errors only; no statistical inference, regression, confidence interval construction, CMYK conversion, boxplot aggregation, heatmap or multi-panel support in chart.py. See panels.md for grids and asymmetric intervals. Arbitrary existing figures require a preservation-aware edit. Automated checks do not assess scientific interpretation, all forms of overlap or final journal acceptability.

## Direct CSV and controlled revision

Use a UTF-8 file with unique column names, one record per observation, explicit group labels and numeric fields without unit suffixes. Point x/y, series and error at their actual headers. Bar x stays categorical. Each record receives a one-based index excluding the header. Record numbers differ from physical line numbers for quoted multiline fields. The input file is copied byte for byte. The hash and row index together identify the observation. Preserve the original workbook and sheet locators separately for derived CSVs.

    python scripts/chart.py measurements.csv spec.json v1
    python scripts/chart.py v1 style.json v2

For example, use the two rows above as CSV with header condition,value,sd and the same spec. A patch of {"colors":["#176B6A"],"dpi":450} changes the single series color and resolution. Check the v2 changes.json against the request, then compare the images at publication size. A null before value means the original spec relied on a default. Input data hashes and artist checks must remain equal. Rebuild from an authorized new data source for scientific corrections.

Style keys are colors (distinct opaque colors in series encounter order), font, font_size, size_inches, dpi, transparent, rotation (bars), line_width (line charts) and marker_size (line/scatter). A custom font_file must be available at the declared path on rerun. Prefer an installed family. For CJK probe the installed fonts first and verify the output visually. The helper checks error endpoints in data coordinates and legend colors against the artists, then parses exported SVG labels and IDs. These checks do not verify external CSV transcription.

The Agg preview at export DPI checks tick, axis, title, legend and caption text boxes for overlap and clipping. Bars try 0, 30, 45, 60 and 90 degrees when rotation is omitted. Explicit angles are respected. The bounding boxes are conservative for rotated text. A transparent figure needs a contrast check on the actual destination background. Verify SVG and PDF independently.

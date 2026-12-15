# Evidence, numeric fills and local edits

Use only claims present in the material. Read all caption panels before drawing. Separate observations from explanations and keep each panel's conditions. If only a caption is available do not reconstruct unseen arrows. A negative or unchanged result is not an inhibitory edge. Co-occurrence and shared downstream roles do not imply direction. Cite panel letters, exact source snippets, and file hashes. Document gaps beside the relevant drawing.

## Measurements

Compare only like endpoints. Preserve the reported precision even when counts suggest another rounded number, and record any discrepancy separately. Keep numerator, denominator, population, threshold, unit and source together. Do not silently derive complements, normalize across incomparable groups or paint missing data as zero. Keep quantitative fills distinct from categorical edge colors. Use a scale legend with endpoints, midpoint and missing-data swatch.

For a panels.py scene, use encoding_scale.swatch after opening a panel. Inputs are key, source passage index, title, numeric value or None, unit, center x, center y, width, [low,high], list of equally spaced RGB anchor colors. Optional keywords missing, detail and arbitrary evidence fields. The card is 100 points high. Use encoding_scale.scale(value,low,high,colors,missing) for legend colors, or for an independent renderer. It interpolates encoded RGB channels with half-up rounding, rejecting out-of-range data. Check the actual SVG path fill and draw.io fillColor against the source, plus a PNG sample away from text, borders and antialiasing. Report exclusions. For swatch cards produced with panels.py run python scripts/encoding_scale.py output_folder. It checks values and units in both vector labels, compares both vector fills with the ledger and requires the expected color to cover at least half the inset PNG card. It cannot validate scientific interpretation or the original transcription.

## Edit existing vectors

Use local_edit.patch for small edits to uncompressed UTF-8 SVG or draw.io. Read actual XML first. Give the nearest unique ID, not a global string replacement. Use escaped XML fragments exactly as serialized. The output must be new.

    import local_edit, json
    log = local_edit.patch("old.svg", "new.svg", [("label-17", ">Old<", ">New<")])
    print(json.dumps(log))

The function preserves bytes outside requested spans and checks ID sequence. Use separate calls for each format. Save returned hashes and edit list. Check connection endpoints, meaning, color and label fit independently. Do not apply SVG markup as literal draw.io attribute text. If a standalone SVG must be exported, render that edited source, compare at matching resolution, and disclose font or renderer differences. Never rebuild an existing complex scene just to rename a label.

# Heatmaps and supplied box summaries

From the Skill root, run the following with Python 3.10+ and Matplotlib 3.7+. Preserve the delivered script, input.csv and spec.json for replay.

    python scripts/summary_chart.py input.csv spec.json output

## Heatmap

Synthetic UTF-8 example:

    site,April,May
    North,10,15
    South,17,21

    {"kind":"heatmap","title":"Temperature by site","label":"site","columns":["April","May"],"unit":"Temperature (°C)","range":[5,25],"cmap":"viridis","dpi":300}

Expect four vector cells labeled with the original values. North/May maps to record 1, field May, cell-0-1 and value 15. Keep the same range across comparable matrices. Specify a suitable colormap explicitly for signed deviations. Missing values require a separate masked scheme with an explicit legend. Never replace missing measurements with zeros. For dense matrices, set annotate to false if annotations are optional. Check the colorbar and each label against the displayed size.

## Boxplot

Synthetic example using supplied summaries:

    group,whislo,q1,med,q3,whishi
    A,1,2,3,5,7
    B,2,4,6,7,9

    {"kind":"box","label":"group","title":"Response","unit":"Response (a.u.)","whisker_meaning":"Reported minimum and maximum"}

Expect two boxes with medians 3 and 6. The script does not estimate quartiles, select a whisker rule or calculate outliers. Use only when the supplied five values define the requested display. If individual outliers, notches, raw samples or sample sizes must be displayed, extend the plot from the supplied evidence and verify those marks separately.

## Size examples

Use the actual target guidelines. These are reusable starting values, not publisher specifications. Convert mm to inches by dividing by 25.4. Add these fields to the chosen spec and check the final physical dimensions, label size, fonts and resolution.

- Compact example at 85 × 65 mm: `"size_inches":[3.34646,2.55906],"font_size":8,"dpi":300`.
- Wide example at 180 × 110 mm: `"size_inches":[7.08661,4.33071],"font_size":10,"dpi":600`.

The SVG keeps live text. PDF embeds fonts. The helper checks exported IDs and records hashes and mapping in provenance.json. Reopen the figures before delivery. The panel geometry verifier is specific to panels.py.

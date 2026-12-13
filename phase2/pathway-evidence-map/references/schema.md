# Renderer contract and minimal synthetic example

The input is a reviewed ledger plus a layout keyed by occurrence ID. All record IDs start with a letter and use letters, numbers, underscores or hyphens. Each evidence object names a source, locator and literal quote present in its text. Check the excerpt against the original document before setting reviewed to true.

The following self-contained Python example writes synthetic inputs. It describes invented symbols only.

    import json
    from pathlib import Path
    def record(key, quote, **fields):
        return dict(id=key, reviewed=True, evidence=dict(source="S",locator="Demo line 1",quote=quote), **fields)
    model = dict(case_id="demo",title="Synthetic example",
        sources=[dict(id="S",text="Region R contains A and B. A inhibits B.")],
        zones=[record("R","Region R",label="Region R")],
        nodes=[record(x,"Region R contains A and B.",labels=[x],zone="R",type="other") for x in ["A","B"]],
        edges=[record("E","A inhibits B.",kind="inhibition",certainty="supported",**{"from":"A","to":"B"})])
    layout = {"A":{"row":0,"label":"A"},"B":{"row":1,"label":"B"}}
    for name,obj in [("model",model),("layout",layout)]:
        Path(name+".json").write_text(json.dumps(obj),encoding="utf8")

Run python scripts/pathway.py model.json layout.json build-v1. Expect A above B with a blunt stop at B, an inhibition legend, live labels, and four indexed evidence records. This example tests the interface only.

## Record rules

- sources contain id and text, optionally citation, path and sha256. Use UTF-8 JSON. Prefer distinct excerpts per claim. The helper tests literal presence only. Source hashes and locators must be independently verified.
- zones define columns in display order with id, label and optional membrane boolean. Columns are schematic compartments, not anatomical boundaries.
- nodes have id, labels (authorized strings), type, zone and optionally identity, species, state and transmembrane. Types are protein (ellipse), gene (square corners), complex (double outline), receptor, process and other (rounded). Use transmembrane=true for a documented membrane receptor. A membrane band is not a depiction of molecular orientation.
- edges have id, from, to, kind and certainty. Supported kinds: activation (solid tip), inhibition (stop), binding (plain line), transport (open arrow), modification (diamond at target). The transport endpoints need the same identity in distinct zones. Store specific modification details in the evidence and caption. Supported statements use certainty "supported", tentative statements "proposed" (dashed). Binding endpoint order has no directional meaning.
- layout maps every node ID to exactly label and row. Rows start at 0 and end at 19. Keep one entity per cell. Connect only aligned cells; the helper rejects crossings, occlusions, duplicate segments, and self-loops. Move relevant nodes together or use a custom route. Optional font defaults to DejaVu Sans and dpi to 180 (72–600). SVG labels remain live, so carry the font requirement forward.
- A patch contains base equal to audit.json's base and changes like [{"id":"A","field":"row","before":0,"after":2}]. Only row and approved label changes are accepted. Review route consequences. A change to the scientific record requires a new evidence review and version, not a style patch. A single run needs an empty destination. For replay run python pathway.py model.json layout.json ../replay from the generated folder.

## Optional archive and export audit

If a paper does not define localization, a nonbiological layout zone may use {"id":"left","role":"layout","label":"Regulator"} without evidence. Allowed layout titles are Input, Target, Partner, Regulator, Output, Context, Mediator, Effector, Upstream and Downstream. These cannot serve as transport compartments. For specifically supported phosphorylation use kind "phosphorylation". Its diamond legend must not be mixed with generic modification diamonds.

For independent verification add file (relative to archive_dir), sha256 and format to each source. Use html-figures for native HTML figure elements or text-lines for a UTF-8 evidence transcript. Add section (one-based figure occurrence or line number) to each evidence object. Use exact excerpts after normalizing HTML whitespace. Verify that the occurrence really corresponds to the paper's printed figure number. Retain the primary reference and page or panel locator. For a transcript the digest authenticates the transcript only.

Run python scripts/check_export.py reviewed-model.json archive_dir build-v1 from the Skill directory. This checks the supplied archive, ledger, labels, draw.io endpoints, geometric containment, selected SVG path coordinates and uncertainty markings. It targets the helper's native output, before external editor transformations. It does not read images inside HTML, infer entailment or prove publication quality. Retain captions, provenance and visual checks. Missing source archives should be reported as unverified; never invent hashes.

## Layout and regression review

The literal auto in place of layout.json keeps reviewed zones and uses the first approved label. Cross-column edges force shared rows. A bounded search tries placements that avoid collisions, up to 4000 attempts, at most 20 row groups. It can handle aligned branches and rectangular feedback loops. It cannot invent compartments, introduce bends or solve arbitrary graphs. If it fails, use explicit rows or another vector layout and document any unchecked properties. Never delete an edge to obtain a fit.

For stricter verification retain the reviewed originals separately:

    python scripts/check_export.py reviewed-model.json archive_dir build-v1 approved-layout.json
    python scripts/check_export.py reviewed-model.json archive_dir build-v2 approved-layout.json changes.json

Use the second command only for an edited version. It reapplies the original request and checks endpoints, uncertainty, display labels, zone labels, series colors, audit hashes and edit scope. It decodes the PNG and PDF, checks DPI, page size and fonts and flags large differences in blurred RGB renders. The 0.25 threshold is a local warning heuristic, not an official score. Check small symbols manually. A dash instead of archive_dir skips only the archived source check. The verifier targets native exports only; editor reserialization may alter IDs and hashes. Use Python 3.10+, Matplotlib 3.7+, Pillow 10+ and PyMuPDF 1.24+ for the full workflow.

## Editing layers

The draw.io source separates Regions, Relations, Entities and Annotations. Keep all visible for final export. Endpoint bars are edge children and use an axis-specific offset. After a direction change regenerate from the ledger. Mixed protein and gene diagrams include shape keys. The bundle command stages files beside the destination, leaving a .partial- directory for diagnosis if rendering fails. Deliver only the completed folder.

# Intermediate contract and scene

These are helper formats; the case output_contract takes precedence.

contract.json:
- sources: [{id, text, path?, sha256?}]. Read actual source contents. If recording a path/hash, compute and verify it from that file; the current validator does not check file hashes.
- claims: entity or relation entries with unique id, required boolean, reviewed boolean, evidence [{source, quote, locator}]. Quote must be an exact nonempty substring; locator identifies page, section, paragraph or figure. Quote matching cannot prove entailment.
- entity claim: {id, kind:"entity", entity:"A", labels:["Protein A", "A"], evidence:[...], required:true, reviewed:true}. Approved aliases must be justified by the source/task, not fabricated to let an edit pass.
- relation claim: {id, kind:"relation", source:"A", target:"B", predicate:"activation", evidence:[...], required:true, reviewed:true}. Supported predicates: sequence, activation, inhibition, association. Preserve order even for association to keep IDs stable; association is visually undirected.

scene.json:
- width,height: positive canvas units, maximum 10000; title optional.
- nodes: [{id,claim,label,shape:"entity"|"process",color:"#e7f0f7",fontSize:18,x:30,y:60,w:140,h:70,group?}]. Entity is ellipse; process is rounded rectangle. IDs start with a letter, then letters/digits/_/-, and must not begin legend-.
- edges: [{id,claim,source,target,predicate,points:[[170,95],[240,95]]}]. First/last points must attach to node boundaries; ellipse ports must be cardinal. At least two points, orthogonal segments, no repeated adjacent points and no route through any node interior.
- legend: [{predicate:"activation",label:"activation"}, ...]. Include each used predicate with its exact label. Reserve 180 canvas units per legend entry plus 25 margin. Nodes/groups end at least 60 units above bottom. Manually review routes against the legend too.
- optional groups: [{id,label:"Panel"|"Workflow"|"Evidence",x,y,w,h,color}]. Neutral visual panels only. A node's group adds geometric containment checking with a 32-unit header; it does not encode scientific membership. Do not use these for organelles or biological compartments without extending source-bound semantics.

Patch format:
{base_sha256: digest(scene), operations:[{collection:"nodes",id:"A",field:"label",before:"Protein A",after:"A"}]}

Import digest from scripts/schematic.mjs to compute the canonical hash. Allowed collections nodes/edges/groups; allowed fields label,x,y,w,h,color,fontSize,points. Every operation must have the exact current value and a genuine change. A geometric move generally needs matching route endpoint updates in the same patch. Input is cloned; invalid final states fail without altering the original. New names must already be source-approved. The caller must independently check that the patch implements the work order; an allowlisted patch can still be the wrong requested edit.

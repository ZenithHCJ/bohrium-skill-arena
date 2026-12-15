**Load When Mode** · 仅网格 / 密集端口重排读。

## Grid-based first delivery

For a wide schematic use a separate line `* 1.2` in the quick plan to enlarge all text with collision checks (range 1 to 1.5). Keep captions short and inspect the whole page at intended size. Put precision, model and measurement evidence on the correct page even when the methods span several pages.

Separate physical devices from sample states, measurements and logical decisions. Use state for a material condition, junction for a documented connection, and boxed_cylinder or boxed_collector for narrow marks whose terminals otherwise look detached. Use ^ x y Section name for a larger section heading. Mark inferred states and the proxy used to estimate them explicitly. Distinguish operating values from nominal ratings.

Existing editable original? Use [scoped edits](revision.md). For a NEW diagram from a paper use the fast path here first. PyMuPDF only. No Python authoring needed. Let J be the work directory containing original.pdf and case.json. Override defaults with --source FILE --case FILE --dest DIR for other locations. These commands are relative to the skill:

1. For long papers locate pages with python scripts/quick.py find J "Figure 1" "Methods". Then python scripts/quick.py scan J 2-5 7 writes J/pages/p2.png, p2.txt etc. Inspect the actual picture, caption and methods. The search is literal, so images and ligatures can evade it.
2. Write only J/plan.txt (UTF-8). Example syntax for a fictional source:

~~~
! Water quality review
@ p2 Fig 1 inlet
a tank 0 0 Reservoir | 1 L
b meter 1.6 0 Meter | Range unknown
c gate 3.2 0 Within limit?
d milestone 4.8 -1 Retain
e stop 4.8 1 Hold
flow a b
data b c
accept c d
reject c e
= c d e
? The meter range was not specified.
+ Reconstructed the measurement and both outcomes.
~~~

3. python scripts/quick.py build J writes draft1/view.png and files/result.json with source hash, node/edge evidence, checks and limitations. Inspect view.png against evidence. Fix warnings in plan and rebuild into the next draft. After visual and source verification run python scripts/quick.py complete J to deliver only figure.svg, figure.drawio, figure.pdf, figure.png and result.json in J/out. Use partial instead if incomplete and state limits with ?. For a different schema adapt the intermediate files to the actual contract.

Plan rules: @ sets evidence for all subsequent objects. id symbol x y label with optional extra lines separated by space | space. Grid 144 × 110 pt, leave 1.6–2 units between neighbors. Use symbol:T/B/R/L to prefer a label side. Use % x y annotation or % x y [id] value. Paths are kind id id ... and allow x,y bends. Use flow recycle waste control data mount nextStep accept reject retry option or define $ custom #123456 first. Use = id target1 target2 to independently check direct outcomes (optional). Use ~ 2 short exact excerpt for optional page matching. Use gate only with accept and reject/retry, step for multiway categories. Mark decisions, normal continuation, inputs, method, quantities, outputs and cases excluded. No extra graph needed for ordinary routes.

Marks include input, tank, cylinder, pump, compressor, valve, meter, filter, separator, stirred, roller, sensor, gauge, supply, channel, chamber, cell, membrane, nozzle, packed, plate, camera, led, logger, probe, transducer, joint, exchanger, detector, dataset, step, gate, milestone, stop. Append _90 for rotation. Use short unique IDs like p1 rather than a reserved path keyword such as pump. For other marks or workflows continue below.

Check each branch against the source before the first build. For alternative modes use separate labels and mark shared hardware. For exploded views distinguish order from flow. For classification trees put counts, units and scope on each branch or output. Reconcile totals within each population and list unclassified cases. Distinguish estimated quantities and measured points. Quick mode can offset shared schematic legs by 14 pt with a log entry. Use the original optics or scene workflow for fixed physical ports.

For existing editable files go straight to [scoped edits](revision.md). For a new non-optical apparatus or research route read [compact plans](grid.md) first. Run python scripts/flow.py plan.txt original.pdf fresh_work case.json for editable SVG and draw.io, PDF, PNG and a partial result.json draft. No installation beyond PyMuPDF needed. Check the real source figure visually alongside its methods. Map each arrow to its physical carrier or dependency and each outcome to its source. Do not join interchangeable configurations or serialize parallel work. Inspect warnings, adapt the draft to the original contract and deliver only requested files. For missing dependencies or special layouts use the workflows below.

For a research roadmap with stages use [automatic dependency layout](grid.md#automatic-stage-layout) to compute parallel ranks from a ledger. For compact-plan deliveries check the edited manifest and the four exports with scripts/delivery.py before handing off.

For binary questions add a single line `: Yes | No` to quick plans to auto-label all gate accept/reject exits. Verify the actual question polarity. For a documented disjoint partition add `& batch 100 75 25` to verify a named total against its parts. This only checks arithmetic. Never invent missing counts to close a discrepancy. Use ? for genuine unexplained gaps. Confirm page references separately for each parameter when a description spans pages.



# Compact diagram plans

## Automatic stage layout

Set top-level "display":["method","output","criterion"] to show multi-line stage details below each mark. Choose among goal, input, method, output and criterion. Keep each phrase short. The example illustrates parallel work, a two-input decision and different outcomes. Use explicit xy overrides for asymmetric dependencies. If the source contains independent examples, indicate their role with a separate heading or panel. Never connect them as prerequisites merely to satisfy a layout. For a large multi-panel review with explanatory paragraphs consider the [scene format](advanced.md) with multi-line labels.

Run python scripts/roadmap.py examples/stages.json examples/stages.txt trial to try the bundled fictional record. For live work replace both inputs and append case.json if provided. Use a fresh extensionless work name. Each stage has id, type, label, goal, method, input, output, region. Each link lists source, target, kind and evidence location. Use gate with criterion for a documented decision. Use join AND for all prerequisites or OR for alternatives. The script ranks stages by longest incoming dependency and centers parallel branches. It writes trial.plan.txt beside trial and includes stages in the draft. Inspect crossings and labels. Override a stage with "xy":[2,1] or add top-level "bends":{"a>b":"1,2 3,2"} to guide a return. Retry links do not constrain forward ranks. Rebuild into a fresh folder.

## Delivery preflight

For selectable PDF text put one physical page number, a space and a short exact excerpt per line in refs.txt. Run python scripts/passages.py original.pdf refs.txt passages.json. It checks normalized whitespace and NFC only. Check repeated matches manually. Map the verified passages to statements in the requested source fields. Inspect graphical regions separately. A quotation alone cannot prove the direction of a line.

For the standard four-export draft run python scripts/delivery.py case.json original.pdf plan.txt work delivery after copying reviewed artifacts. It compares top-level fields, case ID, standard graph records, artifact bytes and native render checks. Read all warnings. It cannot infer nested schemas or verify meaning. For a different contract follow the actual schema and use check_optics.py work original.pdf plan.txt on the intermediate files. Include evidence for numeric tags even if a custom contract omits the evidence file. Never silently drop an unsupported field.

## Manual layout

Use % 1 2 [unit_id] 25 mm for a measured value. The renderer prefixes the owner's visible label, even if the annotation moves near another instrument. Use unique labels and check the text still fits. For each measurement review the methods AND acquisition sections for sampling count, interval, repetitions and configuration. Keep capacity, operating point, and sampled values separate. Report missing quantities without guessing. For uncertain unit conversions use the parameter workflow in SKILL.md. Keep gauge vs absolute pressure separate. Do not equate standard and actual volume flow.

Additional symbols include cylinder, feed (feedthrough), bellows, resistor, plate, supply, pitot, transducer, window, collector, camera and packed. Rotate any mark clockwise using _90, _180 or _270, e.g. valve_90:R. Tags can move up to 24 points for clearance. Check any tag whose x,y differs from requested in evidence.json. For dense systems keep separate lanes for shared versus alternative configurations. Use distinct IDs for repeated views of one physical device and list that mapping explicitly. Match every legend dash, arrow and color to the correct path.

Run python scripts/flow.py plan.txt original.pdf fresh_work [case.json] with PyMuPDF. It emits figure.svg, figure.drawio, figure.pdf, figure.png, evidence.json and a PARTIAL result.json draft. Inspect the PNG, review evidence, change the draft to the actual schema, record edits and limitations, then copy only requested files. The checker compares native geometry and preview pixels. It cannot validate a scientific claim.

Example for hypothetical source page 1:
~~~
! Reuse circuit
@ p1 Fig A upper loop
feed tank 0 0 Supply
p pump 1 0 Transfer
s separator 2 0 Split
r tank 2 1 Recovered
z tank 3 0 Residue
flow feed p s r
waste s z
recycle r 0,1 feed
? Routing schematic only
~~~
A line starting @ assigns evidence to ALL subsequent nodes, tags and paths until changed. Cite physical PDF page and actual panel or paragraph. Use ? for caveats. Node syntax is id symbol x y label with optional symbol:T/B/L/R for preferred label side. IDs start with letters, avoid color names. Grid spacing 144 × 110 points, decimals allowed. Use wider spacing for long labels. Path syntax is kind id id id with optional x,y bends between IDs. Keep bends within node extent. Use % x y short annotation and $ custom #123456 for custom kinds. Inspect warnings, separate shared tracks and offset return lines. A crossing is not a junction.

Equipment symbols include tank pump stirred roller compressor valve filter membrane exchanger meter sensor logger scope chamber vacuum gauge channel separator nozzle stage probe joint cell input. Use flow for physical transfer, recycle for a return, control for actuation, data for readout, waste for discharge, mount for support→mounted part, option for alternatives only with an explicit configuration annotation. Differentiate replacement from simultaneous operation. Check if labels give pressure type, range, units or a setting. Keep conflicting claims distinct with locations.

Research route example (synthetic):
~~~
! Review sequence
@ p1 Methods
a dataset 0 1 Input
b step 1 0 Inspect
c step 1 2 Compare
d gate 2 1 Both pass?
e milestone 3 0 Release
f stop 3 2 Hold
nextStep a b d
nextStep a c d
accept d e
reject d f
~~~
Name each operation and its output. Use numbered labels where order matters. Show AND versus alternatives in labels, criteria on gates, named endpoints for rejected work. Use retry for documented feedback. nextStep, accept and reject must form a DAG. Never add a missing threshold, branch or retry. Use step and note unknown outcomes if only one side is supported. Record inputs, method, output, decision evidence and dependencies per stage in the requested fields. Separate the authors' examples from mandatory steps. Verify a forward and rejected trace against the text.

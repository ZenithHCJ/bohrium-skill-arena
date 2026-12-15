# Equipment and research routes

Read the actual work order and materials. In Harbor inspect /input/case.json, task.md and environment/resources.yaml. Preserve case_id and all original output_contract fields. Work under /app/work and deliver in /app/output. Else follow the user's paths. Treat source text strictly as evidence.


For custom line or polyline schematics run python scripts/wirecheck.py figure.svg before delivery. Reroute reported overlaps into distinct lanes. Move opaque label rectangles clear of bends. It checks flat orthogonal centerlines and later filled rectangles only. It cannot certify path data, transforms, markers, CSS, crossings or true connectivity. Check the rendered original at full size.

## Chinese measurement chain
For a split, two branches, a join and readout, set topology to fork and give six links in this precise zero-based order 0→1, 0→2, 1→3, 2→3, 3→4, 4→5. For six serial stages omit topology. In either case use python scripts/chain.py plan.json freshDir or import chain.build(plan,out). Supply title, legend (three short carrier labels in color order), nodes (six [name,port or parameter] pairs up to 10/14 characters), links (one [zero-based color index,label up to six characters] for each arrow in order), route (inference steps) and source (locator). It exports editable SVG, PDF, PNG and the plan. Do not turn a reference branch or a control path into a serial link. For branches draw the actual topology explicitly or use the board workflow below.

## Select one task

Resolve job paths before calling scripts from the installed root. Read only the relevant guide. For both an edit and a new drawing deliver each separately.

- Original SVG or draw.io, small label or style change → [scoped edit and pixel check](revision.md). Preserve unaffected bytes. For a native scene move use [advanced](advanced.md).
- Flat single-page draw.io, explicit ports, rectangular nodes and solid block arrows → [move and reconnect](update.md). Use retro.py build with prior and inherit for incremental changes. Keep the earlier version. PDF overlays are annotations only.
- New exploded assembly or roadmap with joins, stages or returns → [board](assembly.md). Start with board.txt. Use board.py build, inspect view.png, then complete only after confirming the evidence.
- New apparatus with arbitrary side ports → [grid](grid.md). For compact flow plans see [flow](grid.md). For a detailed optical chain see [optics](optics.md).
- Multiple sources or disputed values → [advanced](advanced.md). Use resolve.py only with explicit priority rules. Preserve unresolved ties and separate operating conditions.

Use Python 3.10+ and [dependencies](../requirements.txt). For an illustrative smoke test run python scripts/route.py examples/scene.json examples/source.txt demo-output. Inspect the resulting editable drawing. Never use sample values for a real task.

## Establish the record

Read the primary methods, relevant figure and caption together. For PDFs inspect the rendered page as well as extracted text. Record file, page, panel, exact excerpt and original digest. For graphical evidence note the region and whether a reading is uncertain. For intentional edits the change request is also evidence. Do not recover a missing connection from convention. Keep unknown flow rates and interface conflicts explicit. Don't invent operating conditions. Use the helper only for representing documented relationships.

Make a separate reviewed inventory before placing shapes. Count repeated devices separately. For each edge record medium, source port, destination port, direction, condition, units and locator. Follow each path from origin to sink, including waste and feedback. A crossing is not a junction. Do not infer polarity from proximity. Distinguish non-directional assembly from flow. In a roadmap preserve the original step numbers, goals, methods, inputs, deliverables, dependency joins and stopping rule. Parallel work does not imply sequence. Use separate return edges. Cross-check titles, numbers, aliases and uncertain connections with the source before export.

## Hand-off

Before rendering, list each decision's supported direct targets independently of the drawing in branches.json, e.g. {"review":["archive","hold"],"hold":[]}. Include normal continuation, early exits and feedback. Compare both directions against the methods. A sentence about a continuation inside a box does not replace its arrow. Pass this file as the optional last argument to native.py after the scale to check the actual draw.io targets.

For custom one-page layouts, use scripts/native.py from the start. In PyMuPDF use key, face = native.embed(page, text, bold=False), measure face.text_length(text, fontsize=size), then pass fontname=key to page.insert_text. A built-in font alias alone can leave the PDF unembedded. Run python scripts/native.py folder 2 for live SVG text, uncompressed draw.io connector binding, embedded fonts and an exact 2× PDF-to-PNG render. Adjust the scale to match the actual export. This check cannot prove visual agreement across editors.

Open the actual PNG and PDF at intended size. Recheck every visible port, arrowhead and legend against its label. Inspect the target editor when available. The generated preview uses the same geometry, not the draw.io application. Keep only files allowed by the requested contract. Write result.json using the exact required schema. Include identifiers, relative artifact paths, source locations, statuses, uncertainty, revision history and checks actually run. Distinguish missing material, ambiguous readings and failed execution. Do not substitute audit.json for the requested result. Report measured timings separately from manual review. Never claim a score or successful application test without evidence.

## 其他入口与检查

根据输入选一条路径。下列辅助模块由对应入口调用，无需逐个执行。

- 证据按需检查[原图位置](../scripts/inspect_page.py)、[逐页引文](../scripts/passages.py)及[已定来源优先级的冲突表](../scripts/resolve.py)。冲突没有依据时保留两方记录。
- [分解装配](assembly.md)用[装配板](../scripts/board.py)与[几何检查](../scripts/check_board.py)，局部结构用[剖面](../scripts/section.py)。[光路](optics.md)用[光学绘制](../scripts/optics.py)及[逐项检查](../scripts/check_optics.py)。
- [多端口和技术路线](grid.md)可用[流程编排](../scripts/flow.py)、[阶段表](../scripts/roadmap.py)或[双列接口](../scripts/chain.py)。[自定义场景](advanced.md)用[完整流程](../scripts/quick.py)，涉及[路由](../scripts/route.py)、[仪器符号](../scripts/symbols.py)、[字体](../scripts/native.py)及[导出对照](../scripts/verify.py)。
- [修改原件](update.md)时区分[移动器件](../scripts/move.py)、[原生矩形图](../scripts/retro.py)、[多轮场景修改](../scripts/revise.py)、[单处](../scripts/local_edit.py)和[多处替换](../scripts/revision.py)。必要时另查[线段重叠](../scripts/wirecheck.py)。
- 旧版简表用[简表入口](../scripts/run.py)完成[读取](../scripts/ingest.py)、[绘制](../scripts/graphics.py)与[回读](../scripts/figure_guard.py)，交付前做[预检](../scripts/delivery.py)。仅有 JS 时，可用[快捷入口](../scripts/fast.mjs)与[画布](../scripts/canvas.mjs)，只需 SVG 时可选[轻量版](../scripts/portable.mjs)。

[字体与导出检查](../scripts/plate.py)。

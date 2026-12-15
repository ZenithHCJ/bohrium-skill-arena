

# 实验装置图与技术路线图

## Windows 或只提供 JavaScript 的会话

若支持进程内 Node.js，直接在 JavaScript 工具中动态导入[快速入口](scripts/fast.mjs)，一次调用即可生成和回读，不需要 Shell、Python、安装包或外网。路径以当前工作区为准，其他安装位置改用本文件旁的 scripts/fast.mjs。把示例换成原始材料中的实际值。

~~~js
const {run}=await import("./.codex/skills/apparatus-route/scripts/fast.mjs")
console.log(run({title:"装置",source:"论文图号",route:"测量路径",wiring:[["信号源","采集端","信号"],["采集端","终端","数据"]]}))
~~~

三元组依次为起点、终点、载体。最多 10 节点、15 边、三类载体，交叉无点即不连接。可选 placement 给出全部名称以重排。一次写入 delivery 下的可编辑 figure.svg、同像素 figure.png、位图版 figure.pdf 和 connections.json。无需额外渲染。 自动读取 Windows 本机中文字体。其他环境可在对象中传 fontPath 指向有权使用的中文 TrueType 字体。 仅写新文件。若运行环境拒绝启动子进程，不要重试或修改安全策略。内部依赖见[文件处理](scripts/canvas.mjs)。

## Python 及复杂情况

无中文字体且只要 SVG 时用 [portable](scripts/portable.mjs) 的 draw({title,source,route,wiring})，返回 svg 和 links。

对照装置图和方法段，先确认每个端口传递的是样品、控制还是读数。原图有分流时列出实际边，不要依据阅读顺序补线。图稿已有 SVG、draw.io 或要求移动原件时直接用[原件操作](references/revision.md)。

分支和回路用显式 edges。只改变布局时传 order，例如四节点用 [1,3,2,4]。原编号保持不变，按新位置重算所有端点。用 connections.json 对照图注逐边确认流向。缺边、孤立子图或不清楚的载体不能自动推断。

wiring 可直接给三列数组，每行是起点名、终点名、载体。首次出现顺序决定节点编号，排列顺序用 placement 给出完整名称清单。

[字段转换](scripts/ingest.py) 支持以下中文键，勿与对应英文键重复。标题 → title、来源 → source、论文 → paper、目录 → folder、连线 → wiring、排列 → placement、路线 → route。

从[简短输入示例](brief.json)复制需要的字段，按实际材料改写。在一次调用中生成并检查常规交付物。使用新的工作目录。

~~~sh
python scripts/run.py /path/to/brief.json /path/to/fresh-run
~~~

4–10 个节点按清单顺序在两行折返布局。nodes 用“名称/附注”。legend 最多三项。edges 每条按起点、终点、图例序号排列，全部从 1 起算。仅串行链可把 edges 换为 carriers，例如四节点顺序链用 [1,1,2]。工具安排独立通道、错开上下端口，核对端点和箭头。route 写一条已确认的分析或依赖路径。检查交叉处有无歧义，复杂装配使用详细模式。不要沿用旧 chain.py 的 0 起算约定。

输入中的相对路径按 brief 所在位置解析。示例为虚构数据，不能作为任务答案。常规输出在 files 下，包括 figure.svg、figure.pdf、figure.png。run.json 保留状态、时间、来源与复核项。遇到非标准输入或局部修订时查[详细模式](references/workflows.md)。依赖、证据和交付要求见[运行说明](#操作细节)。

从其他目录调用时，使用本文件所在目录下的 scripts/run.py 绝对路径。仅交付实际生成的文件。先打开 run.json 核对 review 和 artifacts。结构通过仍需说明尚未验证的事项。

在 Harbor 环境先读 /input/case.json、task.md、environment/resources.yaml 和实际材料。从 /skills/weekly-skill 调用脚本，在 /app/work 工作。按 case_id 和原始 output_contract 单独编制 result.json，将约定文件放入 /app/output。未验证的事项逐条披露，失败时只交可信的部分。运行日志不替代任务结果。


## 按需查阅

[依赖](requirements.txt) · [任务边界](SUBMISSION.md) · [故障排查](#操作细节)

原图与装配指南　[advanced](references/advanced.md) · [assembly](references/assembly.md) · [flow](references/grid.md) · [grid](references/grid.md) · [optics](references/optics.md) · [revision](references/revision.md) · [scene](references/advanced.md) · [update](references/update.md)

示例输入　[optics](examples/optics.txt) · [scene](examples/scene.json) · [source](examples/source.txt) · [stages](examples/stages.json) · [stages](examples/stages.txt)

生成与复核　[run](scripts/run.py) · [graphics](scripts/graphics.py) · [figure_guard](scripts/figure_guard.py) · [wirecheck](scripts/wirecheck.py) · [verify](scripts/verify.py) · [delivery](scripts/delivery.py) · [inspect_page](scripts/inspect_page.py)

装配与光学　[board](scripts/board.py) · [check_board](scripts/check_board.py) · [optics](scripts/optics.py) · [check_optics](scripts/check_optics.py) · [symbols](scripts/symbols.py) · [native](scripts/native.py) · [section](scripts/section.py)

管线与路线　[chain](scripts/chain.py) · [flow](scripts/flow.py) · [route](scripts/route.py) · [roadmap](scripts/roadmap.py) · [passages](scripts/passages.py) · [quick](scripts/quick.py) · [resolve](scripts/resolve.py)

原图编辑　[local_edit](scripts/local_edit.py) · [move](scripts/move.py) · [retro](scripts/retro.py) · [revise](scripts/revise.py) · [revision](scripts/revision.py)


## 操作细节

# 使用与复核

用 Python 3.10+ 和 requirements.txt 所列依赖。常规绘图只需 PyMuPDF；演示文件通过 python-pptx、Pillow 与 PyMuPDF 处理，Office 渲染需要可用的 LibreOffice。仅在获准且缺少依赖时安装。没有渲染器时保留可编辑稿并记录待导出。脚本基于已审阅的内容计划，不替代对原始论文的阅读。使用者提供获准使用的素材与模板。

可选 folder 指向一个材料目录。只识别当前层的 PDF 和 PPTX，忽略 Office 临时文件。单篇 PDF 可自动配对。新建时识别唯一模板，局部编辑时识别唯一原稿。迁移时模板文件名可为 target、template、模板或目标模板，剩余唯一 PPTX 作原稿。存在歧义时显式提供路径，不根据日期猜测。

指定输入角色，避免把校样当作证据。paper 是 PDF，input 是待修改的原件，template 是目标模板。读取论文先核对摘要、方法、结果、正文图表和限制。图表冲突需要比较样品、分母、单位、误差定义和条件。引用位置在 source 或各页定位字段中给出。

可选 anchors 是 [物理页, 短原文] 的数组，提供 paper 后核对字串。图像或公式未匹配须目视核查。可选 facts 是 [来源标识, 指标, 条件, 单位, 十进制数值, 精确定位] 的数组。相同指标、条件和单位出现多个不同值时，保留所有记录，检查原表后填写 conflict_note 说明决定和未决项。不同单位先独立换算核对。脚本无法识别未录入的冲突，不能证明引文支持结论。

输出目录必须不存在。run.json 是工作记录，状态 started 表示尚未完成，failed 表示失败，review_required 表示需要复核。失败或不完整不计作成功。首轮留档后在新目录重跑。脚本计时不含 Agent 理解、编写计划或返工时间。比较效果时用同一输入、环境和预算，分别记录每次实际加载、运行和交付。不能用脚本耗时代表整体节省。不要将论文、示例输出或私有材料打进 Skill。


# 交付前排查

分支和回路用显式 edges。只改变布局时传 order，例如四节点用 [1,3,2,4]。原编号保持不变，按新位置重算所有端点。用 connections.json 对照图注逐边确认流向。缺边、孤立子图或不清楚的载体不能自动推断。

若未找到文件，从 brief 所在目录核对相对路径。来源数值不一致时按条件和单位分组，保留双方页码。无法核实时移除争议结论并记录原因。不要覆盖源文件。修复后换新目录重跑并查看 run.json 的 review。

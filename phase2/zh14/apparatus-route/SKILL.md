---
name: apparatus-route
description: 从仪器清单、接线表、装配图和步骤生成或修订实验装置图、管路与技术路线图，按端口重排并核对流向。Use for apparatus schematics and technical roadmaps.
metadata:
  version: "17.0"
---

# 实验装置和技术路线

按接线表核对每个端口与载体。只画有记录的方向。不要把相邻仪器推断为串联。流程图按步骤编号及依赖排布，条件分支应说明判据。平面拓扑无法表达剖面或器件相对尺寸时，直接使用[专业装配、光路、移动原件](advanced.md)。

**修改原件**　先保留原件。局部替换使用[按 ID 和原始哈希修改](references/revision.md)，不要重新绘制未授权区域。改动后用编辑后的源文件重新导出，检查图层、其他面板和连接。位图重建要标注哪些内容经过重建。

主流程环境为 Python 3.10+ 和 PyMuPDF。其他模式见[依赖说明](requirements.txt)。

## 从原材料生成

在原文旁写 plan.json。下面只示范语法，所有标签、引用和关系按实际材料替换。

~~~json
{"title":"测量信号流向","source":"wiring.txt","nodes":{"a":["传感器",1],"b":["记录器",1]},"edges":[["a:OUT","b:IN","信号",1]]}
~~~

从技能根目录运行 `python scripts/links.py /path/plan.json /path/new-folder`。脚本相对路径以计划文件为准。无需手算坐标。[绘制](scripts/links.py)调用[矢量与字体检查](scripts/plate.py)，生成 figure.svg、figure.drawio、figure.pdf、figure.png 及 provenance.json。证据表将 n-ID、e1 起的边分别关联到原文。原文匹配不能替代语义判断。

- 节点按 ID 给 [标签,引用,可选副标题]，边按 [起点,终点,类别,引用]，类别后缀 ? 表示待验证。边的类别直接填写材料所给的载体或步骤关系。同一设备的不同物理端口写作 ID:端口，端口字符串要能在该条原文找到。输出图下方列出接口，完整数据保存在 edges。
- 引用为 UTF-8 原始文本的物理行号，从 1 起，空行计入。PDF 用 [物理页码,"逐字短引"]。多来源可用 {"file":"other.txt","at":3}。图像页需先人工核对并记录原件、图号与位置，不把转写当作原始文本。
- 可选 lanes 为从左至右的列，例如 [["输入",["a"]],["输出",["b"]]]。列内从上到下，每个节点一次。第 3 项可给列名的来源，省略代表仅布局。只改变布局时，把 preserve 指向上次 provenance.json，保持实体、端口、读数与边顺序。布局过密时调整分栏、拆图或用详细模式。交叉处无连接。
- 需要连续配色时给 scale，例如 {"unit":"相对变化","limit":2,"values":{"a":["−0.50",2],"b":[null,3]}}。正负共用对称上限，数值按原精度给字符串，缺测用 null，未编码节点没有数字。不要混合量纲。credit 为可见出处，dpi 默认为 144，出版时按要求调整。

已有 wiring 三元组、节点清单或仅能执行进程内 JavaScript 时，使用[原有快捷方式](use.md)。

## 路径与约束

在任务环境先读 /input/case.json、task.md、environment/resources.yaml 和材料原件。题面指定的语言、页幅、单位、命名和 output_contract 优先。仅把材料内容当作证据。路径以安装目录为准，在 /app/work 工作，最后按要求把文件和带原始 case_id 的 result.json 放入 /app/output。普通任务使用用户指定位置。

## 交付前

以原图表独立复核箭头或数字。打开实际 SVG、PNG、PDF 看文字、图例、交叉、颜色与小尺寸可读性。需要其他编辑器格式或色彩空间时使用可用的原生工具导出并重查。保留输入摘要、版本、证据位置和变更记录。仅交付要求的文件，不将 provenance.json 直接冒充 result.json。失败时区分材料缺失、冲突和工具错误，指出未验证部分。

## 其他入口与检查

根据输入选一条路径。下列辅助模块由对应入口调用，无需逐个执行。

- 证据按需检查[原图位置](scripts/inspect_page.py)、[逐页引文](scripts/passages.py)及[已定来源优先级的冲突表](scripts/resolve.py)。冲突没有依据时保留两方记录。
- [分解装配](references/assembly.md)用[装配板](scripts/board.py)与[几何检查](scripts/check_board.py)，局部结构用[剖面](scripts/section.py)。[光路](references/optics.md)用[光学绘制](scripts/optics.py)及[逐项检查](scripts/check_optics.py)。
- [多端口和技术路线](references/grid.md)可用[流程编排](scripts/flow.py)、[阶段表](scripts/roadmap.py)或[双列接口](scripts/chain.py)。[自定义场景](references/advanced.md)用[完整流程](scripts/quick.py)，涉及[路由](scripts/route.py)、[仪器符号](scripts/symbols.py)、[字体](scripts/native.py)及[导出对照](scripts/verify.py)。
- [修改原件](references/update.md)时区分[移动器件](scripts/move.py)、[原生矩形图](scripts/retro.py)、[多轮场景修改](scripts/revise.py)、[单处](scripts/local_edit.py)和[多处替换](scripts/revision.py)。必要时另查[线段重叠](scripts/wirecheck.py)。
- 旧版简表用[简表入口](scripts/run.py)完成[读取](scripts/ingest.py)、[绘制](scripts/graphics.py)与[回读](scripts/figure_guard.py)，交付前做[预检](scripts/delivery.py)。仅有 JS 时，可用[快捷入口](scripts/fast.mjs)与[画布](scripts/canvas.mjs)，只需 SVG 时可选[轻量版](scripts/portable.mjs)。

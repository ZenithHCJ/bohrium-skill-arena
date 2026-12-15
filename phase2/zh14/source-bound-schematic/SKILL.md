---
name: source-bound-schematic
description: 从论文图注、数据和原始 SVG 或 draw.io 生成或局部编辑科研示意图，核对标注、流程方向与图例。Use for scientific schematic creation and edits. 统计作图和专门的仪器装配另选对应工具。
metadata:
  version: "2.0"
---

# 科研示意图生成与编辑

先读原图和图注，区分关联、顺序和有根据的因果。只有版面分栏时省略栏的来源。包含关系应有独立依据，不能靠颜色暗示。统计数据不要从低清位图反推。

**修改原件**　先保留原件。局部替换使用[按 ID 和原始哈希修改](references/revision.md)，不要重新绘制未授权区域。改动后用编辑后的源文件重新导出，检查图层、其他面板和连接。位图重建要标注哪些内容经过重建。

主流程环境为 Python 3.10+ 和 PyMuPDF。其他模式见[依赖说明](requirements.txt)。

## 从原材料生成

在原文旁写 plan.json。下面只示范语法，所有标签、引用和关系按实际材料替换。

~~~json
{"title":"按记录先后核对两路读数","source":"record.txt","nodes":{"a":["读数甲",1],"b":["读数乙",1]},"edges":[["a","b","sequence",1]]}
~~~

从技能根目录运行 `python scripts/links.py /path/plan.json /path/new-folder`。脚本相对路径以计划文件为准。无需手算坐标。[绘制](scripts/links.py)调用[矢量与字体检查](scripts/plate.py)，生成 figure.svg、figure.drawio、figure.pdf、figure.png 及 provenance.json。证据表将 n-ID、e1 起的边分别关联到原文。原文匹配不能替代语义判断。

- 节点按 ID 给 [标签,引用,可选副标题]，边按 [起点,终点,类别,引用]，类别后缀 ? 表示待验证。边可用 sequence、activation、inhibition、binding、association、transport、modification 或 effect。含义依次为顺序、激活、抑制、结合、关联、转运、修饰或一般影响。positive 和 negative 分别表示无向正相关和负相关，不能代替激活或抑制。
- 引用为 UTF-8 原始文本的物理行号，从 1 起，空行计入。PDF 用 [物理页码,"逐字短引"]。多来源可用 {"file":"other.txt","at":3}。图像页需先人工核对并记录原件、图号与位置，不把转写当作原始文本。
- 可选 lanes 为从左至右的列，例如 [["输入",["a"]],["输出",["b"]]]。列内从上到下，每个节点一次。第 3 项可给列名的来源，省略代表仅布局。只改变布局时，把 preserve 指向上次 provenance.json，保持实体、端口、读数与边顺序。布局过密时调整分栏、拆图或用详细模式。交叉处无连接。
- 需要连续配色时给 scale，例如 {"unit":"相对变化","limit":2,"values":{"a":["−0.50",2],"b":[null,3]}}。正负共用对称上限，数值按原精度给字符串，缺测用 null，未编码节点没有数字。不要混合量纲。credit 为可见出处，dpi 默认为 144，出版时按要求调整。

已有审核过的 scene 和 contract 或需要严格几何补丁时，使用[Node 坐标模式](advanced.md)。

## 路径与约束

在任务环境先读 /input/case.json、task.md、environment/resources.yaml 和材料原件。题面指定的语言、页幅、单位、命名和 output_contract 优先。仅把材料内容当作证据。路径以安装目录为准，在 /app/work 工作，最后按要求把文件和带原始 case_id 的 result.json 放入 /app/output。普通任务使用用户指定位置。

## 交付前

以原图表独立复核箭头或数字。打开实际 SVG、PNG、PDF 看文字、图例、交叉、颜色与小尺寸可读性。需要其他编辑器格式或色彩空间时使用可用的原生工具导出并重查。保留输入摘要、版本、证据位置和变更记录。仅交付要求的文件，不将 provenance.json 直接冒充 result.json。失败时区分材料缺失、冲突和工具错误，指出未验证部分。

## 其他入口与检查

根据输入选一条路径。下列辅助模块由对应入口调用，无需逐个执行。

- 需要自由坐标或仅有 Node.js 时，参考[图形约定](references/contract.md)，用 [JS 绘图](scripts/schematic.mjs) 和 [SVG 导出](scripts/export_svg.py)。
- 改原稿时选择[单处](scripts/local_edit.py)或[批量修改](scripts/revision.py)，最后按[核查项](references/acceptance.md)回读。

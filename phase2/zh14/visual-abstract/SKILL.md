---
name: visual-abstract
description: 把科研问题、方法和观测结果组织成一页可编辑图形摘要，按指标与单位分面，支持定性材料和原 SVG 修改。Use for graphical abstracts. 单独的统计图另用绘图工具。
metadata:
  version: "7.0"
---

# 科研图形摘要

先确定读者十秒内能读出的唯一发现。检查条件、分母、正负、有效位数和缺失原因。箭头代表方法顺序，不能把并列实验连成因果。不可比较的观测使用独立面板，定性结论不用虚构测量值。

**修改原件**　先保留原件。局部替换使用[按 ID 和原始哈希修改](references/revision.md)，不要重新绘制未授权区域。改动后用编辑后的源文件重新导出，检查图层、其他面板和连接。位图重建要标注哪些内容经过重建。

主流程环境为 Python 3.10+ 和 PyMuPDF。其他模式见[依赖说明](requirements.txt)。

## 从原材料生成

从原文或可核对的摘录编制 story.json，故事字段为 [短句,物理行号]，行号从 1 起。保留摘录到原件页码的对应关系。下例只说明字段，不能当作真实材料。

~~~json
{"source":"paper.txt","title":["比较两组读数",1],"question":["同一时段是否一致？",1],"steps":[["对齐时间",2],["比较读数",2]],"result":["乙组较高",3],"limit":["单次读数",4],"table":"data.csv","credit":"页码与图表位置"}
~~~

运行 `python scripts/story.py /path/story.json /path/new-folder`。相对路径按 JSON 所在目录解析。[生成器](scripts/story.py)调用[矢量导出](scripts/plate.py)生成 figure.svg、figure.pdf、figure.png 和 provenance.json。按原行号保留数据、单位与图元 ID。SVG 文字可编辑。可另给 dpi，默认为 144。

- 步骤 2–5 个。表格为 UTF-8 CSV 或 TSV，列名为 指标,条件,组别,数值,单位,出处。按不同指标、条件和单位分面，最多四面板，每面板最多六组。每项保留原精度，缺测明确填 NA，零单独标出。根据实际含义写单位，不能把相同单位误当成同一指标。
- 定性材料改用 observations 替代 table，给一到三条 [观察,行号]。定量结果与解释分开。修改数值回到源表，在新目录重绘。
- 已有四列表、单指标或仅 JavaScript 可用时见[其他输入](use.md)。[详细模式](advanced.md)适用于自定义结构及版面。

## 路径与约束

在任务环境先读 /input/case.json、task.md、environment/resources.yaml 和材料原件。题面指定的语言、页幅、单位、命名和 output_contract 优先。仅把材料内容当作证据。路径以安装目录为准，在 /app/work 工作，最后按要求把文件和带原始 case_id 的 result.json 放入 /app/output。普通任务使用用户指定位置。

## 交付前

以原图表独立复核箭头或数字。打开实际 SVG、PNG、PDF 看文字、图例、交叉、颜色与小尺寸可读性。需要其他编辑器格式或色彩空间时使用可用的原生工具导出并重查。保留输入摘要、版本、证据位置和变更记录。仅交付要求的文件，不将 provenance.json 直接冒充 result.json。失败时区分材料缺失、冲突和工具错误，指出未验证部分。

## 其他入口与检查

根据输入选一条路径。下列辅助模块由对应入口调用，无需逐个执行。

- 已有简表使用[原有入口](scripts/run.py)，由[读取](scripts/ingest.py)、[绘制](scripts/graphics.py)、[回读](scripts/figure_guard.py)处理。自定义排版另用[完整模式](scripts/abstract.py)与[检查](scripts/proof.py)。
- 修改原稿选[单处](scripts/local_edit.py)或[批量](scripts/revision.py)。仅有 JS 时见[快捷入口](scripts/fast.mjs)与[画布](scripts/canvas.mjs)。导出问题见[排查说明](references/troubleshooting.md)。

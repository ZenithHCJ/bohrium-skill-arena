---
name: abstract-panel
description: 用研究问题、方法、结果和限制的原文行与实际数据表制作单页科研图形摘要。Use for an editable graphical abstract with a quantitative comparison. 不做独立统计推断。
metadata:
  version: "19.1"
  compatibility: Python 3.10+ with local files and a writable output folder. PyMuPDF. Set FIGURE_SYMBOL_FONT to a local font file if symbols are missing.
---

# 可编辑的科研图形摘要

示例从技能根目录调用。换工作目录时把 scripts/run.py 换成实际脚本路径，输入和输出相对于当前工作目录。

## 用法与示例

先读报告并找到问题、方法、发现、适用范围各自所在的原始行，用 --lines 依次传入四个物理行号。以数据图作为视觉重点，标题陈述范围，限制与结论一起保留。长段先写有出处的四行摘录，保留原文对应关系。
```sh
python scripts/run.py report.txt --lines 2 4 7 8 --data data.csv --x 条件 --y 读数 --series 组别 --unit "%" --difference 室温 甲 乙 --title "室温读数" -o result
```

表格首行为字段名。两列可直接运行，多列指定 --x 和 --y。长表用 --series 标记系列，--unit 指定单位或 --units 指定单位列，--measure 指定易读轴名。--kind 可为 bar、line、dot。默认数值横轴取点图，类别取柱状图。折线保留原始顺序，勿把独立类别连成趋势。--err 只读给定的同单位对称误差幅度。数值列应使用同一表示法，百分数不要混入小数比例。

可用 --difference 条件 组甲 组乙 计算同一条件下的甲减乙。--within 组名 条件甲 条件乙 计算同组跨条件差值，两者都可重复。百分数相减用百分点。缺测保持空缺，重复记录不擅自平均。查看 result.json 中的源行和复算公式。--palette "#00796F,#3668B0" 按系列首次出现顺序着色。修改样式或图种时保持原表，复核每行的单位、标签与零线。需要复杂统计图时使用适合的原生绘图工具，沿用源行核对。

## 遇到异常时

比较值缺失时保留原始数据和适用范围。优先核查分组键及单位，确认每一侧都只有一条有效读数后再计算。

原文与数据表不一致时分别记录来源，检查版本、时间点和样本范围，未厘清前只呈现可确认的发现。

## 验收与交付

使用 Python 3.10+，依赖见 [requirements.txt](requirements.txt)。输入用 UTF-8，输出选择空目录。保留原件，重试时只修受影响内容。交付可编辑 figure.svg、矢量 figure.pdf 和由 PDF 实际渲染的 figure.png。用 --dpi 设置预览分辨率。检查文字、图例、交叉、缺测和最终使用尺寸。 若符号缺失，可将 FIGURE_SYMBOL_FONT 设为含该符号的本机字体文件路径，重跑后对照原文检查 PDF。

查看 result.json 的来源、改动、未解决项和文件哈希。出现 partial 时仅交待核稿，blocked 时修正输入。review_required 需对照实际作品复核。

有 case.json 时加 --case 并给出其路径。对照原始 output_contract 核对字段、类型和文件名。若 result.json 出现 contract_check.missing，按材料补齐并复核，缺少依据时保留说明。一般任务使用用户指定的交付目录。

在玻尔环境读取 /input/case.json、task.md 和资源清单。在 /app/work 调用 /skills/weekly-skill/scripts/run.py，附 --case /input/case.json。按实际要求将 case_id、result.json、可编辑成果和已渲染预览一起交到 /app/output。

排查时按需查看 [输入和记录](scripts/entry.py) · [图稿导出](scripts/ink.py) · [数值与图面](scripts/plot.py) · [运行入口](scripts/run.py)。

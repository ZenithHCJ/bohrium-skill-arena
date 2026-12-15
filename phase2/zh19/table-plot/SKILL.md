---
name: table-plot
description: 从 CSV 或 TSV 原始测量表生成、修订科研柱状图、折线图和点图，保留源行、单位和缺测。Use for data plots and chart corrections. 不负责统计检验。
metadata:
  version: "19.1"
  compatibility: Python 3.10+ with local files and a writable output folder. PyMuPDF. Set FIGURE_SYMBOL_FONT to a local font file if symbols are missing.
---

# 科研数据图表生成与编辑

示例从技能根目录调用。换工作目录时把 scripts/run.py 换成实际脚本路径，输入和输出相对于当前工作目录。

## 用法与示例

先识别真实测量列、单位和分组变量。零、缺测与未提供的条件要分别标明。直接读取 UTF-8 CSV 或 TSV，保留数据来源。
```sh
python scripts/run.py data.csv --x 条件 --y 读数 --series 组别 --units 单位 --kind bar -o result
```

表格首行为字段名。两列可直接运行，多列指定 --x 和 --y。长表用 --series 标记系列，--unit 指定单位或 --units 指定单位列，--measure 指定易读轴名。--kind 可为 bar、line、dot。默认数值横轴取点图，类别取柱状图。折线保留原始顺序，勿把独立类别连成趋势。--err 只读给定的同单位对称误差幅度。数值列应使用同一表示法，百分数不要混入小数比例。

可用 --difference 条件 组甲 组乙 计算同一条件下的甲减乙。--within 组名 条件甲 条件乙 计算同组跨条件差值，两者都可重复。百分数相减用百分点。缺测保持空缺，重复记录不擅自平均。查看 result.json 中的源行和复算公式。--palette "#00796F,#3668B0" 按系列首次出现顺序着色。修改样式或图种时保持原表，复核每行的单位、标签与零线。需要复杂统计图时使用适合的原生绘图工具，沿用源行核对。

## 遇到异常时

读数无效会留下断点并标记待核。误差无效只省略对应误差棒，保留读数。混合百分数和未标单位的数值时先查原始量纲，勿凭大小换算。

需要热力图或箱线图时，另用支持该图种的绘图工具。热力图保留行列顺序、缺测与色标范围。箱线图区分原始样本和已给分位数，注明须线定义。

## 验收与交付

使用 Python 3.10+，依赖见 [requirements.txt](requirements.txt)。输入用 UTF-8，输出选择空目录。保留原件，重试时只修受影响内容。交付可编辑 figure.svg、矢量 figure.pdf 和由 PDF 实际渲染的 figure.png。用 --dpi 设置预览分辨率。检查文字、图例、交叉、缺测和最终使用尺寸。 若符号缺失，可将 FIGURE_SYMBOL_FONT 设为含该符号的本机字体文件路径，重跑后对照原文检查 PDF。

查看 result.json 的来源、改动、未解决项和文件哈希。出现 partial 时仅交待核稿，blocked 时修正输入。review_required 需对照实际作品复核。

有 case.json 时加 --case 并给出其路径。对照原始 output_contract 核对字段、类型和文件名。若 result.json 出现 contract_check.missing，按材料补齐并复核，缺少依据时保留说明。一般任务使用用户指定的交付目录。

在玻尔环境读取 /input/case.json、task.md 和资源清单。在 /app/work 调用 /skills/weekly-skill/scripts/run.py，附 --case /input/case.json。按实际要求将 case_id、result.json、可编辑成果和已渲染预览一起交到 /app/output。

排查时按需查看 [输入和记录](scripts/entry.py) · [图稿导出](scripts/ink.py) · [数值与图面](scripts/plot.py) · [运行入口](scripts/run.py)。

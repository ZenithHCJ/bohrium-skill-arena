---
name: pathway-notation
description: 将已核实的通路关系和观测读数转成可编辑图例，区分激活、抑制、结合、相关与待验证标记。Use for evidence-based pathway visualization. 不推断未给出的机制。
metadata:
  version: "19.1"
  compatibility: Python 3.10+ with local files and a writable output folder. PyMuPDF. Set FIGURE_SYMBOL_FONT to a local font file if symbols are missing.
---

# 生物机制与通路图绘制

示例从技能根目录调用。换工作目录时把 scripts/run.py 换成实际脚本路径，输入和输出相对于当前工作目录。

## 用法与示例

先按原图注区分符号及证据等级。数值可放在节点标签后的竖线右侧，NA 与零值分别表示。--limit 固定正负对称量程上限，--unit 写出单位。无数值时不加色标。程序会提示简单单句中的显式方向冲突和不确定性，出现提示时图稿待复核，不能直接定稿。

先读原件并确认标签、方向、限定语和来源。只把有依据的内容写成 UTF-8 关系清单。分组标题单占一行，关系引用短 ID，程序安排坐标。给出 --source 时，行尾 @N 指向原文第 N 个物理行。仅有清单时去掉 --source 和各行 @N，另附真实出处。分组归属仍须人工确认。

```text
[甲组]
A = A | −0.50 @1
B = B | 0.00 @2
[乙组]
C = C | NA @3
A -| B @4
B ?-> C | 待验证 @5
```

```sh
python scripts/run.py map.txt --source notes.txt --title "关系与读数" -o result
```

每个 ID 只定义一次。可用 `[分组]` 分区，空行和 # 注释忽略。省略定义的端点按 ID 显示。端点与关系符之间必须留空格。箭头 `->` 表示有向联系，`--` 表示无向，`~` 表示相关，`=>` 表示激活，`-|` 表示抑制。关系符前加 ? 画虚线。无方向的关系不能擅自补方向。

可重复加入 `--move ID=列号`（从 1 起）或 `--rename ID=新标签`。更新同一清单后重绘，比较 result.json 的连接、原始引文和路径。来源行定位只证明取自何处，关系含义、符号和组别须对照原件复核。外部已有 SVG 或 draw.io 的精准局部修改应沿用其 XML 对象 ID，以原始副本做差异检查，勿整图重建。

## 遇到异常时

例如 A ?-| B 表示带有不确定性标记的抑制关系。逐一检查端点、虚线、图例和源行。冲突未解决时保留不同表述及出处，暂缓合并。

读数一正一负时对照原表核查 PDF 中的负号及色标方向。零值与缺测分开表示，不根据颜色强度推断原始读数。

## 验收与交付

使用 Python 3.10+，依赖见 [requirements.txt](requirements.txt)。输入用 UTF-8，输出选择空目录。保留原件，重试时只修受影响内容。交付可编辑 figure.svg、矢量 figure.pdf 和由 PDF 实际渲染的 figure.png。另含原生节点和连接的 figure.drawio。用 --dpi 设置预览分辨率。检查文字、图例、交叉、缺测和最终使用尺寸。 若符号缺失，可将 FIGURE_SYMBOL_FONT 设为含该符号的本机字体文件路径，重跑后对照原文检查 PDF。

查看 result.json 的来源、改动、未解决项和文件哈希。出现 partial 时仅交待核稿，blocked 时修正输入。review_required 需对照实际作品复核。

有 case.json 时加 --case 并给出其路径。对照原始 output_contract 核对字段、类型和文件名。若 result.json 出现 contract_check.missing，按材料补齐并复核，缺少依据时保留说明。一般任务使用用户指定的交付目录。

在玻尔环境读取 /input/case.json、task.md 和资源清单。在 /app/work 调用 /skills/weekly-skill/scripts/run.py，附 --case /input/case.json。按实际要求将 case_id、result.json、可编辑成果和已渲染预览一起交到 /app/output。

排查时按需查看 [输入和记录](scripts/entry.py) · [图稿导出](scripts/ink.py) · [关系和布线](scripts/net.py) · [运行入口](scripts/run.py)。

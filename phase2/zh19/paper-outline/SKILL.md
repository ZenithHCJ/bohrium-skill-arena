---
name: paper-outline
description: 按论文 PDF 页码和原文短引制作可编辑中文学术 PPT，可指定真实母版、原图裁切和原生图表。Use for paper presentations with citations. 原稿局部修改另选编辑工具。
metadata:
  version: "19.1"
  compatibility: Python 3.10+ with local files and a writable output folder. PyMuPDF, python-pptx, lxml and Pillow. LibreOffice is optional for automatic PDF and PNG previews.
---

# 论文转学术 PPT

示例从技能根目录调用。换工作目录时把 scripts/run.py 换成实际脚本路径，输入和输出相对于当前工作目录。

## 用法与示例

先读 PDF 的图、表和正文，按问题、方法、核心结果、适用范围安排报告。每页一个能回查的主张。明确要求固定页数时按页数准备标题。

用普通 Markdown 提纲，每页从 # 加空格和主张开始。短横线写正文，> 后写讲稿，@ 写出处。下例仅示语法。每页可选一项原生柱图、表格或图片。柱图用 = 指标和单位 | 类别=读数，各类别竖线分隔。原生表格每行用一对竖线包住，各格用竖线分开，不写 Markdown 分隔线。图片用 ! 加 PNG 或 JPEG 相对提纲的路径。

```text
# 两组观察值存在差异
- 说明测量条件和比较范围
= 时间 (ms) | 甲=14.20 | 乙=12.10
@ 研究记录的表 1
> 讲清样本来源、测量差异和不能推断的结论。
```

指定 --template 时保留真实母版，--layout 指定唯一的版式名。模板里的示例页会移除。运行前确认模板不含需要保留的正文。没有模板时新建 16∶9。不得靠脚本猜测原文或编造数字。

提供 PDF 时将 @ 后内容换成 物理页码 | 原文逐字短引。原图用 ! crop 左,上,右,下，坐标单位为 PDF 点，原点为页面左上角。图像必须来自该页，讲稿注明图号和解读。扫描页应人工逐项核查。数值的页内命中无法判断表格行列，须检查指标、单位和表头。

```sh
python scripts/run.py outline.md --paper article.pdf --template theme.pptx -o result
```

## 遇到异常时

物理页从文件第一页起算，可能与纸面页码不同。短引未匹配时先复核页码和图注，工具会跳过未经核对的裁切。

对照表头、行名和脚注核查原生图表，回读工作簿。扫描件应看原始页面，不从没有确认的 OCR 文本取数。

## 验收与交付

使用 Python 3.10+，依赖见 [requirements.txt](requirements.txt)。输入用 UTF-8，输出选择空目录。保留原件，重试时只修受影响内容。交付可编辑 PPTX，按原件或模板统一整册尺寸。查看 result.json 和逐页实物。可用 LibreOffice 时自动导出 PDF、PNG，缺少时在目标编辑器打开并另行导出。不得声称已完成未执行的渲染。 查看 preview_status。需要预览时加 --preview required，未装渲染器应保留待核稿。

查看 result.json 的来源、改动、未解决项和文件哈希。出现 partial 时仅交待核稿，blocked 时修正输入。review_required 需对照实际作品复核。

有 case.json 时加 --case 并给出其路径。对照原始 output_contract 核对字段、类型和文件名。若 result.json 出现 contract_check.missing，按材料补齐并复核，缺少依据时保留说明。一般任务使用用户指定的交付目录。

在玻尔环境读取 /input/case.json、task.md 和资源清单。在 /app/work 调用 /skills/weekly-skill/scripts/run.py，附 --case /input/case.json。按实际要求将 case_id、result.json、可编辑成果和已渲染预览一起交到 /app/output。

排查时按需查看 [输入和记录](scripts/entry.py) · [版式与预览](scripts/office.py) · [提纲与原生对象](scripts/outline.py) · [运行入口](scripts/run.py)。

---
name: slide-diff
description: 仅改指定演示页的标题、正文、备注或表格单元格，保留其他对象，按需从提纲新建可编辑幻灯片。Use for focused PowerPoint changes. 不用于整册迁移。
metadata:
  version: "19.1"
  compatibility: Python 3.10+ with local files and a writable output folder. PyMuPDF, python-pptx, lxml and Pillow. LibreOffice is optional for automatic PDF and PNG previews.
---

# 学术 PPT 生成与编辑

示例从技能根目录调用。换工作目录时把 scripts/run.py 换成实际脚本路径，输入和输出相对于当前工作目录。

## 用法与示例

先识别是否是原稿局部修改。直接在命令中给出页码、对象、原文、新文。多次 --edit 在同一份原稿上按顺序处理。无 --edit 时仅输出 objects.json，便于查找对象名和形状 ID。

```sh
python scripts/run.py original.pptx --edit "2:title|原词|新词" --edit "3:cell:1:1|原表头|新表头" -o result
```

页码、行、列从 1 开始。对象可为 title、notes、形状 ID、准确名称或 cell:行:列:可选表格ID。多项也可用 --edits patch.txt 每行写一个表达式。--sha256 绑定原稿版本。只修改唯一匹配的原文。无法定位的改动列入清单，其他成功项保留在待核稿。检查 changed_parts、字号、备注与原对象。母版、公式、组合图及工作簿数值的修改需在原生编辑器里另做。新建稿件时输入 outline.md。

用普通 Markdown 提纲，每页从 # 加空格和主张开始。短横线写正文，> 后写讲稿，@ 写出处。下例仅示语法。每页可选一项原生柱图、表格或图片。柱图用 = 指标和单位 | 类别=读数，各类别竖线分隔。原生表格每行用一对竖线包住，各格用竖线分开，不写 Markdown 分隔线。图片用 ! 加 PNG 或 JPEG 相对提纲的路径。

```text
# 两组观察值存在差异
- 说明测量条件和比较范围
= 时间 (ms) | 甲=14.20 | 乙=12.10
@ 研究记录的表 1
> 讲清样本来源、测量差异和不能推断的结论。
```

指定 --template 时保留真实母版，--layout 指定唯一的版式名。模板里的示例页会移除。运行前确认模板不含需要保留的正文。没有模板时新建 16∶9。不得靠脚本猜测原文或编造数字。

## 遇到异常时

目标不唯一时先不带 --edit 运行，在 objects.json 中查看对象 ID 和表格 cells。多个同页表格使用 cell:行:列:表格ID，行列从 1 开始。

替换前检查原文是否只出现一次。按页回看换行，核对 changed_parts。没有任何安全替换时保留原文件，换一个空目录重试。

## 验收与交付

使用 Python 3.10+，依赖见 [requirements.txt](requirements.txt)。输入用 UTF-8，输出选择空目录。保留原件，重试时只修受影响内容。交付可编辑 PPTX，按原件或模板统一整册尺寸。查看 result.json 和逐页实物。可用 LibreOffice 时自动导出 PDF、PNG，缺少时在目标编辑器打开并另行导出。不得声称已完成未执行的渲染。 查看 preview_status。需要预览时加 --preview required，未装渲染器应保留待核稿。

查看 result.json 的来源、改动、未解决项和文件哈希。出现 partial 时仅交待核稿，blocked 时修正输入。review_required 需对照实际作品复核。

有 case.json 时加 --case 并给出其路径。对照原始 output_contract 核对字段、类型和文件名。若 result.json 出现 contract_check.missing，按材料补齐并复核，缺少依据时保留说明。一般任务使用用户指定的交付目录。

在玻尔环境读取 /input/case.json、task.md 和资源清单。在 /app/work 调用 /skills/weekly-skill/scripts/run.py，附 --case /input/case.json。按实际要求将 case_id、result.json、可编辑成果和已渲染预览一起交到 /app/output。

排查时按需查看 [输入和记录](scripts/entry.py) · [版式与预览](scripts/office.py) · [提纲与原生对象](scripts/outline.py) · [局部修改](scripts/patch.py) · [运行入口](scripts/run.py)。

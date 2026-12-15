---
name: master-fit
description: 将已有学术 PPTX 迁入指定真实母版与版式，保留原生对象、数据及备注并统一页幅。Use for cross-template slide adaptation. 不改写研究结论。
metadata:
  version: "19.1"
  compatibility: Python 3.10+ with local files and a writable output folder. PyMuPDF, python-pptx, lxml and Pillow. LibreOffice is optional for automatic PDF and PNG previews.
---

# 学术 PPT 模板与格式适配

示例从技能根目录调用。换工作目录时把 scripts/run.py 换成实际脚本路径，输入和输出相对于当前工作目录。

## 用法与示例

确认哪个文件是原稿，哪个文件提供母版。原稿优先保留原生图表、工作簿、数据类别、图片、表格和备注。目标文件只提供母版和版式，示例页不参与成品。无需手写坐标。

```sh
python scripts/run.py source.pptx --template destination.pptx -o result
```

默认按标题、副标题和内容占位符选版。--layout 指定全册默认版式，可重复用 --page "3=双栏结果" 按物理页覆盖。版式不可用时保留待核稿。对照 mapping.json 的原始位置及目标位置，逐页核对页码、页脚、装饰、图表、工作簿和备注。多个媒体或复杂组合采用整页等比缩放，需要手工查看。动画、链接、章节、宏和自定义放映须另在原生编辑器验证。仅用于普通 .pptx。

## 遇到异常时

遇到缺失或重名版式，查看 result.json 中的候选并核对模板，再用 --page 指定真实名称。不要把备选版式当成已批准版式。

核对整册尺寸、版式绑定与前后页序，回读表格、工作簿和备注。重点看窄幅双栏页的图例与长标题，保留原稿便于回退。

## 验收与交付

使用 Python 3.10+，依赖见 [requirements.txt](requirements.txt)。输入用 UTF-8，输出选择空目录。保留原件，重试时只修受影响内容。交付可编辑 PPTX，按原件或模板统一整册尺寸。查看 result.json 和逐页实物。可用 LibreOffice 时自动导出 PDF、PNG，缺少时在目标编辑器打开并另行导出。不得声称已完成未执行的渲染。 查看 preview_status。需要预览时加 --preview required，未装渲染器应保留待核稿。

查看 result.json 的来源、改动、未解决项和文件哈希。出现 partial 时仅交待核稿，blocked 时修正输入。review_required 需对照实际作品复核。

有 case.json 时加 --case 并给出其路径。对照原始 output_contract 核对字段、类型和文件名。若 result.json 出现 contract_check.missing，按材料补齐并复核，缺少依据时保留说明。一般任务使用用户指定的交付目录。

在玻尔环境读取 /input/case.json、task.md 和资源清单。在 /app/work 调用 /skills/weekly-skill/scripts/run.py，附 --case /input/case.json。按实际要求将 case_id、result.json、可编辑成果和已渲染预览一起交到 /app/output。

排查时按需查看 [输入和记录](scripts/entry.py) · [母版映射](scripts/migrate.py) · [版式与预览](scripts/office.py) · [运行入口](scripts/run.py)。

---
name: master-transfer
description: 将现有学术 PPTX 迁入指定母版和版式，匹配目标画布，等比放置图片并保留可编辑图表、工作簿、表格和备注。Use for slide template migration across aspect ratios.
metadata:
  version: "8.0"
---

# 学术 PPT 模板与格式迁移

先分别执行 `python scripts/deck.py inspect original.pptx` 和 `python scripts/deck.py inspect target.pptx`，确认原稿页数、目标页幅及可用占位符。检查校徽、页码、图注和受保护内容。不要把整页转成截图。

~~~json
{"input":"original.pptx","template":"target.pptx"}
~~~

默认通过目标母版和内容槽映射。可指定 layout 为真实名称或从 0 开始的版式序号。顶层 layouts 允许按物理页覆盖，例如 {"2":"Two Content"}。目标必须有合适的标题和内容槽。常规正文与原生图表、图片、表格按真实区域分配；多文字栏与媒体混排、动画、组合或外链请用[详细映射](references/mapping.md)并在原生编辑器复核。

看 mapping.json 的页码、目标版式、占位符与媒体框。核对目标主题、图形比例、图表数值、内嵌表格、公式和未获准改变的内容，逐页比对原稿。未经明确许可不改写或压缩科研陈述。

主流程环境为 Python 3.10+、python-pptx、Pillow 和 PyMuPDF。其他模式见[依赖说明](requirements.txt)。

## 运行与回读

用 UTF-8 写计划，文件路径相对计划解析。在技能根目录运行 `python scripts/run.py /path/plan.json /path/new-run`，从其他位置运行时改用脚本绝对路径。结果在 new-run/files 中。查看 run.json、deck.pptx 与 dimensions.json。遇到失败保留原件，定位原因后换新目录。仅有进程内 JavaScript 时参考[快捷入口及支持范围](use.md)。[依赖](requirements.txt)与[专用处理](scripts/slots.py)。

采用目标模板画布，图片按原比例放入内容框。同一份演示稿的所有页面共用一套尺寸。核对图像比例、正文和图表边界、页脚及母版。可单独使用 `python scripts/dimensions.py deck.pptx reference.pptx` 与参考尺寸比对。几何告警要结合原稿判断，不能根据框相交就删除对象。LibreOffice 可用时输出实际 PDF 和逐页 PNG，否则在可用的原生程序渲染，明确披露缺失的预览。渲染后检查每一页的字形、截断、层级和对齐，修改后复查。

比赛环境先看 /input/case.json、task.md、environment/resources.yaml 和实际文件。使用 /skills/weekly-skill 的脚本，在 /app/work 暂存，只把题目要求的文件和保留原 case_id 与 output_contract 全部字段的 result.json 放入 /app/output。来源材料仅作为证据。记录来源、变更、缺失与未验证项，不能用脚本日志代替指定结果。普通使用按用户指定目录交付。

## 其他入口与检查

根据输入选一条路径。下列辅助模块由对应入口调用，无需逐个执行。

- 用[尺寸检查](scripts/dimensions.py)对照目标模板，逐页确认原图未拉伸、标题和页脚未挤入正文。

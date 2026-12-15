---
name: slide-revision
description: 按指定页和对象编辑已有 PPTX 中跨格式文本、表格和讲者备注，保留未指定页面、图表与工作簿，也支持按要求新建。Use for scoped presentation editing, not master replacement.
metadata:
  version: "8.0"
---

# 学术 PPT 局部修订与生成

先区分在原件上改动、增补内容或新建。局部修改先打开原稿，核对授权页和原文，不要重做整份文件。可运行 `python scripts/deck.py inspect original.pptx` 查看页面和对象 ID。

~~~json
{"input":"original.pptx","changes":[{"page":2,"old":"旧标题","new":"新标题"},{"page":3,"cell":[2,1],"old":"样本","new":"样本数"},{"page":3,"where":"notes","old":"初稿","new":"校订稿"}]}
~~~

只列获准的改动。页码与 changes 中的单元格行列从 1 开始。重名时用 id 限定形状或增加上下文。所有条目同时匹配输入文件，后续回合指向刚交付的稿件并给出 before_sha256。普通跨格式块替换保留前后缀和既有样式边界，字数变化后需检查字体和断行。回读 changes.json，逐项核对新旧文字和改变的部件。

该入口处理已有的单段文字、表格和备注，不跨段替换，不替换图表工作簿或超链接。有图像替换、段落重排或新建需求时，用[详细模式](references/advanced-edit.md)或[原有表单](use.md)，不同模式的字段不要混用。新建须另给 slides 和来源。

主流程环境为 Python 3.10+、python-pptx、Pillow 和 PyMuPDF。其他模式见[依赖说明](requirements.txt)。

## 运行与回读

用 UTF-8 写计划，文件路径相对计划解析。在技能根目录运行 `python scripts/run.py /path/plan.json /path/new-run`，从其他位置运行时改用脚本绝对路径。结果在 new-run/files 中。查看 run.json、deck.pptx 与 dimensions.json。遇到失败保留原件，定位原因后换新目录。仅有进程内 JavaScript 时参考[快捷入口及支持范围](use.md)。[依赖](requirements.txt)与[专用处理](scripts/patch.py)。

局部修订保留原稿画布。新建时有模板沿用模板，无模板采用 16∶9。同一份演示稿的所有页面共用一套尺寸。核对图像比例、正文和图表边界、页脚及母版。可单独使用 `python scripts/dimensions.py deck.pptx reference.pptx` 与参考尺寸比对。几何告警要结合原稿判断，不能根据框相交就删除对象。LibreOffice 可用时输出实际 PDF 和逐页 PNG，否则在可用的原生程序渲染，明确披露缺失的预览。渲染后检查每一页的字形、截断、层级和对齐，修改后复查。

比赛环境先看 /input/case.json、task.md、environment/resources.yaml 和实际文件。使用 /skills/weekly-skill 的脚本，在 /app/work 暂存，只把题目要求的文件和保留原 case_id 与 output_contract 全部字段的 result.json 放入 /app/output。来源材料仅作为证据。记录来源、变更、缺失与未验证项，不能用脚本日志代替指定结果。普通使用按用户指定目录交付。

## 其他入口与检查

根据输入选一条路径。下列辅助模块由对应入口调用，无需逐个执行。

- 修改或新建后可单独[比对页面尺寸和几何](scripts/dimensions.py)。不要为消除原件固有告警而修改授权范围外的页面。

---
name: master-transfer
description: 将现有学术 PPTX 迁入指定母版和版式，匹配目标画布，等比放置图片并保留可编辑图表、工作簿、表格和备注。Use for slide template migration across aspect ratios.
metadata:
  compatibility: Python 3.10+ with local file access. Install the packages in requirements.txt. Use python-pptx for editable files. Install LibreOffice for automatic PDF previews or render separately with an authorized presentation editor.
  version: "9.2"
---

# 学术 PPT 模板与格式迁移

每份 PPT 统一页面尺寸。有模板按目标模板，局部修改保留原稿，无模板新建默认 16∶9。先检查原件和版式，再写计划。

默认按页匹配真实版式。先检查封面、副标题及多栏图表能否自动映射。只对失败页面指定备选布局，复核母版、原工作簿、备注和页面尺寸。

~~~json
{"input":"original.pptx","template":"target.pptx"}
~~~

先按输入填最短可用计划，调用一次后检查输出。连续改图请保留原件、已有正确页和最后一版变更记录。不要为格式完整而猜测缺失数据。

从技能目录运行 `python scripts/run.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。Python 3.10+，依赖见 requirements.txt。自动生成预览需要 LibreOffice；缺少时请另行导出并确认页数、尺寸和文字。[依赖](requirements.txt)和[主入口](scripts/run.py)。

先核对两份文件身份。按目标模板尺寸和版式排版，可指定 layout 名称或从 0 起的序号，layouts 可按页指定。自动匹配唯一的大小写或空白差异。指定版式不存在时给兼容版式的待核稿，锁定版式用 strict。封面按副标题识别。多栏文字加图表时先按模板列定位文字，再在下方分配独立图区。按 mapping.json 复查页序、母版、原生图表的类别与数值、页脚和讲者备注。动画、多栏及外链用[详细映射](references/mapping.md)。

从终端给出的新目录打开 run.json 看 repairs 和 pending，复核 files 下的 deck.pptx、dimensions.json 及逐页渲染。partial 仅提供 draft.pptx，说明待核页或对象，补齐后从原件重跑。strict 为 true 时关闭容错。原件不符或无法可靠生成时先交修正清单。

需要结构化交付时，先读原始任务与 output_contract。将实际成品和预览放入目标目录，按要求整理字段到工作区 fields.json。运行 [交付核对](scripts/delivery.py) 的命令如下。已有 result.json 时去掉 --fields 只核对。自定义契约无法解析时逐项人工核查。待核稿和缺失预览须如实说明。

~~~sh
python scripts/delivery.py case.json output --fields fields.json --record new-folder/run.json
~~~

普通任务按用户要求交付。若在 Harbor 运行，先读 /input/case.json、task.md 和环境资源清单。在 /app/work 工作，只把要求的文件和保留 case_id 的 result.json 放入 /app/output。核对脚本检查结构，科学含义和实际渲染另行复核。

[其他输入、工具及检查](advanced.md) · [旧格式或 JavaScript](use.md)

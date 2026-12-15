---
name: slide-revision
description: 按指定页和对象编辑已有 PPTX 中跨格式文本、表格和讲者备注，保留未指定页面、图表与工作簿，也支持按要求新建。Use for scoped presentation editing, not master replacement.
metadata:
  compatibility: Python 3.10+ with local file access. Install the packages in requirements.txt. Use python-pptx for editable files. Install LibreOffice for automatic PDF previews or render separately with an authorized presentation editor.
  version: "9.3"
---

# 学术 PPT 局部修订与生成

每份 PPT 统一页面尺寸。有模板按目标模板，局部修改保留原稿，无模板新建默认 16∶9。先检查原件和版式，再写计划。

已有演示稿优先按精确旧文与对象定位。修改完成后回读原件和新稿，核对未授权页、其他对象和备注。只有明确允许时才改字号或重排。

~~~json
{"input":"original.pptx","changes":[{"page":2,"old":"旧标题","new":"新标题"},{"page":3,"cell":[2,1],"old":"样本","new":"样本数"},{"page":3,"where":"notes","old":"初稿","new":"校订稿"}]}
~~~

先按输入填最短可用计划，调用一次后检查输出。连续改图请保留原件、已有正确页和最后一版变更记录。不要为格式完整而猜测缺失数据。

从技能目录运行 `python scripts/run.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。Python 3.10+，依赖见 requirements.txt。自动生成预览需要 LibreOffice；缺少时请另行导出并确认页数、尺寸和文字。[依赖](requirements.txt)和[主入口](scripts/run.py)。

先检查原件，按页和原文定位，必要时加形状 id、cell 或 where。页码和行列均从 1 开始。数字和拉丁字母编号默认按完整标记匹配。明确要求片段替换才给单条修改设置 match 为 fragment，整段替换用 whole。对照原稿同时匹配本轮全部更改，重复项只执行一次。歧义、重叠和不存在的目标单列待核，其余独立更改继续。多轮修改指向上轮成稿，给 before_sha256 锁定原稿。默认只改文字。用户允许调整字号时可设 fit_text 为 true，在指定的简单文本框内逐步缩小，默认下限 16 磅。min_font_pt 可指定下限，最低 12 磅。strict 时保留字号。对照 changes.json 检查部件与字号。超长且无法安全调整时保留待核稿。增页、图片替换及新建见[详细操作](references/advanced-edit.md)。

从终端给出的新目录打开 run.json 看 repairs 和 pending，复核 files 下的 deck.pptx、dimensions.json 及逐页渲染。[文字检查](scripts/text_fit.py)在 text_checks 中区分 PDF 实测、估算和需人工核对的范围。表格按单元格估算。无 PDF 时请在目标编辑器检查换行、表格和裁切。partial 仅提供 draft.pptx，说明待核页或对象，补齐后从原件重跑。strict 为 true 时关闭容错。原件不符或无法可靠生成时先交修正清单。

需要结构化交付时，先读原始任务与 output_contract。将实际成品和预览放入目标目录，按要求整理字段到工作区 fields.json。运行 [交付核对](scripts/delivery.py) 的命令如下。已有 result.json 时去掉 --fields 只核对。自定义契约无法解析时逐项人工核查。待核稿和缺失预览须如实说明。

~~~sh
python scripts/delivery.py case.json output --fields fields.json --record new-folder/run.json
~~~

普通任务按用户要求交付。若在 Harbor 运行，先读 /input/case.json、task.md 和环境资源清单。在 /app/work 工作，只把要求的文件和保留 case_id 的 result.json 放入 /app/output。核对脚本检查结构，科学含义和实际渲染另行复核。

[其他输入、工具及检查](advanced.md) · [旧格式或 JavaScript](use.md)

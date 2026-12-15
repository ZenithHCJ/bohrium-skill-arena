---
name: timed-research-talk
description: 按组会、答辩、评审或跨专业听众组织限时学术汇报 PPT，编排可口述讲稿、过渡、逐页时间与问答预留。Use for timed research presentations and rehearsal.
metadata:
  compatibility: Python 3.10+ with local file access. Install the packages in requirements.txt. Use python-pptx for editable files. Install LibreOffice for automatic PDF previews or render separately with an authorized presentation editor.
  version: "8.3"
---

# 按受众与时长组织学术汇报

每份 PPT 统一页面尺寸。有模板按目标模板，局部修改保留原稿，无模板新建默认 16∶9。先检查原件和版式，再写计划。

先扣除问答，再按听众确定术语解释深度。讲稿和口头过渡一起计时。保留可选问答与资料出处。预估不等于排练。

~~~json
{"audience":"组会","goal":"判断是否复核","seconds":"0:30","reserve":10,"slides":[{"title":"差异需要复核","body":["单次记录仅供比较"],"source":"记录表 2","notes":"先说明读数差异，再指出记录次数的限制。","qa":"能外推吗？仅有一次记录，无法外推。"}]}
~~~

新建报告要求页面标出出处或物理页码时，在计划顶层加 `"footer":true`。每页会从来源字段和实际顺序生成可编辑页脚。底部空间不足或出处过长会保留备注并列入待核清单。模板已有固定页码时先核对，避免重复。

先按输入填最短可用计划，调用一次后检查输出。连续改图请保留原件、已有正确页和最后一版变更记录。不要为格式完整而猜测缺失数据。

从技能目录运行 `python scripts/run.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。Python 3.10+，依赖见 requirements.txt。自动生成预览需要 LibreOffice；缺少时请另行导出并确认页数、尺寸和文字。[依赖](requirements.txt)和[主入口](scripts/run.py)。

seconds 包含问答预留 reserve。可用整数秒或分:秒。逐页给稿件、来源、到下一页的 transition 和有出处的 qa。可按 audience 选择 variants 中的讲稿。受众未命中且没有 default 时，先保留原稿并标记待核。检查 unused_speech_seconds 与 short_pages，时间富余时只补有出处的内容。默认按讲述量分时，durations 可给逐页秒数，先扣除问答时间，再按讲稿与过渡估时移用空余秒数。固定分时设 lock_durations 为 true，或用 strict。权重为相对偏好，优先满足每页最低讲述时间，严格模式保留权重分配。确实放不下时保留原讲稿，按逐页超时提示精简并排练。按 cues.json 和 speaker.txt 排练，检查超时提示，不补编回答。

从终端给出的新目录打开 run.json 看 repairs 和 pending，复核 files 下的 deck.pptx、dimensions.json 及逐页渲染。[文字检查](scripts/text_fit.py)在 text_checks 中区分 PDF 实测、估算和需人工核对的范围。表格按单元格估算。无 PDF 时请在目标编辑器检查换行、表格和裁切。partial 仅提供 draft.pptx，说明待核页或对象，补齐后从原件重跑。strict 为 true 时关闭容错。原件不符或无法可靠生成时先交修正清单。

需要结构化交付时，先读原始任务与 output_contract。将实际成品和预览放入目标目录，按要求整理字段到工作区 fields.json。运行 [交付核对](scripts/delivery.py) 的命令如下。已有 result.json 时去掉 --fields 只核对。自定义契约无法解析时逐项人工核查。待核稿和缺失预览须如实说明。

~~~sh
python scripts/delivery.py case.json output --fields fields.json --record new-folder/run.json
~~~

普通任务按用户要求交付。若在 Harbor 运行，先读 /input/case.json、task.md 和环境资源清单。在 /app/work 工作，只把要求的文件和保留 case_id 的 result.json 放入 /app/output。核对脚本检查结构，科学含义和实际渲染另行复核。

[其他输入、工具及检查](references/workflows.md) · [旧格式或 JavaScript](use.md)

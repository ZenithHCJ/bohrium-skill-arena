---
name: paper-to-talk
description: 把论文 PDF 与研究材料转成按模板排版的学术 PPTX，提取原图并把每页主张、图表和讲者备注关联到物理页。Use for paper-to-slide conversion and evidence mapping. 已有稿件的局部修改另选编辑工具。
metadata:
  compatibility: Python 3.10+ with local file access. Install the packages in requirements.txt. Use python-pptx for editable files. Install LibreOffice for automatic PDF previews or render separately with an authorized presentation editor.
  version: "8.3"
---

# 论文转学术 PPT

每份 PPT 统一页面尺寸。有模板按目标模板，局部修改保留原稿，无模板新建默认 16∶9。先检查原件和版式，再写计划。

先核对每页的主张、可见数据、短引和讲稿是否对应。用原图时核对裁切范围和图注，数值比较用可编辑图表或表格。保留原文限定条件。

~~~json
{"paper":"paper.pdf","template":"theme.pptx","count":1,"slides":[["方法","两路信号在这里汇合",["读出两路各自的测量量"],"图 2a","说明箭头与图例的关系。"]],"refs":[[3,"Figure 2",[52,75,302,226],"图 2a  信号路径"]]}
~~~

新建报告要求页面标出出处或物理页码时，在计划顶层加 `"footer":true`。每页会从来源字段和实际顺序生成可编辑页脚。底部空间不足或出处过长会保留备注并列入待核清单。模板已有固定页码时先核对，避免重复。

先按输入填最短可用计划，调用一次后检查输出。连续改图请保留原件、已有正确页和最后一版变更记录。不要为格式完整而猜测缺失数据。

从技能目录运行 `python scripts/run.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。Python 3.10+，依赖见 requirements.txt。自动生成预览需要 LibreOffice；缺少时请另行导出并确认页数、尺寸和文字。[依赖](requirements.txt)和[主入口](scripts/run.py)。

先读论文。用 [页码工具](scripts/paper.py) 生成索引的命令是 `python scripts/paper.py paper.pdf new-index`。slides 每页给 [角色,标题,要点数组,来源,讲稿,可选配置]。配置可给 table、chart、image 之一和可选 caption、layout。refs 逐页给 [物理页,逐字短引]，裁切时另加未旋转 PDF 点坐标 [左,上,右,下] 及图注。同一指标在标题、讲稿、正文和图注中出现时，对照图表逐处核查。narrative_checks 仅比对能明确识别的直接读数，不覆盖推导量、单位换算或所有自然语言表述。核对原图与 citations.json 中的[数字记录](scripts/readings.py)。passage_verified 表示短引命中，numbers_verified 只表示数字与行列匹配，单位、方向和条件仍需复核。多列图表可在计划顶层给 "source_columns":{"2":["Mean","SD"]}，键为幻灯片页码，列名按数据系列排列，表格跳过行名列。同页多表尽量引完整表题，确认列名与单位。数值缺失或错行错列时暂缓该页，换算、四舍五入及扫描件请回原表核实。只用唯一短引重定位文字，禁止沿用错页坐标。缺讲稿时复用该页要点作为草稿。无法核对的页留在原位置并明确标记。

从终端给出的新目录打开 run.json 看 repairs 和 pending，复核 files 下的 deck.pptx、dimensions.json 及逐页渲染。[文字检查](scripts/text_fit.py)在 text_checks 中区分 PDF 实测、估算和需人工核对的范围。表格按单元格估算。无 PDF 时请在目标编辑器检查换行、表格和裁切。partial 仅提供 draft.pptx，说明待核页或对象，补齐后从原件重跑。strict 为 true 时关闭容错。原件不符或无法可靠生成时先交修正清单。

需要结构化交付时，先读原始任务与 output_contract。将实际成品和预览放入目标目录，按要求整理字段到工作区 fields.json。运行 [交付核对](scripts/delivery.py) 的命令如下。已有 result.json 时去掉 --fields 只核对。自定义契约无法解析时逐项人工核查。待核稿和缺失预览须如实说明。

~~~sh
python scripts/delivery.py case.json output --fields fields.json --record new-folder/run.json
~~~

普通任务按用户要求交付。若在 Harbor 运行，先读 /input/case.json、task.md 和环境资源清单。在 /app/work 工作，只把要求的文件和保留 case_id 的 result.json 放入 /app/output。核对脚本检查结构，科学含义和实际渲染另行复核。

[其他输入、工具及检查](references/workflows.md) · [旧格式或 JavaScript](use.md)

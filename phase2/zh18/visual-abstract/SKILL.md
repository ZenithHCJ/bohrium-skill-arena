---
name: visual-abstract
description: 把科研问题、方法和观测结果组织成一页可编辑图形摘要，按指标与单位分面，支持定性材料和原 SVG 修改。Use for graphical abstracts. 单独的统计图另用绘图工具。
metadata:
  compatibility: Python 3.10+ with local file access. Install the packages in requirements.txt. PyMuPDF for SVG companion PDF and PNG exports. Existing vector edits require a compatible renderer for visual checks.
  version: "8.3"
---

# 科研图形摘要

编辑现有矢量图时先用[局部修改](references/revision.md)，只改指定对象。遇到失配查 changes.json，draft 只供复核。多格式默认整组生效，可用 groups 拆分独立修改。生成新图时按材料写计划，保留原文、页码和图号。

先用原表生成方法、主要结果和限制同页的可编辑稿。按条件分面，核对测量单位、缺测与比较基准。版式已经满足要求时无需另写绘图程序。

~~~json
{"source":"paper.txt","title":["比较两组读数",1],"question":["同一时段是否一致？",1],"steps":[["对齐时间",2],["比较读数",2]],"result":["乙组较高",3],"limit":["单次读数",4],"table":"data.csv","credit":"页码与图表位置"}
~~~

先按输入填最短可用计划，调用一次后检查输出。连续改图请保留原件、已有正确页和最后一版变更记录。不要为格式完整而猜测缺失数据。

从技能目录运行 `python scripts/story.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。Python 3.10+，依赖见 requirements.txt。绘图先确认中文字体与导出工具。[依赖](requirements.txt)和[主入口](scripts/story.py)。

故事字段用 [短句,原文物理行号]，步骤 2–5 个。定量材料给 UTF-8 表，列为 指标,条件,组别,数值,单位,出处。支持逗号、制表符及分号。以 NA 表示已注明的缺测，零保留。按指标、条件和单位分面，同名行按行号区分并分别画出，复核是否重复采集。定性材料用 observations 给 1–3 条 [观察,行号]，省略 table。百分比先核对组别和原值。差值用百分点，相对变化用原值作分母，分母不明确就不写相对变化。明确的两组比较会按原表复算。缺测、重名、指标或条件不清时复核原表与行号。未列入 checked_comparisons 的表述仍需人工核对。

核对 figure.svg、figure.pdf、figure.png 与 provenance.json。repairs 记录调整。若目录已存在，检查终端给出的新路径。pending 有内容时仅交待核稿，按标明的位置补证，再从原计划重跑。strict 为 true 时关闭容错。blocked 时查看 review.json，保留原件，先处理独立部分。

需要结构化交付时，先读原始任务与 output_contract。将实际成品和预览放入目标目录，按要求整理字段到工作区 fields.json。运行 [交付核对](scripts/delivery.py) 的命令如下。已有 result.json 时去掉 --fields 只核对。自定义契约无法解析时逐项人工核查。待核稿和缺失预览须如实说明。

~~~sh
python scripts/delivery.py case.json output --fields fields.json --record new-folder/provenance.json
~~~

普通任务按用户要求交付。若在 Harbor 运行，先读 /input/case.json、task.md 和环境资源清单。在 /app/work 工作，只把要求的文件和保留 case_id 的 result.json 放入 /app/output。核对脚本检查结构，科学含义和实际渲染另行复核。

[其他输入、工具及检查](references/workflows.md) · [旧格式或 JavaScript](use.md)

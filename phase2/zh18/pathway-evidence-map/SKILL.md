---
name: pathway-evidence-map
description: 根据论文和原图绘制或修改生物机制图、通路图，表达区室、抑制、结合、修饰、待验证关系和读数配色。Use for pathway figures with source-linked edges. 仅做已有结论的可视化。
metadata:
  compatibility: Python 3.10+ with local file access. Install the packages in requirements.txt. PyMuPDF for SVG companion PDF and PNG exports. Existing vector edits require a compatible renderer for visual checks.
  version: "11.3"
---

# 生物机制与通路图

编辑现有矢量图时先用[局部修改](references/revision.md)，只改指定对象。遇到失配查 changes.json，draft 只供复核。多格式默认整组生效，可用 groups 拆分独立修改。生成新图时按材料写计划，保留原文、页码和图号。

先从原图注圈出关系的方向、类型和证据强度，再填计划。每条连线指向原句，逐一核对虚实、终点符号和图例。原图只要求局部修改时沿用原件。

~~~json
{"title":"文献图示关系","source":"caption.txt","nodes":{"a":["A",1],"b":["B",1,"状态乙"]},"edges":[["a","b","inhibition",1]]}
~~~

先按输入填最短可用计划，调用一次后检查输出。连续改图请保留原件、已有正确页和最后一版变更记录。不要为格式完整而猜测缺失数据。

从技能目录运行 `python scripts/links.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。Python 3.10+，依赖见 requirements.txt。绘图先确认中文字体与导出工具。[依赖](requirements.txt)和[主入口](scripts/links.py)。

节点用 [名称,引用,可选副标题]，边用 [起点,终点,类别,引用]。类别末尾 ? 表示待验证。引用用文本行号或 [PDF 物理页,逐字短引]，从 1 起。多来源可写 {"file":"other.txt","at":3}。可选 lanes 按 [列名,节点 ID 数组,可选出处] 分列。重排时 preserve 指向上次 provenance.json，保护实体、关系、接口和数值。

可给 scale，例如 {"unit":"相对值","limit":1,"values":{"a":["−0.40",2],"b":[null,3]}}。保持原精度，超出色标时按有据读数扩展对称量程。固定色标设 locked 为 true。缺测、零、待核分别标注。同一行有多个读数时核对名称与读数的对应。重复状态用唯一标签和含条件、数值的逐字短引缩小范围。无法定位时保留节点，暂缓着色。

activation 激活，inhibition 抑制，binding 结合，transport 转运，modification 修饰。association、positive、negative 表示关联、正相关、负相关。分开记录状态与区室，不从相关性推断调控。对于直接陈述的有向关系，逐条比对起点、终点、关系类型和假设标记。relation_checks 中 review 表示仍需回到图注核查；结合等无向关系不按方向纠错。只绘制来源中已描述的关系。

核对 figure.svg、figure.pdf、figure.png 和 figure.drawio 与 provenance.json。repairs 记录调整。若目录已存在，检查终端给出的新路径。pending 有内容时仅交待核稿，按标明的位置补证，再从原计划重跑。strict 为 true 时关闭容错。blocked 时查看 review.json，保留原件，先处理独立部分。

需要结构化交付时，先读原始任务与 output_contract。将实际成品和预览放入目标目录，按要求整理字段到工作区 fields.json。运行 [交付核对](scripts/delivery.py) 的命令如下。已有 result.json 时去掉 --fields 只核对。自定义契约无法解析时逐项人工核查。待核稿和缺失预览须如实说明。

~~~sh
python scripts/delivery.py case.json output --fields fields.json --record new-folder/provenance.json
~~~

普通任务按用户要求交付。若在 Harbor 运行，先读 /input/case.json、task.md 和环境资源清单。在 /app/work 工作，只把要求的文件和保留 case_id 的 result.json 放入 /app/output。核对脚本检查结构，科学含义和实际渲染另行复核。

[其他输入、工具及检查](references/workflows.md)

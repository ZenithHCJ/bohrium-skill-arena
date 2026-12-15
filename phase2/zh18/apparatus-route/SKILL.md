---
name: apparatus-route
description: 从仪器清单、接线表、装配图和步骤生成或修订实验装置图、管路与技术路线图，按端口重排并核对流向。Use for apparatus schematics and technical roadmaps.
metadata:
  compatibility: Python 3.10+ with local file access. Install the packages in requirements.txt. PyMuPDF for SVG companion PDF and PNG exports. Existing vector edits require a compatible renderer for visual checks.
  version: "18.3"
---

# 实验装置和技术路线

编辑现有矢量图时先用[局部修改](references/revision.md)，只改指定对象。遇到失配查 changes.json，draft 只供复核。多格式默认整组生效，可用 groups 拆分独立修改。生成新图时按材料写计划，保留原文、页码和图号。

接线、装配和技术路线先区分。常规接线优先跑下方入口，核对每条端口和反馈回路，只有原图、光路或剖面另有专门要求时才换专用模式。

~~~json
{"title":"测量信号流向","source":"wiring.txt","nodes":{"a":["传感器",1],"b":["记录器",1]},"edges":[["a:OUT","b:IN","信号",1]]}
~~~

先按输入填最短可用计划，调用一次后检查输出。连续改图请保留原件、已有正确页和最后一版变更记录。不要为格式完整而猜测缺失数据。

从技能目录运行 `python scripts/links.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。Python 3.10+，依赖见 requirements.txt。绘图先确认中文字体与导出工具。[依赖](requirements.txt)和[主入口](scripts/links.py)。

节点用 [名称,引用,可选副标题]，边用 [起点,终点,类别,引用]。类别末尾 ? 表示待验证。引用用文本行号或 [PDF 物理页,逐字短引]，从 1 起。多来源可写 {"file":"other.txt","at":3}。可选 lanes 按 [列名,节点 ID 数组,可选出处] 分列。重排时 preserve 指向上次 provenance.json，保护实体、关系、接口和数值。

先核对清单是否完整。任务明确要求每台设备参与接线时可设 require_connected 为 true；独立对照组或图例不设。发现孤立设备时回查原文，避免自动补线。边类别写实际信号、介质或步骤，最多五类。端口写成 ID:端口，原文应能逐个定位。按设备编号核对回路与分支，接线没有依据时保留空缺。脚本检查明确的方向词、端口归属和部分并行接线。图示、双向或省略设备名时按 review 回看原件，分别核对每条流向和介质。精细装配、光路、剖面及技术路线另见[专用模式](references/workflows.md)。

核对 figure.svg、figure.pdf、figure.png 和 figure.drawio 与 provenance.json。repairs 记录调整。若目录已存在，检查终端给出的新路径。pending 有内容时仅交待核稿，按标明的位置补证，再从原计划重跑。strict 为 true 时关闭容错。blocked 时查看 review.json，保留原件，先处理独立部分。

需要结构化交付时，先读原始任务与 output_contract。将实际成品和预览放入目标目录，按要求整理字段到工作区 fields.json。运行 [交付核对](scripts/delivery.py) 的命令如下。已有 result.json 时去掉 --fields 只核对。自定义契约无法解析时逐项人工核查。待核稿和缺失预览须如实说明。

~~~sh
python scripts/delivery.py case.json output --fields fields.json --record new-folder/provenance.json
~~~

普通任务按用户要求交付。若在 Harbor 运行，先读 /input/case.json、task.md 和环境资源清单。在 /app/work 工作，只把要求的文件和保留 case_id 的 result.json 放入 /app/output。核对脚本检查结构，科学含义和实际渲染另行复核。

[其他输入、工具及检查](references/workflows.md) · [旧格式或 JavaScript](use.md)

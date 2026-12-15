---
name: apparatus-route
description: 绘制或修改实验装置图、仪器连接图、管路图、光路图、剖面图、技术路线图与研究流程图。当用户给出仪器清单、接线表、端口表、装配图、实验步骤、论文方法段或已有 SVG/draw.io，需要表达设备—端口—信号流向、分流与汇合、并行与回流、阶段先后时使用。触发词：装置图、接线图、实验流程、技术路线、路线图、apparatus、schematic、roadmap、experimental setup、optical bench。输出可编辑 SVG/draw.io 与 PDF/PNG，每条连接绑定原文行号或物理页短引。
license: MIT
compatibility: Agent-neutral: any harness that can run shell commands and read local files (Claude Code, Codex, DeepSeek Harness, opencode, cursor and others). Python 3.10+ with the packages in requirements.txt; no network access, no account and no host-specific path required. A JavaScript-only fallback is documented in use.md where present.
metadata:
  version: "18.3"
  author: ZenithHCJ
---

# 实验装置和技术路线

## 路由

| 任务 | 做法 |
|---|---|
| 新装置图 / 接线图 / 流程图 | 写计划 JSON，`python scripts/links.py plan.json out` |
| 改已有 SVG / draw.io 的指定对象 | `python scripts/revision.py apply req.json out` |
| 精细装配、光路、剖面、技术路线 | 先读 [专用模式](references/workflows.md) |
| 只有 JavaScript 的环境 | 见 [use.md](use.md) |

**画之前先读 [设计与科学判据](references/design.md)**：端口归属、流向、分流汇合、载体配色、图例自洽、Avoid 清单。校验通过不等于画对。


编辑现有矢量图时先用[局部修改](references/revision.md)，只改指定对象。遇到失配查 changes.json，draft 只供复核。多格式默认整组生效，可用 groups 拆分独立修改。生成新图时按材料写计划，保留原文、页码和图号。

~~~json
{"title":"测量信号流向","source":"wiring.txt","nodes":{"a":["传感器",1],"b":["记录器",1]},"edges":[["a:OUT","b:IN","信号",1]]}
~~~

从技能目录运行 `python scripts/links.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。[依赖](requirements.txt)。

节点用 [名称,引用,可选副标题]，边用 [起点,终点,类别,引用]。类别末尾 ? 表示待验证。引用用文本行号或 [PDF 物理页,逐字短引]，从 1 起。多来源可写 {"file":"other.txt","at":3}。可选 lanes 按 [列名,节点 ID 数组,可选出处] 分列。重排时 preserve 指向上次 provenance.json，保护实体、关系、接口和数值。

边类别写实际信号、介质或步骤，最多五类。端口写成 ID:端口，原文应能逐个定位。按设备编号核对回路与分支，接线没有依据时保留空缺。脚本检查明确的方向词、端口归属和部分并行接线。图示、双向或省略设备名时按 review 回看原件，分别核对每条流向和介质。精细装配、光路、剖面及技术路线另见[专用模式](references/workflows.md)。

运行状态、repairs / pending / strict / blocked 的含义与处置见 [故障处置](references/workflows.md)。交付前按 [设计判据](references/design.md) 看图，未核项写进 review。

先核对原文含义、数字与成稿，脚本无法证明语义正确。普通任务按用户要求交付。赛题优先核对 /input/case.json、task.md、资源和 output_contract，在 /app/work 生成，主入口已生成 result.json（case_id、状态、产物、来源、待核；Harbor 下保留原始 output_contract 字段），把作品与它放入 /app/output，不要手工重建。未验证部分如实标明。

[其他输入、工具及检查](references/workflows.md) · [旧格式或 JavaScript](use.md)

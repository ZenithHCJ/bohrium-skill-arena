---
name: visual-abstract
description: 制作或修改单页图形摘要 graphical abstract。当用户给出论文、摘要、研究问题—方法—结果—局限材料、数据表或已有 SVG，需要一页讲清研究主线、按指标/条件/单位分面呈现读数、标注缺测与重复采集时使用。触发词：图形摘要、graphical abstract、TOC 图、摘要图、研究一页图、paper summary figure。也处理原 SVG 的局部文字修改。输出可编辑 SVG 与 PDF/PNG，每个论断绑定原文行号，比较结论按原表复算。
license: MIT
compatibility: Agent-neutral: any harness that can run shell commands and read local files (Claude Code, Codex, DeepSeek Harness, opencode, cursor and others). Python 3.10+ with the packages in requirements.txt; no network access, no account and no host-specific path required. A JavaScript-only fallback is documented in use.md where present.
metadata:
  version: "8.3"
  author: ZenithHCJ
---

# 科研图形摘要

## 路由

| 任务 | 做法 |
|---|---|
| 新图形摘要 | 写计划 JSON，`python scripts/story.py plan.json out` |
| 改已有 SVG 的指定文字 | `python scripts/revision.py apply req.json out` |
| 其他输入、工具与检查 | 见 [workflows](references/workflows.md) |

**画之前先读 [设计与科学判据](references/design.md)**：主线衔接、结论强度、比例编码、分面、缺测与重复采集、Avoid 清单。校验通过不等于讲对。


编辑现有矢量图时先用[局部修改](references/revision.md)，只改指定对象。遇到失配查 changes.json，draft 只供复核。多格式默认整组生效，可用 groups 拆分独立修改。生成新图时按材料写计划，保留原文、页码和图号。

~~~json
{"source":"paper.txt","title":["比较两组读数",1],"question":["同一时段是否一致？",1],"steps":[["对齐时间",2],["比较读数",2]],"result":["乙组较高",3],"limit":["单次读数",4],"table":"data.csv","credit":"页码与图表位置"}
~~~

从技能目录运行 `python scripts/story.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。[依赖](requirements.txt)。

故事字段用 [短句,原文物理行号]，步骤 2–5 个。定量材料给 UTF-8 表，列为 指标,条件,组别,数值,单位,出处。支持逗号、制表符及分号。以 NA 表示已注明的缺测，零保留。按指标、条件和单位分面，同名行按行号区分并分别画出，复核是否重复采集。定性材料用 observations 给 1–3 条 [观察,行号]，省略 table。明确的两组比较会按原表复算。缺测、重名、指标或条件不清时复核原表与行号。未列入 checked_comparisons 的表述仍需人工核对。

运行状态、repairs / pending / strict / blocked 的含义与处置见 [故障处置](references/troubleshooting.md)。交付前按 [设计判据](references/design.md) 看图，未核项写进 review。

先核对原文含义、数字与成稿，脚本无法证明语义正确。普通任务按用户要求交付。赛题优先核对 /input/case.json、task.md、资源和 output_contract，在 /app/work 生成，主入口已生成 result.json（case_id、状态、产物、来源、待核；Harbor 下保留原始 output_contract 字段），把作品与它放入 /app/output，不要手工重建。未验证部分如实标明。

[其他输入、工具及检查](references/workflows.md) · [旧格式或 JavaScript](use.md)

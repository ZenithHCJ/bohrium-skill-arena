---
name: paper-to-talk
description: 把论文 PDF、预印本或研究材料转成可编辑学术 PPTX。当用户需要组会/答辩/评审/文献汇报幻灯片、提取原文图表、为每页主张与讲者备注绑定物理页与逐字短引、核对表中数值时使用。触发词：论文转PPT、paper to slides、文献汇报、读论文做汇报、journal club、literature presentation、把这篇论文做成幻灯片。输出 pptx、逐页渲染、citations.json 与 sources.json。
license: MIT
compatibility: Agent-neutral: any harness that can run shell commands and read local files (Claude Code, Codex, DeepSeek Harness, opencode, cursor and others). Python 3.10+ with the packages in requirements.txt; no network access, no account and no host-specific path required. A JavaScript-only fallback is documented in use.md where present.
metadata:
  version: "8.3"
  author: ZenithHCJ
---

# 论文转学术 PPT

## 路由

| 任务 | 做法 |
|---|---|
| 论文 / 材料 → 新 PPTX | 写计划 JSON，`python scripts/run.py plan.json out` |
| 先取 PDF 物理页索引 | `python scripts/paper.py paper.pdf out` |
| 改已有 PPTX 的指定页 | 改用 slide-revision 技能 |
| 其他输入与检查 | 见 [workflows](references/workflows.md) |

**做之前先读 [设计与科学判据](references/design.md)**：页级主张、主线、图表与论断对应、页码命中与数值核对的区别、Avoid 清单。


每份 PPT 统一页面尺寸。有模板按目标模板，局部修改保留原稿，无模板新建默认 16∶9。先检查原件和版式，再写计划。

~~~json
{"paper":"paper.pdf","template":"theme.pptx","count":1,"slides":[["方法","两路信号在这里汇合",["读出两路各自的测量量"],"图 2a","说明箭头与图例的关系。"]],"refs":[[3,"Figure 2",[52,75,302,226],"图 2a  信号路径"]]}
~~~

从技能目录运行 `python scripts/run.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。[依赖](requirements.txt)。

先读论文。用 `页码工具` 生成索引的命令是 `python scripts/paper.py paper.pdf new-index`。slides 每页给 [角色,标题,要点数组,来源,讲稿,可选配置]。配置可给 table、chart、image 之一和可选 caption、layout。refs 逐页给 [物理页,逐字短引]，裁切时另加未旋转 PDF 点坐标 [左,上,右,下] 及图注。核对原图与 citations.json 中的`数字记录`。passage_verified 表示短引命中，numbers_verified 只表示数字与行列匹配，单位、方向和条件仍需复核。多列图表可在计划顶层给 "source_columns":{"2":["Mean","SD"]}，键为幻灯片页码，列名按数据系列排列，表格跳过行名列。同页多表尽量引完整表题，确认列名与单位。数值缺失或错行错列时暂缓该页，换算、四舍五入及扫描件请回原表核实。只用唯一短引重定位文字，禁止沿用错页坐标。缺讲稿时复用该页要点作为草稿。无法核对的页留在原位置并明确标记。

运行状态、repairs / pending / strict / blocked 的含义与处置见 [故障处置](references/troubleshooting.md)。交付前按 [设计判据](references/design.md) 看图，未核项写进 review。

先核对原文含义、数字与成稿，脚本无法证明语义正确。普通任务按用户要求交付。赛题优先核对 /input/case.json、task.md、资源和 output_contract，在 /app/work 生成，主入口已生成 result.json（case_id、状态、产物、来源、待核；Harbor 下保留原始 output_contract 字段），把作品与它放入 /app/output，不要手工重建。未验证部分如实标明。

[其他输入、工具及检查](references/workflows.md) · [旧格式或 JavaScript](use.md)

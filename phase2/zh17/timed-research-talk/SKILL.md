---
name: timed-research-talk
description: 按听众与时长组织限时学术汇报 PPT。当用户指定组会/答辩/评审/跨专业听众、总时长与问答预留，需要逐页可口述讲稿、到下一页的过渡、时间分配、超时提示与排练材料时使用。触发词：限时汇报、组会汇报、答辩PPT、几分钟讲完、十分钟汇报、talk timing、rehearsal、按听众调整讲稿、问答预留。输出 pptx、cues.json、speaker.txt 与逐页渲染。
license: MIT
compatibility: Agent-neutral: any harness that can run shell commands and read local files (Claude Code, Codex, DeepSeek Harness, opencode, cursor and others). Python 3.10+ with the packages in requirements.txt; no network access, no account and no host-specific path required. A JavaScript-only fallback is documented in use.md where present.
metadata:
  version: "8.3"
  author: ZenithHCJ
---

# 按受众与时长组织学术汇报

## 路由

| 任务 | 做法 |
|---|---|
| 按听众与时长组织汇报 | 写计划 JSON，`python scripts/run.py plan.json out` |
| 固定逐页时长 | 给出 durations 默认固定，显式锁定时冲突即停止 |
| 其他输入与检查 | 见 [workflows](references/workflows.md) |

**做之前先读 [设计与组织判据](references/design.md)**：听众适配、主张强度、固定时长不得擅改、问答预留、估时不等于排练、Avoid 清单。


每份 PPT 统一页面尺寸。有模板按目标模板，局部修改保留原稿，无模板新建默认 16∶9。先检查原件和版式，再写计划。

~~~json
{"audience":"组会","goal":"判断是否复核","seconds":"0:30","reserve":10,"slides":[{"title":"差异需要复核","body":["单次记录仅供比较"],"source":"记录表 2","notes":"先说明读数差异，再指出记录次数的限制。","qa":"能外推吗？仅有一次记录，无法外推。"}]}
~~~

从技能目录运行 `python scripts/run.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。[依赖](requirements.txt)。

seconds 包含问答预留 reserve。可用整数秒或分:秒。逐页给稿件、来源、到下一页的 transition 和有出处的 qa。可按 audience 选择 variants 中的讲稿。默认按讲述量分时，durations 可给逐页秒数，先扣除问答时间，再按讲稿与过渡估时移用空余秒数。给出 durations 默认锁定，预算不符时保留分时并仅输出待核草稿。显式锁定或 strict 时冲突即停止。仅在允许重排时设 lock_durations 为 false。权重为相对偏好，优先满足每页最低讲述时间，严格模式保留权重分配。确实放不下时保留原讲稿，按逐页超时提示精简并排练。按 cues.json 和 speaker.txt 排练，检查超时提示，不补编回答。

运行状态、repairs / pending / strict / blocked 的含义与处置见 [故障处置](references/troubleshooting.md)。交付前按 [设计判据](references/design.md) 看图，未核项写进 review。

先核对原文含义、数字与成稿，脚本无法证明语义正确。普通任务按用户要求交付。赛题优先核对 /input/case.json、task.md、资源和 output_contract，在 /app/work 生成，主入口已生成 result.json（case_id、状态、产物、来源、待核；Harbor 下保留原始 output_contract 字段），把作品与它放入 /app/output，不要手工重建。未验证部分如实标明。

[其他输入、工具及检查](references/workflows.md) · [旧格式或 JavaScript](use.md)

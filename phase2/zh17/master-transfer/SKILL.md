---
name: master-transfer
description: 把已有学术 PPTX 迁入指定 PowerPoint 母版与版式。当用户给出目标模板或母版、要求套用期刊/学校/会议模板、统一画布比例、等比放置图片、保留可编辑图表与嵌入工作簿、统一页脚页码与字号层级时使用。触发词：套模板、换母版、模板适配、PPT改模板、统一版式、master、layout、template migration、跨比例、16比9转4比3。输出 pptx、mapping.json 与逐页渲染。
license: MIT
compatibility: Agent-neutral: any harness that can run shell commands and read local files (Claude Code, Codex, DeepSeek Harness, opencode, cursor and others). Python 3.10+ with the packages in requirements.txt; no network access, no account and no host-specific path required. A JavaScript-only fallback is documented in use.md where present.
metadata:
  version: "9.2"
  author: ZenithHCJ
---

# 学术 PPT 模板与格式迁移

## 路由

| 任务 | 做法 |
|---|---|
| 迁入目标母版与版式 | 写计划 JSON，`python scripts/run.py plan.json out` |
| 按页指定版式（封面/章节/正文） | 计划里给 `layouts`，如 `{"1":"Title Slide"}` |
| 动画、多栏、外链详细映射 | 见 [mapping](references/mapping.md) |

**做之前先读 [设计与一致性判据](references/design.md)**：真实继承、页型区分、副标题占位符、等比缩放、整册一致、导出渲染、Avoid 清单。


每份 PPT 统一页面尺寸。有模板按目标模板，局部修改保留原稿，无模板新建默认 16∶9。先检查原件和版式，再写计划。

~~~json
{"input":"original.pptx","template":"target.pptx"}
~~~

从技能目录运行 `python scripts/run.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。[依赖](requirements.txt)。

先核对两份文件身份。按目标模板尺寸和版式排版，可指定 layout 名称或从 0 起的序号，layouts 可按页指定。自动匹配唯一的大小写或空白差异。指定版式不存在时给兼容版式的待核稿，锁定版式用 strict。检查 mapping.json、图片比例、页脚、表格、备注和嵌入工作簿。动画、多栏及外链用[详细映射](references/mapping.md)。

运行状态、repairs / pending / strict / blocked 的含义与处置见 [故障处置](references/troubleshooting.md)。交付前按 [设计判据](references/design.md) 看图，未核项写进 review。

先核对原文含义、数字与成稿，脚本无法证明语义正确。普通任务按用户要求交付。赛题优先核对 /input/case.json、task.md、资源和 output_contract，在 /app/work 生成，主入口已生成 result.json（case_id、状态、产物、来源、待核；Harbor 下保留原始 output_contract 字段），把作品与它放入 /app/output，不要手工重建。未验证部分如实标明。

[其他输入、工具及检查](advanced.md) · [旧格式或 JavaScript](use.md)

---
name: slide-revision
description: 精确编辑已有 PPTX 的指定页与对象：跨格式文本、表格单元格、讲者备注，保留未指定页面、原生图表与嵌入工作簿；也支持按模板新建学术幻灯片。当用户要求改某页标题、改某个单元格、校订备注、批量替换术语、核对未改动部分是否保持不变时使用。触发词：改PPT、修改幻灯片、PPT局部编辑、slide edit、替换表格文字、备注校订、只改第几页。输出 pptx、changes.json 与逐页渲染。
license: MIT
compatibility: Agent-neutral: any harness that can run shell commands and read local files (Claude Code, Codex, DeepSeek Harness, opencode, cursor and others). Python 3.10+ with the packages in requirements.txt; no network access, no account and no host-specific path required. A JavaScript-only fallback is documented in use.md where present.
metadata:
  version: "9.3"
  author: ZenithHCJ
---

# 学术 PPT 局部修订与生成

## 路由

| 任务 | 做法 |
|---|---|
| 局部修订已有 PPTX | 写计划 JSON，`python scripts/run.py plan.json out` |
| 增页、图片替换、新建 | 见 [详细操作](references/advanced-edit.md) |
| 换母版 / 套模板 | 改用 master-transfer 技能 |

**改之前先读 [设计与保真判据](references/design.md)**：授权范围、定位歧义、渲染后文字区域、原生图表与工作簿保真、Avoid 清单。


每份 PPT 统一页面尺寸。有模板按目标模板，局部修改保留原稿，无模板新建默认 16∶9。先检查原件和版式，再写计划。

~~~json
{"input":"original.pptx","changes":[{"page":2,"old":"旧标题","new":"新标题"},{"page":3,"cell":[2,1],"old":"样本","new":"样本数"},{"page":3,"where":"notes","old":"初稿","new":"校订稿"}]}
~~~

从技能目录运行 `python scripts/run.py plan.json new-folder`。文件路径相对计划，使用 UTF-8。[依赖](requirements.txt)。

先检查原件，按页和原文定位，必要时加形状 id、cell 或 where。页码和行列均从 1 开始。对照原稿同时匹配本轮全部更改，重复项只执行一次。歧义、重叠和不存在的目标单列待核，其余独立更改继续。多轮修改指向上轮成稿，给 before_sha256 锁定原稿。默认只改文字。用户允许调整字号时可设 fit_text 为 true，在指定的简单文本框内逐步缩小，默认下限 16 磅。min_font_pt 可指定下限，最低 12 磅。strict 时保留字号。对照 changes.json 检查部件与字号。超长且无法安全调整时保留待核稿。增页、图片替换及新建见[详细操作](references/advanced-edit.md)。

运行状态、repairs / pending / strict / blocked 的含义与处置见 [故障处置](references/troubleshooting.md)。交付前按 [设计判据](references/design.md) 看图，未核项写进 review。

先核对原文含义、数字与成稿，脚本无法证明语义正确。普通任务按用户要求交付。赛题优先核对 /input/case.json、task.md、资源和 output_contract，在 /app/work 生成，主入口已生成 result.json（case_id、状态、产物、来源、待核；Harbor 下保留原始 output_contract 字段），把作品与它放入 /app/output，不要手工重建。未验证部分如实标明。

[其他输入、工具及检查](advanced.md) · [旧格式或 JavaScript](use.md)

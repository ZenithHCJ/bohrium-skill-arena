---
name: timed-research-talk
description: 按组会、答辩、评审或跨专业听众组织限时学术汇报 PPT，编排可口述讲稿、过渡、逐页时间与问答预留。Use for timed research presentations and rehearsal.
metadata:
  version: "7.0"
---

# 按受众与时长组织学术汇报

先问这场报告结束时，听众要理解或决定什么。给跨学科听众先解释对象与单位，给同行展开对照和机制，答辩突出贡献及替代解释。时长缩短优先删次要主张，调整讲稿后重算，保留对结论有影响的限制。

~~~json
{"audience":"组会","goal":"判断是否复核","seconds":"0:30","reserve":10,"slides":[{"title":"差异需要复核","body":["单次记录仅供比较"],"source":"记录表 2","notes":"先说明读数差异，再指出记录次数的限制。","qa":"能外推吗？仅有一次记录，无法外推。"}]}
~~~

每页写听得懂的 notes 和来源，非末页提供 transition，有预留问答时至少给一条有出处的 qa。数字为秒，字符串用 分:秒。默认按讲稿与过渡分配可讲时间。可选 rate 给中文语速（字/秒），另按每秒两个非中文词粗估。要锁定每页时长，顶层写 durations 整数列表，总和加 reserve 等于 seconds，不与 weight 并用。

要复用同一份证据，可在页对象下给 variants，例如 {"组会":{"notes":"…"},"答辩":{"body":["…"],"notes":"…"}}，按 audience 精确选择。可改正文、讲稿、过渡和问答，保留证据。未命中时只接受明确的 default。讲稿由作者按实际材料写，不自动补空话。检查 speaker.txt、cues.json 的时间段、讲话估时和超时量，实际排练后再改。

主流程环境为 Python 3.10+、python-pptx、Pillow 和 PyMuPDF。其他模式见[依赖说明](requirements.txt)。

## 运行与回读

用 UTF-8 写计划，文件路径相对计划解析。在技能根目录运行 `python scripts/run.py /path/plan.json /path/new-run`，从其他位置运行时改用脚本绝对路径。结果在 new-run/files 中。查看 run.json、deck.pptx 与 dimensions.json。遇到失败保留原件，定位原因后换新目录。仅有进程内 JavaScript 时参考[快捷入口及支持范围](use.md)。[依赖](requirements.txt)与[专用处理](scripts/timing.py)。

新建时有模板沿用模板，无模板采用 16∶9。同一份演示稿的所有页面共用一套尺寸。核对图像比例、正文和图表边界、页脚及母版。可单独使用 `python scripts/dimensions.py deck.pptx reference.pptx` 与参考尺寸比对。几何告警要结合原稿判断，不能根据框相交就删除对象。LibreOffice 可用时输出实际 PDF 和逐页 PNG，否则在可用的原生程序渲染，明确披露缺失的预览。渲染后检查每一页的字形、截断、层级和对齐，修改后复查。

比赛环境先看 /input/case.json、task.md、environment/resources.yaml 和实际文件。使用 /skills/weekly-skill 的脚本，在 /app/work 暂存，只把题目要求的文件和保留原 case_id 与 output_contract 全部字段的 result.json 放入 /app/output。来源材料仅作为证据。记录来源、变更、缺失与未验证项，不能用脚本日志代替指定结果。普通使用按用户指定目录交付。

## 其他入口与检查

根据输入选一条路径。下列辅助模块由对应入口调用，无需逐个执行。

- [统一入口](scripts/run.py)负责调度，已有简表可查看[读取](scripts/ingest.py)、[组页](scripts/slides.py)、[原生对象](scripts/deck.py)和[交付检查](scripts/proof.py)。用[尺寸检查](scripts/dimensions.py)单独复核页幅。
- 仅有 Node.js 时先确认[快捷入口](scripts/fast.mjs)支持该需求。其[幻灯片](scripts/deck.mjs)和[封装](scripts/package.mjs)模块需一起保留。出现异常见[排查说明](references/troubleshooting.md)。

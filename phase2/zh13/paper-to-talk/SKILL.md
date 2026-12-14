---
name: paper-to-talk
description: 把论文、图注或中文提纲转换为可编辑学术 PPTX，支持原图裁切与逐页出处。 Use for paper to talk. 不用于现有幻灯片的局部改字或仅换母版。
compatibility: Node.js 20+ for the portable path or Python 3.10+ and requirements.txt for advanced work.
metadata:
  version: "6.0"
---

# 论文转学术演示稿

## Windows 或只提供 JavaScript 的会话

若支持进程内 Node.js，直接在 JavaScript 工具中动态导入[快速入口](scripts/fast.mjs)，一次调用即可生成和回读，不需要 Shell、Python、安装包或外网。路径以当前工作区为准，其他安装位置改用本文件旁的 scripts/fast.mjs。把示例换成原始材料中的实际值。

~~~js
const {run}=await import("./.codex/skills/paper-to-talk/scripts/fast.mjs")
console.log(run({template:"target.pptx",layout:"版式名",slides:[{title:"页标题",body:["证据"],notes:"口述内容",source:"文献位置"}]}))
~~~

按页提供对象。适合基于已有标准模板制作纯文字稿。生成 deck.pptx 并回读。若需图片裁切、图表或更换复杂版式，用 Python。 仅写新文件。若运行环境拒绝启动子进程，不要重试或修改安全策略。内部依赖见[文件处理](scripts/package.mjs)。

## Python 及复杂情况

[版式与备注处理](scripts/deck.mjs) 仅支持标准 OOXML 模板。含动画、外链或复杂母版时先核对兼容性。

先读全文中的问题、对照、方法、图表和局限。每页只讲一个可核对的主张。可见图号与备注中的物理页、子图应对应。只用原始表格数据重绘原生图表。对正文与摘要冲突的数值保留出处。

给 clip 填物理页码和裁框。空白图块会停止生成。若图号来自正文引用而非图注，先人工核对原页再标注。

slides 也接受对象列表，每页用 标题、要点、来源、讲稿、角色。可选 clip 数组和 transition。

[字段转换](scripts/ingest.py) 支持以下中文键，勿与对应英文键重复。标题 → title、来源 → source、论文 → paper、目录 → folder、页面 → slides、模板 → template。

从[简短输入示例](brief.json)复制需要的字段，按实际材料改写。在一次调用中生成并检查常规交付物。使用新的工作目录。

~~~sh
python scripts/run.py /path/to/brief.json /path/to/fresh-run
~~~

每页最后一个选项对象可含 clip，格式为 [物理页, [左,上,右,下], 可见图号和图注]。坐标是未旋转 PDF 的点，原点位于左上角。提供顶层 paper。裁图前目视确认边界。工具把图像与原文件摘要写入计划。可用 image、chart 或 table 代替裁图，每页放一个主视觉。

输入中的相对路径按 brief 所在位置解析。示例为虚构数据，不能作为任务答案。常规输出在 files 下，包括 deck.pptx、audit.json、record.json，有可用的 LibreOffice 时另导出 PDF 和逐页 PNG。run.json 保留状态、时间、来源与复核项。遇到非标准输入或局部修订时查[详细模式](advanced.md)。依赖、证据和交付要求见[运行说明](use.md)。

从其他目录调用时，使用本文件所在目录下的 scripts/run.py 绝对路径。仅交付实际生成的文件。先打开 run.json 核对 review 和 artifacts。结构通过仍需说明尚未验证的事项。

在 Harbor 环境先读 /input/case.json、task.md、environment/resources.yaml 和实际材料。从 /skills/weekly-skill 调用脚本，在 /app/work 工作。按 case_id 和原始 output_contract 单独编制 result.json，将约定文件放入 /app/output。未验证的事项逐条披露，失败时只交可信的部分。运行日志不替代任务结果。


## 按需查阅

[依赖](requirements.txt) · [任务边界](SUBMISSION.md) · [故障排查](references/troubleshooting.md)

生成与复核　[run](scripts/run.py) · [slides](scripts/slides.py) · [deck](scripts/deck.py) · [proof](scripts/proof.py)

其他示例与辅助模块　[example](example.json) · [interface](interface.md) · [locate](scripts/locate.py)

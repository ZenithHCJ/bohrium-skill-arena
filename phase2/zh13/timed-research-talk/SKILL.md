---
name: timed-research-talk
description: 制作限时答辩、组会汇报 PPTX 和逐页讲稿，保留问答与排练时间。 Use for timed research talk. 不用于仅修改母版或无时长要求的论文转换。
compatibility: Node.js 20+ for the portable path or Python 3.10+ and requirements.txt for advanced work.
metadata:
  version: "6.0"
---

# 按受众和时长组织学术报告

## Windows 或只提供 JavaScript 的会话

若支持进程内 Node.js，直接在 JavaScript 工具中动态导入[快速入口](scripts/fast.mjs)，一次调用即可生成和回读，不需要 Shell、Python、安装包或外网。路径以当前工作区为准，其他安装位置改用本文件旁的 scripts/fast.mjs。把示例换成原始材料中的实际值。

~~~js
const {run}=await import("./.codex/skills/timed-research-talk/scripts/fast.mjs")
console.log(run({seconds:90,reserve:15,slides:[{title:"问题",body:["证据"],source:"出处",notes:"口述",transition:"下一页"}, {title:"结论",body:["范围"],source:"出处",notes:"口述",qa:"问与答"}]}))
~~~

可选 template、layout。总时长及问答用整数秒或 m:ss。每页必须给口述、来源，非末页给 transition，有问答时末页给 qa。输出 deck.pptx 与 cues.json。估时只计讲稿与过渡，出现 underfilled 时据材料补写。 仅写新文件。若运行环境拒绝启动子进程，不要重试或修改安全策略。内部依赖见[文件处理](scripts/package.mjs)。

## Python 及复杂情况

[版式与备注处理](scripts/deck.mjs) 仅支持标准 OOXML 模板。含动画、外链或复杂母版时先核对兼容性。

先写听众需要做的判断，再取舍背景、方法和证据。组会讲未决问题，评审讲比较基准与可行边界，答辩讲贡献与替代解释。备注写可讲的解释，过渡说明下一页要回答什么。用真实证据回答质疑，保留提问时间。

短备注默认结合本页标题、正文、图注和末页结果预告组织口述草稿。指定逐字稿时设 expand_notes 为 false。检查 cues.json 逐页估时与缺口。证据太少时缩短报告或追加有出处的解释，不读文件名和问答凑时间。

slides 可用中文页对象。总时长、预留问答可填整数秒或 分:秒。末页提供 qa，前页提供 transition。逐字稿关闭扩写。

[字段转换](scripts/ingest.py) 支持以下中文键，勿与对应英文键重复。标题 → title、来源 → source、论文 → paper、目录 → folder、页面 → slides、模板 → template、总时长 → seconds、预留问答 → reserve、目标 → goal、听众 → audience。

从[简短输入示例](brief.json)复制需要的字段，按实际材料改写。在一次调用中生成并检查常规交付物。使用新的工作目录。

~~~sh
python scripts/run.py /path/to/brief.json /path/to/fresh-run
~~~

seconds 是总秒数，reserve 为问答秒数。为除末页以外的每页提供 transition，末页可带 qa。预留问答时至少提供一个有依据的问题和回答。默认按扩写后的讲稿长度分配整数秒，也可用正数 weight。cues.json 标出估算不足和超时，核对合计后仍需实际排练。时间不足优先删去次要论点。

输入中的相对路径按 brief 所在位置解析。示例为虚构数据，不能作为任务答案。常规输出在 files 下，包括 deck.pptx、audit.json、record.json，有可用的 LibreOffice 时另导出 PDF 和逐页 PNG。run.json 保留状态、时间、来源与复核项。遇到非标准输入或局部修订时查[详细模式](advanced.md)。依赖、证据和交付要求见[运行说明](use.md)。

从其他目录调用时，使用本文件所在目录下的 scripts/run.py 绝对路径。仅交付实际生成的文件。先打开 run.json 核对 review 和 artifacts。结构通过仍需说明尚未验证的事项。

在 Harbor 环境先读 /input/case.json、task.md、environment/resources.yaml 和实际材料。从 /skills/weekly-skill 调用脚本，在 /app/work 工作。按 case_id 和原始 output_contract 单独编制 result.json，将约定文件放入 /app/output。未验证的事项逐条披露，失败时只交可信的部分。运行日志不替代任务结果。


## 按需查阅

[依赖](requirements.txt) · [任务边界](SUBMISSION.md) · [故障排查](references/troubleshooting.md)

生成与复核　[run](scripts/run.py) · [slides](scripts/slides.py) · [deck](scripts/deck.py) · [proof](scripts/proof.py)

其他示例与辅助模块　[example](example.json) · [interface](interface.md)

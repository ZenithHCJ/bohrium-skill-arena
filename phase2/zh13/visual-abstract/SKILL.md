---
name: visual-abstract
description: 用中文实验记录、CSV 或 TSV 制作一页图形摘要和带正负方向的对比图。 Use for visual abstract. 不用于独立装置接线图或汇报幻灯片。
compatibility: Node.js 20+ for the portable path or Python 3.10+ and requirements.txt for advanced work.
metadata:
  version: "6.0"
---

# 科研图形摘要

## Windows 或只提供 JavaScript 的会话

若支持进程内 Node.js，直接在 JavaScript 工具中动态导入[快速入口](scripts/fast.mjs)，一次调用即可生成和回读，不需要 Shell、Python、安装包或外网。路径以当前工作区为准，其他安装位置改用本文件旁的 scripts/fast.mjs。把示例换成原始材料中的实际值。

~~~js
const {run}=await import("./.codex/skills/visual-abstract/scripts/fast.mjs")
console.log(run({title:"标题",question:"问题",method:"方法",condition:"条件",result:"结果",limit:"范围",source:"来源",data_file:"data.csv"}))
~~~

标准四列表头依次为组别、数值、单位、出处。也可用 values 替换 data_file，传 1 至 5 行同单位四元组数组。一次生成 delivery 中的 figure.svg、figure.png、位图 PDF 和 measurements.json。带引号的表格请用 Python。 自动读取 Windows 本机中文字体。其他环境可在对象中传 fontPath 指向有权使用的中文 TrueType 字体。 仅写新文件。若运行环境拒绝启动子进程，不要重试或修改安全策略。内部依赖见[文件处理](scripts/canvas.mjs)。

## Python 及复杂情况

核对表头、实验条件、单位和有效位数。只比较同量纲数值，负值、零值与缺失值分开。标题点明结论，左侧交代问题与方法，右侧保留条件和结果。只有定性证据或需要编辑原图时改用[其他模式](advanced.md)。

把 values 中每组的出处写入 value_sources，顺序和数量要一致。若有不同单位，分别出图。检查 measurements.json 中的正负方向和来源。负号允许使用数学减号，数值可直接给数字。

data_file 接收 CSV 或 TSV，表头为 组别,数值,单位,出处。空值和混合单位需先核对。

[字段转换](scripts/ingest.py) 支持以下中文键，勿与对应英文键重复。标题 → title、来源 → source、论文 → paper、目录 → folder、数据表 → data_file、研究问题 → question、方法 → method、条件 → condition、结果 → result、范围 → limit。

从[简短输入示例](brief.json)复制需要的字段，按实际材料改写。在一次调用中生成并检查常规交付物。使用新的工作目录。

~~~sh
python scripts/run.py /path/to/brief.json /path/to/fresh-run
~~~

values 是一至四个标签与十进制数值字符串对。unit 包含指标与单位，condition 写对照条件，limit 写解释边界。数字不要含百分号或千位分隔符。百分号放在 unit。图中使用同一零基线，工具回读实际条长与符号。可在 note 写不确定性。过长的标签会要求缩写，不截断测量值。

输入中的相对路径按 brief 所在位置解析。示例为虚构数据，不能作为任务答案。常规输出在 files 下，包括 figure.svg、figure.pdf、figure.png。run.json 保留状态、时间、来源与复核项。遇到非标准输入或局部修订时查[详细模式](advanced.md)。依赖、证据和交付要求见[运行说明](use.md)。

从其他目录调用时，使用本文件所在目录下的 scripts/run.py 绝对路径。仅交付实际生成的文件。先打开 run.json 核对 review 和 artifacts。结构通过仍需说明尚未验证的事项。

在 Harbor 环境先读 /input/case.json、task.md、environment/resources.yaml 和实际材料。从 /skills/weekly-skill 调用脚本，在 /app/work 工作。按 case_id 和原始 output_contract 单独编制 result.json，将约定文件放入 /app/output。未验证的事项逐条披露，失败时只交可信的部分。运行日志不替代任务结果。


## 按需查阅

[依赖](requirements.txt) · [任务边界](SUBMISSION.md) · [故障排查](references/troubleshooting.md)

生成与复核　[run](scripts/run.py) · [proof](scripts/proof.py) · [graphics](scripts/graphics.py) · [figure_guard](scripts/figure_guard.py)

原图编辑　[local_edit](scripts/local_edit.py) · [revision](scripts/revision.py)

其他示例与辅助模块　[example](example.json) · [abstract](scripts/abstract.py)

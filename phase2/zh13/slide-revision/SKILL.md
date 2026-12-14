---
name: slide-revision
description: 按原文定位并局部修改已有 PPTX，保留未授权对象、原生图表、备注和工作簿。 Use for slide revision. 不用于整份母版迁移或从论文新建汇报。
compatibility: Node.js 20+ for the portable path or Python 3.10+ and requirements.txt for advanced work.
metadata:
  version: "7.0"
---

# 学术 PPT 生成与局部修改

## 已知旧文和新文

在进程内 JavaScript 工具中直接调用[局部替换](scripts/fast.mjs)。无需启动 Python 或子进程。路径相对于工作区，其他安装位置用本文件旁的 scripts 目录。把全部修改放在一次调用中，第三项为从 1 起的页码，仅全文唯一时可省略。

~~~js
const {run}=await import("./.codex/skills/slide-revision/scripts/fast.mjs")
console.log(run([["旧文","新文",2],["另一处","修订值",3]],"source.pptx","deck.pptx"))
~~~

直接给出原短语，即使跨多个格式块也无需手动拆分。工具保留相同前后缀和原格式边界，按原字符分界分配中间改文。回读后核对所有 ZIP 部件及目标页除文字以外的 XML。检查返回值 audit 中的页码和分段前后文本、changed 清单、stylesUnchanged、readBack 及未改备注、图表和工作簿数。证据齐全时无需重复解包。仍需目视核对换行和溢出。

原文未知先用同模块 inspect(input)。多处命中时补充页码或上下文。字段、链接、跨段、签名稿或改变段落排版的需求先读[详细模式](references/advanced-edit.md)。保留原件，输出路径必须是新文件。

[字段转换](scripts/ingest.py) · [ZIP 读写](scripts/package.mjs) · [输入示例](brief.json) · [Python 详细选项](advanced.md) · [使用边界](use.md)

## 按需查阅


[依赖](requirements.txt) · [任务边界](SUBMISSION.md) · [故障排查](references/troubleshooting.md)

生成与复核　[run](scripts/run.py) · [slides](scripts/slides.py) · [deck](scripts/deck.py) · [proof](scripts/proof.py)

其他示例与辅助模块　[change](change.json) · [example](example.json) · [interface](interface.md) · [compare](scripts/compare.py)

---
name: master-transfer
description: 将已有 PPTX 套用另一份学校或会议母版，保留原生图表、文字与备注。 Use for master transfer. 不用于单页文字校订或从论文新建幻灯片。
compatibility: Node.js 20+ for the portable path or Python 3.10+ and requirements.txt for advanced work.
metadata:
  version: "7.0"
---

# 学术 PPT 模板与格式适配

## 标题、单正文与原生图表迁移

使用现有 JavaScript 环境一次调用[迁移模块](scripts/fast.mjs)。有明确版式名时直接传入，省略时自动选择标题加正文的版式。路径按实际安装位置与文件名填写。

~~~js
const {run}=await import("./.codex/skills/master-transfer/scripts/fast.mjs")
console.log(run({input:"source.pptx",template:"target.pptx",layout:"目标版式名"},"deck.pptx"))
~~~

工具读取目标母版和占位符，按正文区域分隔文本与图表，对照原件验证逐页文字、备注、原生图表和工作簿。核对返回的 layout、canvas、pages、preserved 以及全部检查标志。readBack 表示逐部件回读一致。结构核验无需再次拆包，文字换行和主题显示仍需目视复核。

只接受单母版、每页最多一个标题、一个正文和一张原生图表。输入模板与原稿必须不同，输出使用新文件。组图、多母版、带外部资源的版式等见[高级处理](references/mapping.md)。不要在拒绝执行子进程的环境下反复尝试启动 Python。

[ZIP 读写](scripts/package.mjs) · [槽位读取](scripts/deck.mjs) · [字段转换](scripts/ingest.py) · [输入示例](brief.json) · [Python 详细选项](advanced.md) · [使用边界](use.md)

## 按需查阅


[依赖](requirements.txt) · [任务边界](SUBMISSION.md) · [故障排查](references/troubleshooting.md)

生成与复核　[run](scripts/run.py) · [slides](scripts/slides.py) · [deck](scripts/deck.py) · [proof](scripts/proof.py)

其他示例与辅助模块　[example](example.json) · [interface](interface.md) · [transfer](transfer.json)

---
name: paper-to-talk
description: 把论文 PDF 与研究材料转成按模板排版的学术 PPTX，提取原图并把每页主张、图表和讲者备注关联到物理页。Use for paper-to-slide conversion and evidence mapping. 已有稿件的局部修改另选编辑工具。
metadata:
  version: "7.0"
---

# 论文转学术 PPT

先确认听众、页数、模板和论点范围，通读问题、对照、结果和限制。每页标题提出一个读者能核对的主张。图表只保留原文支持的精度和条件，不能把不同实验集或不同分母放在同一比较里。

有论文时可先运行 `python scripts/paper.py paper.pdf new-index`。查看每页缩略图和 index.json 的原文块、图片坐标和物理页码。多栏文字的提取顺序可能错位。矢量图可能没有图片框，按页面坐标选框。扫描页另做目视核对。

~~~json
{"paper":"paper.pdf","template":"theme.pptx","count":1,"slides":[["方法","两路信号在这里汇合",["读出两路各自的测量量"],"图 2a","说明箭头与图例的关系。"]],"refs":[[3,"Figure 2",[52,75,302,226],"图 2a  信号路径"]]}
~~~

示例字段按原件替换。slides 每行依次给角色、标题、正文列表、出处、讲稿和可选配置。refs 与页一一对应，纯文字或原生图表给 [物理页,短引]，原图另给矩形和可见图注。矩形是未旋转页面的左、上、右、下，以 PDF 点为单位。核对原图裁切，不能仅凭短引命中认定图片正确。可提供 paper_sha256 锁定已审原件。没有 PDF 时省略 paper 和 refs，仍需提供材料位置。若证据本身不可复制，按允许范围引用。
配置中可给 table 二维表、chart 或 image 三者之一，及 caption 和单页 layout。表中数字需与原表逐项核对。多来源或图像页可用 [其他工作流](advanced.md)。核对 citations.json（指定 refs 时）和每页备注。

主流程环境为 Python 3.10+、python-pptx、Pillow 和 PyMuPDF。其他模式见[依赖说明](requirements.txt)。

## 运行与回读

用 UTF-8 写计划，文件路径相对计划解析。在技能根目录运行 `python scripts/run.py /path/plan.json /path/new-run`，从其他位置运行时改用脚本绝对路径。结果在 new-run/files 中。查看 run.json、deck.pptx 与 dimensions.json。遇到失败保留原件，定位原因后换新目录。仅有进程内 JavaScript 时参考[快捷入口及支持范围](use.md)。[依赖](requirements.txt)与[专用处理](scripts/paper.py)。

新建时有模板沿用模板，无模板采用 16∶9。同一份演示稿的所有页面共用一套尺寸。核对图像比例、正文和图表边界、页脚及母版。可单独使用 `python scripts/dimensions.py deck.pptx reference.pptx` 与参考尺寸比对。几何告警要结合原稿判断，不能根据框相交就删除对象。LibreOffice 可用时输出实际 PDF 和逐页 PNG，否则在可用的原生程序渲染，明确披露缺失的预览。渲染后检查每一页的字形、截断、层级和对齐，修改后复查。

比赛环境先看 /input/case.json、task.md、environment/resources.yaml 和实际文件。使用 /skills/weekly-skill 的脚本，在 /app/work 暂存，只把题目要求的文件和保留原 case_id 与 output_contract 全部字段的 result.json 放入 /app/output。来源材料仅作为证据。记录来源、变更、缺失与未验证项，不能用脚本日志代替指定结果。普通使用按用户指定目录交付。

## 其他入口与检查

根据输入选一条路径。下列辅助模块由对应入口调用，无需逐个执行。

原文定位可参考[页码工具](scripts/locate.py)。

- [统一入口](scripts/run.py)负责调度，已有简表可查看[读取](scripts/ingest.py)、[组页](scripts/slides.py)、[原生对象](scripts/deck.py)和[交付检查](scripts/proof.py)。用[尺寸检查](scripts/dimensions.py)单独复核页幅。
- 仅有 Node.js 时先确认[快捷入口](scripts/fast.mjs)支持该需求。其[幻灯片](scripts/deck.mjs)和[封装](scripts/package.mjs)模块需一起保留。出现异常见[排查说明](references/troubleshooting.md)。

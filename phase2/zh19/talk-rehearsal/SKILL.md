---
name: talk-rehearsal
description: 按听众、总时长与问答预留制作中文汇报 PPT、逐页讲稿、过渡和提示表。Use for time-budgeted research talks. 原样迁移请用母版工具。
metadata:
  version: "19.1"
  compatibility: Python 3.10+ with local files and a writable output folder. PyMuPDF, python-pptx, lxml and Pillow. LibreOffice is optional for automatic PDF and PNG previews.
---

# 按听众与时长组织学术汇报

示例从技能根目录调用。换工作目录时把 scripts/run.py 换成实际脚本路径，输入和输出相对于当前工作目录。

## 用法与示例

按听众选一个需要解答的问题。明确总秒数、提问秒数和叙述重点。先写必讲内容与过渡，再把可删例子另起一行放在 + 后。问答用 ? 后写问题和有依据的回答。~ 后写过渡语。多种讲稿可逐行写 >[听众名] 文本，有对应版本则替代普通讲稿。未匹配时保留基础稿并提示。专业术语首次出现时用听众能理解的语言解释。

用普通 Markdown 提纲，每页从 # 加空格和主张开始。短横线写正文，> 后写讲稿，@ 写出处。下例仅示语法。每页可选一项原生柱图、表格或图片。柱图用 = 指标和单位 | 类别=读数，各类别竖线分隔。原生表格每行用一对竖线包住，各格用竖线分开，不写 Markdown 分隔线。图片用 ! 加 PNG 或 JPEG 相对提纲的路径。

```text
# 两组观察值存在差异
- 说明测量条件和比较范围
= 时间 (ms) | 甲=14.20 | 乙=12.10
@ 研究记录的表 1
> 讲清样本来源、测量差异和不能推断的结论。
```

指定 --template 时保留真实母版，--layout 指定唯一的版式名。模板里的示例页会移除。运行前确认模板不含需要保留的正文。没有模板时新建 16∶9。不得靠脚本猜测原文或编造数字。

```sh
python scripts/run.py talk.md --audience 跨专业组会 --seconds 300 --reserve 40 --template theme.pptx -o result
```

--rate 给估算的每秒中文字符数，默认 4。可选 --paper 时用 @ 物理页码 | 原文短引。对照 cues.json 和备注，真人排练后再调。核心稿超时必须主动精简并重跑。问答时间不分给正文。

## 遇到异常时

先从可删例子中缩减内容。若核心稿仍超时，保留证据与限制，删去重复叙述，再用相同预算复跑。未提供对应听众版本时检查基础稿。

核对逐页秒数之和加预留时间是否等于总预算。逐页备注应与 cues.json 对应。朗读公式、展示图片所需时间按实际排练修订。

## 验收与交付

使用 Python 3.10+，依赖见 [requirements.txt](requirements.txt)。输入用 UTF-8，输出选择空目录。保留原件，重试时只修受影响内容。交付可编辑 PPTX，按原件或模板统一整册尺寸。查看 result.json 和逐页实物。可用 LibreOffice 时自动导出 PDF、PNG，缺少时在目标编辑器打开并另行导出。不得声称已完成未执行的渲染。 查看 preview_status。需要预览时加 --preview required，未装渲染器应保留待核稿。

查看 result.json 的来源、改动、未解决项和文件哈希。出现 partial 时仅交待核稿，blocked 时修正输入。review_required 需对照实际作品复核。

有 case.json 时加 --case 并给出其路径。对照原始 output_contract 核对字段、类型和文件名。若 result.json 出现 contract_check.missing，按材料补齐并复核，缺少依据时保留说明。一般任务使用用户指定的交付目录。

在玻尔环境读取 /input/case.json、task.md 和资源清单。在 /app/work 调用 /skills/weekly-skill/scripts/run.py，附 --case /input/case.json。按实际要求将 case_id、result.json、可编辑成果和已渲染预览一起交到 /app/output。

排查时按需查看 [输入和记录](scripts/entry.py) · [版式与预览](scripts/office.py) · [提纲与原生对象](scripts/outline.py) · [运行入口](scripts/run.py)。

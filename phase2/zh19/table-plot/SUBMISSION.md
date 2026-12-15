# 科研数据图表生成与编辑

## 好任务

从 CSV 或 TSV 原始测量表生成、修订科研柱状图、折线图和点图，保留源行、单位和缺测。

## 好作品

让图元 ID 对应原始记录行。即使修改图种和配色，仍可逐行比对数值与缺测。多变量混合单位需要先拆分。

## 好效果

交付可编辑 figure.svg、矢量 figure.pdf 和由 PDF 实际渲染的 figure.png。用 --dpi 设置预览分辨率。检查文字、图例、交叉、缺测和最终使用尺寸。 用[入口和调用示例](SKILL.md)复跑，保留第一次可用结果。查看 result.json 的来源、改动、未解决项和文件哈希。出现 partial 时仅交待核稿，blocked 时修正输入。review_required 需对照实际作品复核。

## 作品目录

[GitHub 源码与用法](https://github.com/ZenithHCJ/bohrium-skill-arena/tree/main/phase2/zh19/table-plot) · [链接文件](GITHUB_URL.txt)

## 本地复核

对同一份四行示教表换色，保留精度和缺测。另一份折线示例在缺失位置断开，未插值。 这些是本地示例的结果，实际任务仍需按原材料核对。

# 科研示意图生成与编辑

## 好任务

把科研图注、概念层级或流程关系画成分组示意图，支持改名与重新排布。

## 好作品

将语义清单和坐标分开。改动标签或顺序后重排可编辑节点，按稳定的 ID 复核邻接关系。多层嵌套需另做细化。

## 好效果

交付可编辑 figure.svg、矢量 figure.pdf 和由 PDF 实际渲染的 figure.png。从清单新建时另有 figure.drawio，局部改字沿用原图格式。用 --dpi 设置预览分辨率。检查文字、图例、交叉、缺测和最终使用尺寸。 用[入口和调用示例](SKILL.md)复跑，保留第一次可用结果。查看 result.json 的来源、改动、未解决项和文件哈希。出现 partial 时仅交待核稿，blocked 时修正输入。review_required 需对照实际作品复核。

## 作品目录

[GitHub 源码与用法](https://github.com/ZenithHCJ/bohrium-skill-arena/tree/main/phase2/zh19/semantic-schematic) · [链接文件](GITHUB_URL.txt)

## 本地复核

两路记录向同一模块汇合。只替换一个 SVG 节点的文字，其他标签与图稿原件保持不变。 这些是本地示例的结果，实际任务仍需按原材料核对。

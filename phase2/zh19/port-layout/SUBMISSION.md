# 实验装置图与技术路线图

## 好任务

把设备接线记录、接口表或阶段依赖重排成可编辑装置图、反馈回路或技术路线图。

## 好作品

布局时暂时忽略回边，连线时恢复原方向。沿障碍边界寻找正交路径，转角、交叉和重合会增加路径代价。接口保存在连接元数据和清单内。机械剖视和三维装配需要专用工具。

## 好效果

交付可编辑 figure.svg、矢量 figure.pdf 和由 PDF 实际渲染的 figure.png。另含原生节点和连接的 figure.drawio。用 --dpi 设置预览分辨率。检查文字、图例、交叉、缺测和最终使用尺寸。 用[入口和调用示例](SKILL.md)复跑，保留第一次可用结果。查看 result.json 的来源、改动、未解决项和文件哈希。出现 partial 时仅交待核稿，blocked 时修正输入。review_required 需对照实际作品复核。

## 作品目录

[GitHub 源码与用法](https://github.com/ZenithHCJ/bohrium-skill-arena/tree/main/phase2/zh19/port-layout) · [链接文件](GITHUB_URL.txt)

## 本地复核

移动一个设备，回读四组端口及连线，连接不变而路径更新。单独换错一个接口时，检查记录提示不一致。 这些是本地示例的结果，实际任务仍需按原材料核对。

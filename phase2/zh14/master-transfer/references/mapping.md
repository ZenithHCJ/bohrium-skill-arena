[版式与备注处理](../scripts/deck.mjs) 仅支持标准 OOXML 模板。含动画、外链或复杂母版时先核对兼容性。

确认原稿和目标模板的身份，按目标标题与正文占位符迁移，保留原页序、原生图表和讲者备注。核对目标母版、图表数据、页脚和可编辑性。多列、动画、外链、富公式或分组对象先查[详细模式](../advanced.md)。

图表与正文按字量分栏，保留原生数据。迁移后按页查看 run.json 的 layout_map，核对源版式、目标版式及讲者备注。多栏模板先确认槽位映射。

若同目录只有一份原稿和一份命名含 target、模板或母版的目标稿，可用 folder 自动匹配。layout 可用带空格的版式名。

[字段转换](../scripts/ingest.py) 支持以下中文键，勿与对应英文键重复。标题 → title、来源 → source、论文 → paper、目录 → folder、原稿 → input、模板 → template、版式 → layout。

从[简短输入示例](../brief.json)复制需要的字段，按实际材料改写。在一次调用中生成并检查常规交付物。使用新的工作目录。

~~~sh
python scripts/run.py /path/to/brief.json /path/to/fresh-run
~~~

input 为原稿，template 为目标 PPTX。layout 可选，使用真实名称或从 0 起算的跨母版索引。未指定时优先单一大正文槽。自动分栏适用于单正文、单原生图表的常规内容页。目标框宽高为零时尝试继承布局尺寸。不能确定时保留错误记录并改用详细映射。

输入中的相对路径按 brief 所在位置解析。示例为虚构数据，不能作为任务答案。常规输出在 files 下，包括 deck.pptx、audit.json、record.json，有可用的 LibreOffice 时另导出 PDF 和逐页 PNG。run.json 保留状态、时间、来源与复核项。遇到非标准输入或局部修订时查[详细模式](../advanced.md)。依赖、证据和交付要求见[运行说明](../use.md)。

从其他目录调用时，使用本文件所在目录下的 scripts/run.py 绝对路径。仅交付实际生成的文件。先打开 run.json 核对 review 和 artifacts。结构通过仍需说明尚未验证的事项。

在 Harbor 环境先读 /input/case.json、task.md、environment/resources.yaml 和实际材料。从 /skills/weekly-skill 调用脚本，在 /app/work 工作。按 case_id 和原始 output_contract 单独编制 result.json，将约定文件放入 /app/output。未验证的事项逐条披露，失败时只交可信的部分。运行日志不替代任务结果。



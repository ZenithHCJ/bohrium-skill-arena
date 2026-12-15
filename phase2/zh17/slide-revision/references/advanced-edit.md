**Load During Phase 3** · 主路径不够用、需要增页或图片替换时读。

对于已有文件，先确认获准修改的页和对象。直接提供目标页、原文及新文即可。原文不符应停止。仅按要求修改备注。不要把已有文件整份重建来完成局部编辑。

修改单栏纯文本段落时，默认只在目标框内调整过大的字号。要求严格保留格式时在对应 patch 加 preserve_style 为 true。原文不唯一时按对象编号定位，先核对旧值。

replacements 每项给 [旧文,新文] 或 [旧文,新文,页码]。仅允许在同一段落内命中一次，跨页重复时必须指定页码。

`字段转换` 支持以下中文键，勿与对应英文键重复。标题 → title、来源 → source、论文 → paper、目录 → folder、原稿 → input、替换 → replacements。

从[简短输入示例](../brief.json)复制需要的字段，按实际材料改写。在一次调用中生成并检查常规交付物。使用新的工作目录。

~~~sh
python scripts/run.py /path/to/brief.json /path/to/fresh-run
~~~

patches 中每页出现一次。title 和 body 分别给 [精确旧文,新文]。单一纯文本 run 的新文可写成段落列表，拆开声明、证据和来源。已有多段、图像或单元格请用 edits 直接指明对象。保留原生工作簿。文本扩展可能溢出，不在未授权页自动调整。输出文件与原稿必须分别保留。

输入中的相对路径按 brief 所在位置解析。示例为虚构数据，不能作为任务答案。常规输出在 files 下，包括 deck.pptx、audit.json、record.json，有可用的 LibreOffice 时另导出 PDF 和逐页 PNG。run.json 保留状态、时间、来源与复核项。遇到非标准输入或局部修订时查[详细模式](../advanced.md)。依赖、证据和交付要求见[运行说明](../use.md)。

从其他目录调用时，使用本文件所在目录下的 scripts/run.py 绝对路径。仅交付实际生成的文件。先打开 run.json 核对 review 和 artifacts。结构通过仍需说明尚未验证的事项。

在 Harbor 环境先读 /input/case.json、task.md、environment/resources.yaml 和实际材料。从 /skills/weekly-skill 调用脚本，在 /app/work 工作。按 case_id 和原始 output_contract 单独编制 result.json，将约定文件放入 /app/output。未验证的事项逐条披露，失败时只交可信的部分。运行日志不替代任务结果。



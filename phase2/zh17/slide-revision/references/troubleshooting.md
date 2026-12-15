**Load On Failure** · 仅当出现 pending / blocked / repairs 需要处置时读。

# 交付前排查

修改单栏纯文本段落时，默认只在目标框内调整过大的字号。要求严格保留格式时在对应 patch 加 preserve_style 为 true。原文不唯一时按对象编号定位，先核对旧值。

若未找到文件，从 brief 所在目录核对相对路径。来源数值不一致时按条件和单位分组，保留双方页码。无法核实时移除争议结论并记录原因。不要覆盖源文件。修复后换新目录重跑并查看 run.json 的 review。

## 运行状态与交付判定

从终端给出的新目录打开 run.json 看 repairs 和 pending，复核 files 下的 deck.pptx、dimensions.json 及逐页渲染。`文字检查`在 text_checks 中区分 PDF 实测、估算和需人工核对的范围。表格按单元格估算。无 PDF 时请在目标编辑器检查换行、表格和裁切。partial 仅提供 draft.pptx，说明待核页或对象，补齐后从原件重跑。单页失败只降级该页并记待核，其余页照常出稿，页数不变；超长文字先缩字号再按行截断，余文移入讲者备注的[未排入版面的原文]段。strict 为 true 时关闭容错。原件不符或无法可靠生成时先交修正清单。

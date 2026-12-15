**Load On Failure** · 仅当出现 pending / blocked / repairs 需要处置时读。

# 交付前排查

把 values 中每组的出处写入 value_sources，顺序和数量要一致。若有不同单位，分别出图。检查 measurements.json 中的正负方向和来源。负号允许使用数学减号，数值可直接给数字。

若未找到文件，从 brief 所在目录核对相对路径。来源数值不一致时按条件和单位分组，保留双方页码。无法核实时移除争议结论并记录原因。不要覆盖源文件。修复后换新目录重跑并查看 run.json 的 review。

## 运行状态与交付判定

核对 figure.svg、figure.pdf、figure.png 与 provenance.json。repairs 记录调整。若目录已存在，检查终端给出的新路径。pending 有内容时仅交待核稿，按标明的位置补证，再从原计划重跑。strict 为 true 时关闭容错。blocked 时查看 review.json，保留原件，先处理独立部分。

# Bohrium Skill Arena — 玻尔产品赛「文献阅读 / 学术写作」十题 Skill 集

郑大分站赛第一期 10 道赛题的参赛 Skill 集。每道题一个可被 Agent 调用的独立 Skill 包，
包含 `SKILL.md`、中间表示 schema 与确定性校验脚本（Python 3.10+，标准库为主，
PDF 解析需要 `pdfplumber`）。

## 目录

| 序号 | 赛题 | Skill | 说明 |
|-|-|-|-|
| 01 | 文献文档解析 | [`paper-evidence-parser`](paper-evidence-parser/) | 多栏阅读顺序、合并单元格表格、上下标候选、页码/bbox 回指 |
| 03 | 文献翻译 | [`paper-translation-auditor`](paper-translation-auditor/) | 术语锁定、逐段对齐、数字/单位/公式/引用机械校验 |
| 10 | 文献总结与结构化笔记 | [`evidence-linked-notes`](evidence-linked-notes/) | 按原文章节顺序、每条笔记回指原文段落 |
| 14 | Nanopublication | [`nanopub-builder`](nanopub-builder/) | 原子化断言、最小充分证据、TriG 导出 |
| 15 | 文献知识图谱构建 | [`paper-knowledge-graph`](paper-knowledge-graph/) | 多篇论文图谱、保守实体对齐、保留冲突条件 |
| 02 | 学术语言润色 | [`academic-edit-with-audit`](academic-edit-with-audit/) | 最小编辑、逐句改稿记录、限定强度守恒 |
| 04 | 参考文献与引用管理 | [`citation-integrity-checker`](citation-integrity-checker/) | 去重决策、首次出现顺序编号、引用位置核验 |
| 08 | 引言与相关工作写作 | [`evidence-led-introduction`](evidence-led-introduction/) | 证据驱动的研究空白与贡献对照 |
| 09 | 方法与实验章节写作 | [`reproducible-methods-writer`](reproducible-methods-writer/) | 从配置/日志提取参数、缺口显式标注 |
| 13 | LaTeX 写作与编译 | [`latex-build-doctor`](latex-build-doctor/) | 真实编译日志、引擎选择、诊断分类 |

## 使用

每个 Skill 目录可直接被支持 `SKILL.md` 的 Agent 加载。脚本以 CLI 形式调用，例如：

```bash
python paper-translation-auditor/scripts/text_guard.py corpus.json aligned.json --out audit.json
python latex-build-doctor/scripts/latex_build.py main.tex --out build/attempt-1
```

各 `SKILL.md` 写明了触发条件、输入输出、检查项与失败处理。

## 设计原则

1. **诚实状态优先**：`not_reported` / `unreadable` / `conflict` 与数值 0 严格区分。
2. **机械检查不等于科学判断**：脚本只保证结构化约束与可追溯性，语义仍需人工复核。
3. **不做预制答案**：脚本只提供校验与索引能力，不内置任何正式案例的结果。

## 本地评测

`tooling/` 下有一套不依赖模型的确定性评测回路（本仓库未包含，见赛事提交目录）：
frontmatter 契约、触发器一致性、15 个 CLI 用例、干净副本复现、打包一致性。

## 许可

MIT

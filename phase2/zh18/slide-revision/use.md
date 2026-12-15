

# 学术 PPT 生成与局部修改

## 已知旧文和新文

在进程内 JavaScript 工具中直接调用[局部替换](scripts/fast.mjs)。无需启动 Python 或子进程。路径相对于工作区，其他安装位置用本文件旁的 scripts 目录。把全部修改放在一次调用中，第三项为从 1 起的页码，仅全文唯一时可省略。

~~~js
const {run}=await import("./.codex/skills/slide-revision/scripts/fast.mjs")
console.log(run([["旧文","新文",2],["另一处","修订值",3]],"source.pptx","deck.pptx"))
~~~

直接给出原短语，即使跨多个格式块也无需手动拆分。工具保留相同前后缀和原格式边界，按原字符分界分配中间改文。回读后核对所有 ZIP 部件及目标页除文字以外的 XML。检查返回值 audit 中的页码和分段前后文本、changed 清单、stylesUnchanged、readBack 及未改备注、图表和工作簿数。证据齐全时无需重复解包。仍需目视核对换行和溢出。

原文未知先用同模块 inspect(input)。多处命中时补充页码或上下文。字段、链接、跨段、签名稿或改变段落排版的需求先读[详细模式](references/advanced-edit.md)。保留原件，输出路径必须是新文件。

[字段转换](scripts/ingest.py) · [ZIP 读写](scripts/package.mjs) · [输入示例](brief.json) · [Python 详细选项](advanced.md) · [使用边界](#详细参数)

## 按需查阅


[依赖](requirements.txt) · [任务边界](SUBMISSION.md) · [故障排查](references/troubleshooting.md)

生成与复核　[run](scripts/run.py) · [slides](scripts/slides.py) · [deck](scripts/deck.py) · [proof](scripts/proof.py)

其他示例与辅助模块　[change](change.json) · [example](example.json) · [interface](interface.md) · [compare](scripts/compare.py)


## 详细参数

# 使用与复核

用 Python 3.10+ 和 requirements.txt 所列依赖。常规绘图只需 PyMuPDF；演示文件通过 python-pptx、Pillow 与 PyMuPDF 处理，Office 渲染需要可用的 LibreOffice。仅在获准且缺少依赖时安装。没有渲染器时保留可编辑稿并记录待导出。脚本基于已审阅的内容计划，不替代对原始论文的阅读。使用者提供获准使用的素材与模板。

可选 folder 指向一个材料目录。只识别当前层的 PDF 和 PPTX，忽略 Office 临时文件。单篇 PDF 可自动配对。新建时识别唯一模板，局部编辑时识别唯一原稿。迁移时模板文件名可为 target、template、模板或目标模板，剩余唯一 PPTX 作原稿。存在歧义时显式提供路径，不根据日期猜测。

指定输入角色，避免把校样当作证据。paper 是 PDF，input 是待修改的原件，template 是目标模板。读取论文先核对摘要、方法、结果、正文图表和限制。图表冲突需要比较样品、分母、单位、误差定义和条件。引用位置在 source 或各页定位字段中给出。

可选 anchors 是 [物理页, 短原文] 的数组，提供 paper 后核对字串。图像或公式未匹配须目视核查。可选 facts 是 [来源标识, 指标, 条件, 单位, 十进制数值, 精确定位] 的数组。相同指标、条件和单位出现多个不同值时，保留所有记录，检查原表后填写 conflict_note 说明决定和未决项。不同单位先独立换算核对。脚本无法识别未录入的冲突，不能证明引文支持结论。

输出目录必须不存在。run.json 是工作记录，状态 started 表示尚未完成，failed 表示失败，review_required 表示需要复核。失败或不完整不计作成功。首轮留档后在新目录重跑。脚本计时不含 Agent 理解、编写计划或返工时间。比较效果时用同一输入、环境和预算，分别记录每次实际加载、运行和交付。不能用脚本耗时代表整体节省。不要将论文、示例输出或私有材料打进 Skill。

## 演示输入

新建时 slides 每项依次为 [叙事作用, 标题主张, 正文短句列表, 来源页与图表, 讲者备注, 可选对象]。可指定 count 与 template。模板中的示例页会被替换。用目标版式标题和正文槽，必要时标明 layout。每页备注保留口头解释，避免逐字重复正文。表格和图像占用主要内容区，文字保持简洁。若原稿为旧格式，先保留工作副本并用本地应用另存为 PPTX。详细参数见 [低层接口](interface.md)，其中 example.json 属于 deck.py，brief.json 属于 run.py。

核对导出的每一页，尤其关注中文断行、负号、公式、图号、裁边、角标和页脚。检查母版关系、底层工作簿与不可修改区域。图片、分组、动画、宏和外部链接的保真需要专门核验。无法安全映射的内容不要用整页截图替代。没有讲者备注的原件可按原样保留，明确要求新增备注时需在计划中提供对应内容。

本题示例依赖调用者的 PPTX。请把文件名和原文替换成目标文件中的实际值。若要从零创建演示输入，可先在本地用 python scripts/deck.py example.json demo 生成样稿，再以 demo/deck.pptx 为原稿，按实际版式和页内文字调整 brief.json。模板适配还需提供目标模板。

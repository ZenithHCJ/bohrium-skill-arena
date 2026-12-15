

# 按受众和时长组织学术报告

## Windows 或只提供 JavaScript 的会话

若支持进程内 Node.js，直接在 JavaScript 工具中动态导入[快速入口](scripts/fast.mjs)，一次调用即可生成和回读，不需要 Shell、Python、安装包或外网。路径以当前工作区为准，其他安装位置改用本文件旁的 scripts/fast.mjs。把示例换成原始材料中的实际值。

~~~js
const {run}=await import("./.codex/skills/timed-research-talk/scripts/fast.mjs")
console.log(run({seconds:90,reserve:15,slides:[{title:"问题",body:["证据"],source:"出处",notes:"口述",transition:"下一页"}, {title:"结论",body:["范围"],source:"出处",notes:"口述",qa:"问与答"}]}))
~~~

可选 template、layout。总时长及问答用整数秒或 m:ss。每页必须给口述、来源，非末页给 transition，有问答时末页给 qa。输出 deck.pptx 与 cues.json。估时只计讲稿与过渡，出现 underfilled 时据材料补写。 仅写新文件。若运行环境拒绝启动子进程，不要重试或修改安全策略。内部依赖见[文件处理](scripts/package.mjs)。

## Python 及复杂情况

[版式与备注处理](scripts/deck.mjs) 仅支持标准 OOXML 模板。含动画、外链或复杂母版时先核对兼容性。

先写听众需要做的判断，再取舍背景、方法和证据。组会讲未决问题，评审讲比较基准与可行边界，答辩讲贡献与替代解释。备注写可讲的解释，过渡说明下一页要回答什么。用真实证据回答质疑，保留提问时间。


slides 可用中文页对象。总时长、预留问答可填整数秒或 分:秒。末页提供 qa，前页提供 transition。逐字稿关闭扩写。

[字段转换](scripts/ingest.py) 支持以下中文键，勿与对应英文键重复。标题 → title、来源 → source、论文 → paper、目录 → folder、页面 → slides、模板 → template、总时长 → seconds、预留问答 → reserve、目标 → goal、听众 → audience。

从[简短输入示例](brief.json)复制需要的字段，按实际材料改写。在一次调用中生成并检查常规交付物。使用新的工作目录。

~~~sh
python scripts/run.py /path/to/brief.json /path/to/fresh-run
~~~

seconds 是总秒数，reserve 为问答秒数。为除末页以外的每页提供 transition，末页可带 qa。预留问答时至少提供一个有依据的问题和回答。默认按讲稿长度分配整数秒，也可用正数 weight。cues.json 标出估算不足和超时，核对合计后仍需实际排练。时间不足优先删去次要论点。

输入中的相对路径按 brief 所在位置解析。示例为虚构数据，不能作为任务答案。常规输出在 files 下，包括 deck.pptx、audit.json、record.json，有可用的 LibreOffice 时另导出 PDF 和逐页 PNG。run.json 保留状态、时间、来源与复核项。遇到非标准输入或局部修订时查[详细模式](references/workflows.md)。依赖、证据和交付要求见[运行说明](#详细参数)。

从其他目录调用时，使用本文件所在目录下的 scripts/run.py 绝对路径。仅交付实际生成的文件。先打开 run.json 核对 review 和 artifacts。结构通过仍需说明尚未验证的事项。

在 Harbor 环境先读 /input/case.json、task.md、environment/resources.yaml 和实际材料。从 /skills/weekly-skill 调用脚本，在 /app/work 工作。按 case_id 和原始 output_contract 单独编制 result.json，将约定文件放入 /app/output。未验证的事项逐条披露，失败时只交可信的部分。运行日志不替代任务结果。


## 按需查阅

[依赖](requirements.txt) · [任务边界](SUBMISSION.md) · [故障排查](references/troubleshooting.md)

生成与复核　[run](scripts/run.py) · [slides](scripts/slides.py) · [deck](scripts/deck.py) · [proof](scripts/proof.py)

其他示例与辅助模块　[example](example.json) · [interface](interface.md)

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

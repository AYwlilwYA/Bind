# 当前工具：从你的实际任务开始

Bind 0.1 的程序主体是已接受的对象图。不同工具包版本和本机源码构建身份不能混用，文本投影不能当成另一份权威源码。

**首先检查命令名：Bash 自带 bind，并不是 Bind 编译器。** 运行 type -a bind 查看；实际使用始终写 "$BIND"，BIND 指向真正的工具程序绝对路径。已验证的正式工具与公开本机学习路线的实际 plan 返回的 start_command 已使用真实 CLI 绝对路径。更早回执若仍生成裸 bind 命令，只替换第一个词。

| 如果你要做什么 | 从哪里开始 |
| --- | --- |
| 简短统一命令（公开源码） | [根 bindlang 与固定工具版本](v24/bind-toolsets/README.zh-CN.md)，默认 current、显式 current-flow 或 legacy，同一 context 与原真实查询/Gate，不迁移旧图；[图优先实操](v24/bind-current-wrapper/README.zh-CN.md) |
| 新建工程的一键最新源码工具（可选） | [独立当前学习入口](v24/bind-current-learning/README.zh-CN.md)，一条命令准备组合521源码；真实旧核心复用、图查询与流程工作台实测，既有V180工程不迁移 |
| 完全零基础，从 Hello 到自己编写程序 | [新手第一课](LEARN.zh-CN.md) · [第二课：实用库与查图](SECOND-PROGRAM.zh-CN.md)：根 bindlang 的真实 Hello 两条规则、图编辑；旧 V180 原43项实测学习入口见[旧教程](LEARN-LEGACY.zh-CN.md)，不自动升级 |
| 用 Bind 维护自己的编译器（真实独立小提交） | [母编译器重复守卫删除](v24/bind-mother-guard-maintenance/README.zh-CN.md)，原五包118定义不变、仅8子树节点退役，原Gate3与5目标20源/IR等值，解释步数减少；不是正式编译器升级或整体提速 |
| 新建草案少写重复的返回类型（可选） | [声明类型自动展开 variant](v24/bind-return-variant-authoring/README.zh-CN.md)，原解析器与5条业务规则实测通过；只生成新草案，不编辑接受图或改变语言核心 |
| 第一次写程序或修改一个节点（公开源码） | [零基础教程](LEARN.zh-CN.md) / [图编辑快速引导](v24/bind-graph-guide/README.zh-CN.md) |
| 只查受影响函数与调用关系（独立本机源码） | [一次查清调用影响](v24/bind-affected-v183-integration/README.zh-CN.md) · [补齐公开只读网页资源](v24/bind-affected-v183-integration/STUDIO-ASSETS.zh-CN.md)。原 Gate 和流程诊断实测保留，不改默认 V180、不声称持久增量编译或正式安装 |
| AI 了解图、定位节点、提出小提交 | [快速只读查询工具](v24/bind-graph-guide/README.zh-CN.md) / [AI 操作入口](AI-START.md) / [机器可读路线](AI-ROUTES.json) |
| 只取得 GitHub 源码 | [统一学习入口](LEARN.zh-CN.md)（非正式安装） |
| 改函数参数、同步所有真实调用 | [同图签名小提交](v24/bind-signature-reproposal-guide/README.zh-CN.md)：三模块 add 增参及三处明确类型映射真正接受；静态足迹冲突拒绝，不复用旧签名草案 |
| 检查不同节点修改是否冲突业务意图 | [真实同图独立影响对照](v24/bind-semantic-collaboration-impact/README.zh-CN.md)：旧门禁全通过仍查出 q110 的错误值；[只读业务审查助手](v24/bind-business-review-guide/README.zh-CN.md) 同候选/独立目标核对，冲突或 UNKNOWN 拒绝 |
| 多个 AI 同时修改同一张图 | [同图小提交与冲突处理](v24/bind-g03-same-graph/README.zh-CN.md)：真实三模块工程已接受 r3，独立节点经重新提案与完整 Gate 接纳，旧 Pin 或被修改节点的旧指纹被拒；也可使用[只读重提案助手](v24/bind-reproposal-guide/README.zh-CN.md)，目前不是自动合并 |
| 两个实际文件输入、封印角色与独立游标 | [文件图入门中的双文件对账](v24/bind-local-file-project/README.zh-CN.md)：真实跨块两输入、稳定节点提交r2、原单输入Pin兼容；需明确有限规则、角色与授权 |
| 同一业务目标在 CLI 与 Studio 共享 | [Studio 独立目标预览](v24/bind-intent-text/README-STUDIO.zh-CN.md)：真实原后端8/8双路同结果、原图8角色节点指纹匹配；新增独立只读同伴自动预填8角色/真实节点定位及独立业务目标旁注和关联端口导航，指纹不一致标UNKNOWN；仍需明确确认，不是浏览器渲染结论 |
| 从独立业务意图一键观察实际图 | [统一目标入口](v24/bind-intent-text/README-GOAL.zh-CN.md)：同一当前521 context，原真实 catalog/flow 或有限 search，匹配/冲突/未知/拒绝，不自动批准 |
| 用可读文本写独立业务流程/分支目标 | [独立意图文本入口](v24/bind-intent-text/README.zh-CN.md)：真实六模块flow/search意图与原参考同字节，显式调用顺序/禁止/期望，未知不猜 |
| 新根输入只读试验与有限路径自动选择 | [实际路径搜索](v24/bind-g07-root-witness/README-PATH-SEARCH.zh-CN.md)：8候选选择1个实际根对照，来源错误真实确认；未执行7个UNKNOWN，不改旧Gate |
| 从明确有限根输入定位真实局部分支 | [根输入见证](v24/bind-g07-root-witness/README.zh-CN.md)：实际8根Source/IR轨迹，4个此前未知局部输入揭示来源冲突；未观测和未批准的根不猜测 |
| 自动查漏测分支组合及局部真实枝边 | [分支覆盖练习](v24/bind-g07-flow-branch-coverage/README.zh-CN.md)：真实新路径预测并执行，旧规则遗漏的错误候选修复；schema5局部观察未知保留 |
| 从业务意图检查真实流程及来源 | [六模块流程协作练习](v24/bind-g06-flow-collaboration/README.zh-CN.md)：同数值原Gate通过仍发现排序/来源错误，原安全相邻修复实际接受 |
| 文件图中改比较符和表达式结构 | [受限结构化文件编辑教程](v24/bind-local-file-project/README.zh-CN.md)：真实CSV r1→r3稳定根节点/后代退休新编号、调用参数影响、坏修改原Gate拒绝；新业务边界必须独立明确接受 |
| 使用已真实构建的独立优化源码 | [只读身份核验和新项目入口](v24/bind-direct-wire-index-research/EXISTING-SOURCE-WORKFLOW.zh-CN.md)：不创建或伪造 learning receipt，同一真实优化源码上的新手小提交已验证；默认/注册不变 |
| 大型 Mother 编译器自己的图编辑 | [实际完整命令对照](v24/bind-direct-wire-index-research/LARGE-MOTHER-WORKFLOW.zh-CN.md)：118定义，原/候选分别新建真实工程，query/preview多轮、commit单对、全Gate与IR实测一致，不迁移旧工程 |
| 从公开源码创建可编辑的文件图工程 | [文件图初学教程](v24/bind-local-file-project/README.zh-CN.md)：JSON/文本统计/CSV三类文件图同一原Store/CAS、小提交，原独立规则与实际新输出，独立有限本机入口非默认或正式native |
| 只读文件项目（显式授权） | [统一 bindlang file](v24/bind-toolsets/READONLY-FILE-ENTRY.zh-CN.md)：固定 current521、真实构建收据、既有 v3 Pin；[公开根实际回归](v24/bind-toolsets/PUBLISHED-ENTRY-REGRESSION.zh-CN.md) 与原命令逐字相同，旧工具集正常。 |
| 反推分支参数（只读） | [统一有限预测接口](v24/bind-root-prediction/README.zh-CN.md)：真实稳定节点/当前证据，显式有限域，预测不代表执行或批准。 [实际独立验证入口](v24/bind-root-prediction/VERIFY-WITNESS.zh-CN.md) 以明确目标运行一个 test-only 新输入，不自动更新 Gate。 |
| C 兼容转换 | [一个明确八路线入口](v24/bind-v188-static-typed-leaf/hosted-research/C-ENTRY-V2.zh-CN.md)：范围匹配才委托，后六条仍是研究候选，不自动创建接受图。 |
| 从公开源码实际读写 JSON 文件 | [独立本机文件工具教程](v24/bind-public-local-file-core/README.zh-CN.md)：真实原 cursor、独立 checked IR 与五条规则先验算，再明确 grant 发布有限新输出；两次源码从零构建同 ELF，非正式 Store/通用 IO |
| 检查当前工程是否能真实读写文件 | [文件能力前置诊断](v24/bind-g10-file-preflight/README.zh-CN.md)：原三种公开工具真实核验为纯值路线，正式有限 CSV 工程原查询确认需逐次明确 grant，不代表已取得权限 |
| 文件处理、C 静态函数和编译内部性能的扩展研究 | [真实跨块 CSV 文件路线](v24/bind-g10-io-edge/FILE-IO-ENTRY-FUTURE.zh-CN.md) · [有限 C 静态叶函数与反向生成](v24/bind-v188-static-typed-leaf/TYPED-LEAF-STATUS.zh-CN.md) · [图转换局部索引](v24/bind-direct-wire-index-research/README.zh-CN.md)；不是默认工具集成 |
| V186 整合现状 / 十四项目标 | [公开源码及范围](v24/bind-v186-cli-studio-guard-repair/README.zh-CN.md) · [当前目标地图](v24/bind-v186-cli-studio-guard-repair/GOAL-MATRIX.zh-CN.md)，开发机已实际全新安装及复验，最终独立物理复核通过；无公开正式二进制下载，默认学习入口身份不变 |
| 已有正式工具包，需要查看自己工程支持什么 | 使用实际版本的 "$BIND" project doctor；参见[正式工具入门](v24/START-HERE.zh-CN.md)，再查当前 workspace 和 Pin 的能力 |
| Unicode标量轻依赖新版 | [Unicode.Scalar@2 精确旧解码器](v24/bind-unicode-scalar-pure-v2/README.zh-CN.md)：变更唯一依赖为既有Bytes.Pure，@1与@2真17组分别执行一致，原512KiB上限与旧锁保留；新22目录待明确Git核验 |
| 可选统计、日期、MapPatch、浮点位表示 | [同一原库入口21候选](v24/bind-public-library-current-stage-research/EXTENDED-VALUES.zh-CN.md)：新增四选项，默认17不变、真实find；14真实包运行，Unicode依赖用原精确锁，[21目录真实两库双plan](v24/bind-public-library-current-stage-research/UNIFIED-PLAN.zh-CN.md) 已核原MapPatch/Stats精确锁，未建Store |
| 公历、ISO 周、节假日、工作日及账单到期 | [普通 Date 库可选源码入口](v24/bind-date-local-library/README.zh-CN.md)：真实 Date@1/UTC@1 双锁与16独立规则、真实521保存运行和独立IR；既有17候选默认及旧锁不改 |
| JSON通用路径、合并及定点Decimal（新可选源码版本） | [原纯依赖分离](v24/bind-pure-value-dependency-research/README.zh-CN.md)，旧新15导出105独立案例两核心共840真实运行，521/522真实订单19规则与发票18规则；根17候选实际双计划锁一致，仅显式选择，旧锁保留 |
| 标准依赖锁预检（独立候选） | [稳定 bind-0.1 选项](v24/bind-standard-package-lock-preflight/README.zh-CN.md)，27实际命令14成功13拒绝，旧V19与显式V37边界保持；默认工具未接入 |
| JSON 校验与定向字段更新 | [真实 Schema + Validate 组合](v24/bind-public-library-current-stage-research/JSON-VALIDATION.zh-CN.md)：521/522各19 Gate、19保存运行与19独立IR一致，此前13候选及当前17兼容均已核验；完整Pointer/MergePatch/Decimal的source-local mixed闭包仍拒绝 |
| 实用标准库的统一查找与准备 | [路径、时长与UTC](v24/bind-public-library-current-stage-research/FOUNDATIONS.zh-CN.md)，增加四个真实既有公开纯库；23独立规则、23保存运行及23独立IR匹配；根 bindlang 的 current/current-flow 查找17个候选，选库仍明确，旧锁不变 |
| 明确选择额外可选库目录 | [统一 libraries --catalog](v24/bind-public-library-current-stage-research/CATALOG-ENTRY.zh-CN.md)：原默认17，显式21/22/24/25候选；[公开根真实查询](v24/bind-public-library-current-stage-research/PUBLISHED-CATALOG-REGRESSION.zh-CN.md) 与原工具逐字一致，完整新 prepare 尚未执行。 |
| 当前521源码工具按坐标准备库 | [可选库查找与多模块准备](v24/bind-public-library-current-stage-research/README.zh-CN.md)，实际 Index+Literal 双重原计划和精确锁；原六候选/CSV五库不变、非自动接受 |
| 查询公开库与为新项目准备依赖 | [按坐标查库、一键生成新库目录与显式锁](v24/bind-public-library-stage-research/README.zh-CN.md)，原本机规划器实际发现依赖；明确候选名单，不是正式安装，不批准业务规则 |
| Unicode 字面替换（可选纯库源码） | [Bind.Text.Literal@1](v24/bind-text-literal-replace-library-research/README.zh-CN.md)，支持中文/emoji按标量精确替换、明确容量和错误，26 条独立规则实测；未默认收录 |
| CSV 批量订单解析（新库源码） | [新版纯依赖，公开 V180 普通项目可用](v24/bind-csv-pure-local-research/README.zh-CN.md)（正式/本机各 Gate5与8次保存运行均实测）；[旧 Batch@1 路径](v24/bind-csv-batch-portable-research/README.zh-CN.md)仍保留原 E_SCOPE，不自动迁移、不自动入目录 |
| 编译入口实测范围 | [真实命令矩阵](COMPILE.zh-CN.md)，默认学习根不支持普通机器码编译，独立524真实有限五档，注册525和统一527仍未完整物化 |
| 独立流程因果纠错 | [自动定位局部修复假设](v24/bind-causal-auto-propose-research/README.zh-CN.md)，真实 current521 查询与既有 flow 证据，结果仅 PROPOSED_NOT_PREVIEWED 或 UNKNOWN，不批准或提交 |
| 查现有库 / 运行或编辑当前工程 / 编译 | 公开本机先用[图编辑快速引导](v24/bind-graph-guide/README.zh-CN.md)查询当前支持操作；正式工具包用原 project guide；不同身份不混用 |
| 本机已有图继续开发 | [V172 已有对象图](v24/bind-v172-multifile-typed-locals/OWN-GRAPH.zh-CN.md)（真实公开源码投影与实际复验） |
| 两家独立库与跨Core源码接收 | [包依赖与本机重新验证](v24/bind-package-source-receive-research/README.zh-CN.md)，旧安装保护不变，真实公开投影及实际40次完整复验 |
| 本机图形分支观察 | [同一统一学习工具的只读工作台](STUDIO.zh-CN.md)，实际静态目录、旧规则观察和一次明确搜索，不提交 |
| 多目录 C 工程来源核对（独立研究） | [真实三编译单元/142依赖](v24/bind-c-source-intake-research/README.zh-CN.md)，固定原参数、文件哈希及观察依赖核对，26项解析及2项目录替换控制；尚不重新编译、重放或转换 |
| 条件初始化的独立 C 转换入口（研究） | [显式 C→Bind→C 命令](v24/bind-c-conditional-initializer-cli-research/README.zh-CN.md)，实际原标准直接构造与独立IR对照，输出非已接受图，不升级正式入口 |
| C11 新局部变量的条件初始化（研究） | [惰性三元声明双向转换](v24/bind-c-conditional-initializer-research/README.zh-CN.md)，实际两编译单元 C/Bind/独立IR 往返；严格限域、未对普通项目入口集成 |
| Python 多模块双向转换（后继兼容源码） | [惰性条件赋值及原检查 SDK](v24/bind-v183-python-conditional-assignment/README.zh-CN.md) · [完整精确源码投影](v24/bind-v183-python-conditional-assignment/PROJECTOR.zh-CN.md)，已有匹配原核心才可执行，不是默认学习入口 |
| 实际编辑后完整原生编译基准（未采用候选） | [真实r2 24次完整编译](v24/bind-declaration-import-whole-benchmark-research/README.zh-CN.md)，机器码、所有检查一致，配对中位不缓存快9.82%、冷快1.40%、暖慢0.26%，总体4.07%低于预设，不合并 |
| 原生命令参数构造对照（未采用） | [真实原/候选18次编译](v24/bind-native-parser-construction-research/README.zh-CN.md)，机器码和检查相同，但三组无可靠提速，默认未合并 |
| 中型原生编译性能实测 | [27定义/645指令完整编译基准](v24/bind-native-medium-benchmark-research/README.zh-CN.md)，暖缓存全命中但此次中位仍慢4.8%；记录实际分项、保持全部Gate/独立原生验证 |
| LLVM 整数溢出优化（研究） | [有限 O1/O2/O3/Os 机器尺寸对照](v24/bind-checked-i64-overflow-intrinsic-research/README.zh-CN.md)，本例 O2 .text 517→431B，O1/O3/Os 也实测缩小；同一50输入四级原/候选实际运行，O0候选验证器拒绝。未测速度、未正式集成 |
| 跨平台目标机器码（研究） | [Windows x64、ARM Linux、Android 对象](v24/bind-v181-cross-platform-boundary/README.zh-CN.md) · [Windows 栈展开结构](v24/bind-v182-windows-unwind-research/README.zh-CN.md)，仅 Linux x64 实际运行；其他目标未执行或生产SDK集成 |
| 统一命令中的独立流程/分支观察 | [根 bindlang flow / branch](v24/bind-toolsets/README.zh-CN.md)，实际521分支观察与一次探索、522有界非相邻提案和正常非空WAL只读观察均与原CLI一致；UNKNOWN不是审批，不提交 |
| 独立业务流程对齐 | [本机流程诊断](v24/bind-v180-source-local-flow-reference/README.zh-CN.md)，累计 V180 真实公开源码重投影及16项操作、同一数值结果的错误次序被识别，当前累计 V180 学习工具已实际验证独立流程6例；未集成正式安装 |
| V183 后继源码使用修正 | [运行与工作台严格身份绑定](v24/bind-v186-cli-studio-guard-repair/README.zh-CN.md)，从完整 V183 源码投影精确更新三个过期组件哈希；保留原检查，非正式安装/完整网页静态资源 |
| 独立审查后接受具体流程修复（后继源码） | [一次相邻小提交与正常 WAL 后的只读流程观察](v24/bind-v183-source-local-reviewed-order-commit/README.zh-CN.md)，实际新 r2/原 Gate15/一个独立流程案例，需明确接受，不是连续任意提交或正式安装/default V180 |
| 当前图关系与流程纠错联合源码（可选） | [独立522源码与只读工作台](v24/bind-current-flow-merge/README.zh-CN.md)，由原521真实新投影、两个新工程13操作与非空WAL实测；非相邻仅提案、旧工具和Pin不变、不是正式安装 |
| 有界非相邻流程纠错（独立源码） | [候选端点移动的真实因果复验](v24/bind-v187-source-local-nonadjacent/README.zh-CN.md)，同结果但次序冲突、完整Gate后唯一候选，未知和歧义拒绝，仅只读提案、不自动提交 |
| 流程自动纠错建议（后继源码） | [相邻安全移动，仅预览](v24/bind-v181-source-local-order-repair/README.zh-CN.md)，真实公开 Git 重投影15次复验，原15业务规则及六独立流程重新通过，不自动提交；独立 V181 投影，不混用 V180 默认学习工具 |
| 独立函数调用与能力边界 | [静态边界合同](v24/bind-v186-static-function-boundary/README.zh-CN.md)，真实当前Pin/独立IR全传递直接调用，数值Gate通过仍可发现非允许调用，未知能力明确UNKNOWN |
| 独立业务关系观察 | [有限关系诊断](v24/bind-finite-relation-research/README.zh-CN.md)，现累计 V180 同一学习入口，实际发现原 Gate 未覆盖的报价/库存反例，只读，不自动审批；[直接写可读规则草案](v24/bind-relation-draft-research/README.zh-CN.md) |
| 本机自动分支组合探索 | [真实本机 CLI](v24/bind-v176-source-local-branch/README.zh-CN.md)，有界源/IR对照、预算未知明确显示，真实公开重投影已实际复验 |
| 本机静态调用定位 | [调用跳转、反向引用、逐级返回](v24/bind-v176-source-local-call-navigation/README.zh-CN.md)，真实只读HTTP/CLI与模拟DOM，不是实际执行流 |
| 本机私有参数显示名 | [改变显示名，保留ABI/PortID](v24/bind-v175-private-port-display/README.zh-CN.md)，真实公开投影实际52操作及独立check/translate一致 |
| 本机图形逐调用签名 | [明确各调用点的输入，不写JSON](v24/bind-v177-source-local-explicit-site-studio/README.zh-CN.md)，实际原Gate、HTTP/CLI与模拟DOM通过 |
| 本机签名按调用点联动 | [每个调用点明确不同参数来源](v24/bind-v174-explicit-site-signature/README.zh-CN.md)，真实公开重投影及实际59次操作通过 |
| 本机直接更改比较符号 | [图形比较编辑](v24/bind-v175-source-local-comparator-studio/README.zh-CN.md)，原身份及操作数保留，真实 HTTP/CLI 与模拟 DOM |
| 本机图复制粘贴 | [复制计算并连接真实端口](v24/bind-v174-source-local-graph-clipboard/README.zh-CN.md)，同图范围显式映射和原门禁；真实 HTTP/CLI 与模拟 DOM 已验证 |
| 本机图便签 | [稳定节点、函数、端口的独立便签](v24/bind-v173-source-local-sticky-notes/README.zh-CN.md)（实际 HTTP/CLI 与模拟 DOM） |
| 本机项目图形工作台 | [同一统一学习工具：看图、编辑、调用导航、只读分支与独立流程](STUDIO.zh-CN.md)，V178 历史239次实际 HTTP/CLI；同一实际 V180 tool-info 的普通/分支启动回归、逐调用签名预览13次、流程面板41次及模拟 DOM 实际通过；真实浏览器及正式安装待验证 |
| 查看图形复制粘贴及有界小提交 | [已实际验证的图形工作台示例](v24/bind-v142-real-browser-graph-clipboard/README-GUI.zh-CN.md) |

V169 是已实际有限核验的历史 Linux x86-64 正式工具。开发机的新 V186 已完成独立封存、全新安装和要求的有限运行回归，最终独立物理复核实际通过；没有公开二进制下载。语言标准仍是 Bind 0.1。真正持有原 V169 工具包时，仍使用以下原路径，不需改名：

~~~bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v169-next/bind"
test -x "$BIND"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
"$BIND" project guide --topic start
~~~

任何一步失败就停，不修改验证文件或选错版本。旧工具包用其真实路径（见入门教程），不自动迁移现有工程。

V169 历史全新安装为 23,022 文件；V186 已独立全新安装并核验 23,632 文件，跨模块签名、原锁定表达式编辑、C 局部回调、独立多工程并发、普通项目及工作台接口在新安装再次实际通过。新旧真实工具各自保留，已接受程序不自动迁移。这不是全语言成熟证明；GitHub 没有公开完整机器安装包。

只有源码：**从[零基础统一入口](LEARN.zh-CN.md)使用根 bindlang**，从完整公开 Git 核验源码并使用真实本机核心。已有学习根按[固定工具版本](v24/bind-toolsets/README.zh-CN.md)选择原真实 context；[图工作台](STUDIO.zh-CN.md)使用对应实际路径。不是正式安装。

历史源码核验（非默认使用步骤）：[V168 本机构建](v24/bind-v168-public-source-learning/README.zh-CN.md)曾实际全新编译；[V169 私有函数签名同步](v24/bind-v169-local-signature-recipe/README.zh-CN.md)曾从真实公开 Git 投影并复验；正式 V169 与公开图投影权限仍不同。另有[有限 C 回调局部重绑源码预览](v24/bind-v169-c-callback-local-rebind/README.zh-CN.md)，和公开图投影是两个范围。历史 V178 [统一CLI源码入口](v24/bind-v178-unified-source-local/README.zh-CN.md)曾完成 515 文件、合并候选真实 255 项工具操作与核心 IR 复验，真实公开重投影及 219 次实际复验通过；不必为当前 V180 重复安装。

[普通独立流程诊断与非相邻修复源码预览](v24/bind-v174-nonadjacent-flow-repair/README.zh-CN.md)（正式诊断可用，扩展尚未集成） · [十四项原始目标逐一现状与缺口](v24/bind-v186-cli-studio-guard-repair/GOAL-MATRIX.zh-CN.md) · [历史 V169 目标现状](v24/bind-v169-local-signature-recipe/GOAL-MATRIX.zh-CN.md) · [历史开发与试验证据](DEVELOPMENT-HISTORY.md) · [历史工具范围](DEVELOPMENT-TOOLS-HISTORY.md)。

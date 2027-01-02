# Bind 0.1：V186 的真实进展和十四项目标地图

**目标不变，语言标准不变。** 原始目标见 [LANGUAGE-GOALS](../bind-v120-docs/LANGUAGE-GOALS.md)。Bind 的程序主体是对象图，不是文本文件。人或 AI 从图中查找真实定义、节点、端口与调用关系，提出局部修改，只有独立业务约束和原有检查通过、且得到明确接受时，才推进正式 Pin。文本是可读的投影或新程序草案，不是另一个程序权威。

当前仍是**可实际运行、可以有限维护多模块软件的实验语言**，不是成熟的通用语言；下面的检查不是完整语言验收，也不是完成度百分比。

## 当前版本与公开源码

- V186 的 Linux x86-64 限定范围工具已在开发验证机器上实际组装、经过 26 项独立检查、封存并通过固定更新器在全新目录安装；全新安装文件核验、doctor、六个 guide 接口、普通图编辑、有限关系/流程、旧签名/表达式/固定锁、C 回调、独立并发工程及工作台的要求回归均再次实际通过。这里的回归只说明既定有限范围，不证明全部语义或实际业务正确。Studio 两次测试退出超时保留为失败记录；独立信号继承实验实际复现非交互 Shell 后台忽略 SIGINT 的差异，原脚本改为正常前台启动后从新工程重跑同样 13 项 HTTP 和原 30 秒退出条件，实际正常退出。正式程序、检查时限及授权均未改动。最终独立物理完整性复核已实际通过：新安装 23,632 个文件完整且无额外文件，原 V169 完整保持，未重复分发安装包。
- GitHub 仍提供**源码与文档**，没有由本页发布的正式安装二进制或安装收据。公开新手入口仍见 [LEARN.zh-CN.md](../../LEARN.zh-CN.md)。公开后继源码的准确合并/用途见 [源码合并与兼容说明](README.zh-CN.md)、[SOURCE-MAP.json](SOURCE-MAP.json)。其中 V183 学习源码投影使用真实本机构建的 Core；V186 修正普通运行适配器和 Studio 的三个精确哈希绑定，不改变原业务授权，也不自动获得正式工具身份。保留已有 C 回调、数组适配器的完整源码及其原校验。
- 本页不要求获取私人测试资料、业务数据库、Pin、证书或内部构建清单。仅源代码可公开复现的学习路径和开发机内部正式安装事实必须分开。

## V186 之后的公开源码增量（2027-01-02）

正式 V186 的历史检查结论保持不变。下面是后继公开源码的实际增量，仍不是正式安装升级、全语言验收或所有工程可自动迁移。

| 关联目标 | 已实际公开的进展 |
| --- | --- |
| G07、G04、G08 | [真实漏测分支及schema5局部观察](../bind-g07-flow-branch-coverage/README.zh-CN.md)：独立六模块标量图原solver自动发现遗漏账户2实时根路径，源/IR实际12≠独立14；修复图与独立4规则正确图同SHA，原3规则Gate接受r2，真实新输入14。原schema5/WAL拒绝保留；真实schema5五函数纯局部闭包16值中仅观察3，13未知，独立schema1局部模型checked指令归一化等值，不声称根预测或全域。[根输入实际有限见证](../bind-g07-root-witness/README.zh-CN.md) 在新独立有限8根规则全过的项目，真实源/IR轨迹发现4个此前未知局部激活均来源冲突，另4实际拒绝路径无局部激活；未到达与全域不可达分开、截断8例UNKNOWN、原未批准根和非空WAL拒绝；[明确test-only根观察与有限自动搜索](../bind-g07-root-witness/README-PATH-SEARCH.zh-CN.md) 后续已实际在同一原r1四个新根真Source/IR发现来源冲突，五项原权威不变，8候选自动择1实际确认，其余7 UNKNOWN；[可读独立意图](../bind-intent-text/README.zh-CN.md) 实际转换和运行与原参考一致；[一键目标观察入口](../bind-intent-text/README-GOAL.zh-CN.md) 已在原真实521 context 实测8完整流程+有限search，截断UNKNOWN、非空WAL/缺Pin/缺约束拒绝，原launcher/规则和已接受图保持。[Studio共享目标预览](../bind-intent-text/README-STUDIO.zh-CN.md) 原真实后端in-process flow8双路及独立只读图8角色指纹均同CLI，错指纹/权限拒绝；独立只读同伴扩展原真实后端自动预填8角色及独立图模式节点直达N87，明确确认后实际原8双路5匹配3冲突、10越权/错输入拒绝，保留静态冲突；后续真实图模式N87→上游N77及同级N93独立目标旁注/端口/稳定指纹关联验证，错误指纹UNKNOWN且不可跳转；上述目标旁注本身不是用户可写便签；下列独立便签入口已另行实测。原Studio仍不变，实际本机浏览器binary缺失，未声称真实HTTP或UI渲染验证。 |
| G05、G06、G08 | [真实六模块流程协作](../bind-g06-flow-collaboration/README.zh-CN.md)：两独立项目原8数值规则相同全过，但顺序/来源实际冲突，静态依赖变化由原affected查实。相邻安全移动经独立目标、原Gate明确接受r2，保存后八流程情景全MATCH；截断和不支持来源修复仍UNKNOWN。 |
| G04、G06 | [同图不同节点的业务冲突](../bind-semantic-collaboration-impact/README.zh-CN.md)：A真实接受后 B 结构性重预览成功，旧独立5规则 replay 全绿，但原实际 impact 对同一候选 q110=88 违反独立业务预期99，保存 r2 实际仍99；[只读业务审查助手](../bind-business-review-guide/README.zh-CN.md) 已实际验证冲突拒绝、独立正确范围的有限通过建议、候选身份不一致和 UNKNOWN 拒绝。没有自动批准、自动推断规则或全输入证明。 |
| G03、G14 | [同图三模块并发小提交](../bind-g03-same-graph/README.zh-CN.md)：三个 r1 候选，接受 A 后两个旧票据均拒绝；B 在 r2 重提案后原 18 条独立规则全部通过并接受至 r3，C 的旧节点指纹仍拒绝。[只读重提案助手](../bind-reproposal-guide/README.zh-CN.md) 在真实独立项目给出未变节点建议，新原预览成功；常量路径16个实际正反对照。另真实比较符两次小提交 `<`→`<=` 原规则14/14、9个预定边界运行正确，仍不执行自动预览、批准或合并。[同图签名迁移](../bind-signature-reproposal-guide/README.zh-CN.md) 实际三模块三调用 add 增参至 r4，原三个新 Gate 15/15；新草案和逐点映射，稳定 Port/Node ID，调用指纹变动拒绝旧提案。 |
| G09 | [直接图转换局部索引候选](../bind-direct-wire-index-research/README.zh-CN.md)：真实原图 122 组等值对照，正向局部提速约 28%，反向约 40–49%；[完整独立源码候选](../bind-direct-wire-index-research/SOURCE-CANDIDATE.zh-CN.md) 已真实完成原/新两套仓储新工程各 14 Gate、匹配独立 IR 与小提交 r2。42 次整命令只读查询未有稳定整体收益；完整编译及默认集成尚未证明。 [独立原生分支编码研究](../bind-native-branch-encoding-research/README.zh-CN.md)：18次完整后端生成及252次原生规则一致，却未获得稳定编辑收益；真实115函数机器分区冷/暖均无稳定收益，未默认合并。 [独立机器dispatcher研究](../bind-native-dispatch-performance-research/README.zh-CN.md) 实际115函数调度索引完整uint64值域审计、最大比较115→7；隔离机器调用7对配对中位−55.84%，7项破坏拒绝，未完整应用链接/运行或默认合并；另gate字节拼装完整分区无稳定收益。 [实际独立新调度后端链接及运行](../bind-native-dispatch-linked-research/README.zh-CN.md) 同真实27函数图、两边各1421实际重定位独立核验、140原业务运行及4错误结果相同，整程序5对候选配对耗时+13.20%，未默认启用；首次错误断言及后续键投影未重链范围保留。 [原生启动摘要复用](../bind-native-startup-digest-research/README.zh-CN.md) 真实嵌入IR原digest局部约1ms差异，原/新完整driver语法及25本地/358系统依赖实测，精确公开源补丁可复建；仍未实际重建后端，不声称整启动加速。 [真实大型 Mother 新独立工程](../bind-direct-wire-index-research/LARGE-MOTHER-WORKFLOW.zh-CN.md) 118定义，原/候选各自真实新r2及完整原Gate/IR；定义查询4对中位16.445→10.165，预览3对42.917→21.708，单对提交100.788→36.360秒。10次实际控制复核，初次物理HOLD不倒推；定域证明非整个编译器提速。 |
| G10、G12 | [跨块 CSV/UTF-8 文件实测](../bind-g10-io-edge/FILE-IO-ENTRY-FUTURE.zh-CN.md)：正式限定文件路线真实输入输出独立 Python CSV 对照；八项拒绝，普通公开纯源码入口仍不开放任意文件能力。 [独立公开本机文件源码](../bind-public-local-file-core/README.zh-CN.md) 已从精确76来源两次全新构建24个对象与相同ELF，真实5条独立规则及独立IR，正常/Unicode/empty-array输出与错误不发布，9拒绝控制；该例程仍是固定有界 JSON 双cursor。后继[独立本机文件图工程](../bind-local-file-project/README.zh-CN.md) 已复用原Project/Store/CAS，同一入口实测JSON/文本统计/CSV三类程序，稳定文本块节点修改至r2、旧Pin/业务错误拒绝，CSV原8独立规则和真实输出；同一入口扩展[双文件库存对账](../bind-local-file-project/README.zh-CN.md)，真实独立角色/游标/跨块与稳定节点小提交r2；原单输入Pin实际回归。 独立结构化文件图实际接受比较符r2、替换表达式r3，稳定根不变、后代退休/新ID、坏改动E_VALIDATOR、调用端口顺序可查；业务新边界用独立规则与新接受Store验证，不暗改旧Policy。仍是受限显式文件权限和独立工具身份，不是任意IO、正式安装或native。 |
| G11 | [自有 C 静态叶函数试验](../bind-v188-static-typed-leaf/TYPED-LEAF-STATUS.zh-CN.md)：真实有界 le 函数源图/独立 IR 与固定容量的派生 C 对照；独立后继 [局部 Bool 候选](../bind-v188-static-typed-leaf/LOCAL-BOOL-CANDIDATE.zh-CN.md) 已实际打通原 utf8 静态函数及 le 回归，939 组输入、1,878 次源/独立 IR 一致；[独立 hosted C11 窄入口](../bind-v188-static-typed-leaf/hosted-research/README.zh-CN.md) 已真实编译第二个独立源并生成通过正式标准预检的 Bind 源，326 输入四路径共1,304 次对照一致；[进一步原正式项目路径](../bind-v188-static-typed-leaf/hosted-research/PROJECT-GATE-EARLY.zh-CN.md)：tally 与独立早退/双分支两标准源实际各 Gate8 并各13次保存后运行，错误规则真实拒绝无Pin；[已接受图有限值span反向C](../bind-v188-static-typed-leaf/hosted-research/SPAN-REVERSE.zh-CN.md) 两图真实派生C，717组六路径4,302次一致，原标量反向不变；普通陌生 C11 入口再导入生成C仍实际拒绝；后继[受控生成C中单函数真实再导入](../bind-v188-static-typed-leaf/hosted-research/GENERATED-SCALAR-REIMPORT.zh-CN.md) 从两份实际GCC AST/SSA重构同一新解析函数图，2,048次全字节域对照，不复制旧图。[两个完整受控 generated C 的业务核心真实再导入](../bind-v188-static-typed-leaf/hosted-research/GENERATED-BUSINESS-REIMPORT.zh-CN.md)：两份实际6内部值/业务函数及新根由新GCC AST/SSA重构，717组八路径5,736次一致，新图独立标准检查、两个新项目各8 Gate接受并保存运行；新图与旧图结构不同但有限业务结果一致。任意陌生 C、生成CLI main、原正式转换注册和一般指针 ABI 未完成。 |
| G02、G03、G13 | 仓库根统一 [`bindlang`](../../README.md#第一次使用)，使用明确 context 和当前 Pin；真实新 521 学习根建立、三条独立规则及真实运行通过。[统一固定版本注册表](../bind-toolsets/README.zh-CN.md) 已由同一入口实际核验旧 V180、521 和显式 522 的真实新工具；旧工程继续使用自己的 context，语言标准和业务授权未改变。 |
| G05、G06、G08、G13 | [联合图关系与流程纠错源码](../bind-current-flow-merge/README.zh-CN.md)：在真实 521 上新建精确 522 源码；额外两个新工程的 13 项操作（各自原 Gate 3/12）、真实 r2 和非空 WAL 的工作台 HTTP 复验通过。非相邻流程移动仅有界提案，不自动接受；初次真实 WAL 面板拒绝保持记录，修复后的独立只读面板不获得写权限。同一根统一入口增加实际521分支目录/观察/一次探索和522流程目录/独立目标观察/有界非相邻提案，原实际CLI结果字段一致，未知见证未审批，[操作教程](../bind-toolsets/README.zh-CN.md)。尚未独立验证实际浏览器渲染。 |
| G09 | [真实中型编译基准](../bind-native-medium-benchmark-research/README.zh-CN.md)：27 个定义、645 条指令，热缓存全部命中，但本次完整编译仍慢 4.8%。另有[命令参数解析构造实验](../bind-native-parser-construction-research/README.zh-CN.md)，同一真实输入实际18轮编译机器码、独立检查相同，但不缓存慢5.22%、冷缓存快5.52%、热缓存慢6.25%，无可靠收益，未合并。[实际编辑后完整工作区24轮对照](../bind-declaration-import-whole-benchmark-research/README.zh-CN.md)继续验证另一个延迟声明候选，源/IR/ELF/规则均相同，12对总体中位快4.07%但热缓存慢0.26%，未达预设稳定收益，因此亦未合并。明确记录性能缺口。 |
| G10 | [同一原公共库入口21个可选目录](../bind-public-library-current-stage-research/EXTENDED-VALUES.zh-CN.md)：新增 Date/Stats/MapPatch/FloatBits，长度及哈希明确、保持旧17和默认；真实6次find及14组原521/Core包运行（统计5、浮点位转换4、Unicode5）与独立参考一致。Unicode原Std依赖超过512KiB限制，仅现有原精确锁入口实测，未放宽；[新21实际MapPatch/Stats两库双plan](../bind-public-library-current-stage-research/UNIFIED-PLAN.zh-CN.md) 12字段、checkedIR一致，未start/建Store；[Unicode.Scalar@2](../bind-unicode-scalar-pure-v2/README.zh-CN.md) 唯一依赖严格同定义替换后新旧17例共34真实包执行一致，保留旧@1和上限，22可选目录随后真实查询；详见下列最新进展。不是通用浮点/Unicode完整实现。 |
| G10 | [已有公历 Date@1 普通可选源码入口](../bind-date-local-library/README.zh-CN.md)：真实521 Date/UTC 双库锁、自动/显式计划同核验字段、独立账单16 Gate及各16 Source/checkedIR 运行一致，10正常6错误。原库9导出不变；非实时节假日/命名时区服务，未声称522复验。 |
| G10 | [当前公开库准备入口](../bind-public-library-current-stage-research/README.zh-CN.md)：可选明确坐标准备原 Index + 新 Unicode 字面替换库；原计划、26 条独立规则、26 次运行及 26 次独立 IR 对照通过。默认标准库和旧 CSV 的精确锁未变。另有[四个既有路径、时长与UTC实用库](../bind-public-library-current-stage-research/FOUNDATIONS.zh-CN.md)，真实三模块23规则及23保存、独立IR匹配；统一根库入口 actual current/current-flow 双计划实测，原 legacy 与旧锁不变。再增加 [JSON.Schema/Validate 两个既有库](../bind-public-library-current-stage-research/JSON-VALIDATION.zh-CN.md)：真实521/522各19规则、保存运行、独立IR均一致；同一根工具13候选精确锁已验证。通用Pointer/MergePatch/Decimal旧版本的完整mixed闭包仍被原source-local准入拒绝；[明确新版本的纯依赖分离](../bind-pure-value-dependency-research/README.zh-CN.md)已实际完成15导出105独立矩阵、两实际核心共840次运行，以及真实521/522各自订单19和发票18完整Gate/保存/独立IR。四个新版本已接入根17候选，实际521/522的完整发票六库原始双计划与原独立工程锁一致，仍只显式选择，旧锁不变。另有[标准依赖锁预检](../bind-standard-package-lock-preflight/README.zh-CN.md)已在独立源码候选真实验证、尚未集成默认；默认旧V19对break拒绝、显式V37合法通过都保留。不是完整 Unicode、文件IO或全标准库。 |
| G14、G03 | [真实母编译器图维护](../bind-mother-guard-maintenance/README.zh-CN.md)：原五包118定义347端口，在新独立普通项目只删除一个重复守卫，原3Gate、已接受r2及5目标20次实际源/IR对照全通过；8个节点退役、其余身份保持，原完整描述/诊断相同，解释步骤减少。尚非正式编译器工具升级、全域等价或整体编译性能证明。 |
| G11、G12 | [C 条件初始化双向转换的独立入口](../bind-c-conditional-initializer-cli-research/README.zh-CN.md)：显式来源和原标准图检查、有限 C/Bind 往返及独立执行实际通过；未改正式工具，不能推广为任意 C 指针、动态语义或完整 Linux。自有原SQLite三编译单元 GCC/UBSan 持久化基线真实通过，但原Bind多头来源阶段仍拒绝；[独立来源核对](../bind-c-source-intake-research/README.zh-CN.md)已实际从先前原GCC记录核对142依赖，保留原拒绝，不执行编译重放或转换。 |

### 最新普通开发路径的实际进展

| 原目标 | 新实际证据（不是默认工具升级） |
| --- | --- |
| G02、G03、G13 | [AI 单次局部查询](../bind-intent-text/README-FOCUS.zh-CN.md) 实际 5.5 KB 节点及 3.1 KB 端口卡片，显示稳定身份、调用端口、反向引用、静态影响和明确独立目标，不用向模型输入整图。错误身份/摘要拒绝；[可写非语义独立便签](../bind-intent-text/README-NOTES.zh-CN.md) 实际节点、端口、函数三类、NotePin r0→r4、历史及冲突拒绝，原图不改。 |
| G04、G06、G07、G08 | [同数值的深层错误原因](../bind-causal-error-witness/README.zh-CN.md) 实际 Source 和独立 IR：InvalidDigit、MissingDigits、Overflow 三类输入均返回 -40，但不同锁定库错误来源。可读 cause 意图及 [因果位置/编辑范围](../bind-causal-location/README.zh-CN.md) 查到 N83 应用调用→N152 只读库返回→N84 根 Error。数值对、原因错仍判冲突；锁定节点不得改，当前不能确定该锁定库错误标签观察的正确补丁。另在真实应用层 [单处因果源修复](../bind-causal-source-repair-preview/README.zh-CN.md) 原 Gate8/8 但独立完整流程仍冲突；后续 [两处组合原子预览候选](../bind-expression-batch-preview/README.zh-CN.md) 同一旧Pin、原Gate8/8、独立Source/IR流程8/8（64角色数量、27顺序）、静态3/3全部匹配，冲突/旧指纹/错误token真实拒绝。未注册正式CLI、未提交旧图。Studio 实际运行全部 MATCH 但独立静态禁止边存在时综合 CONFLICT。 |
| G09 | [独立 LLVM 源码修复](../bind-llvm-source-524-research/README.zh-CN.md)：真实原522缺 ABI 依赖拒绝；新524精确独立源码正常 O0/O2 四对象与正式对象逐字同，75,340 次新原生 ABI 调用及1,562次 signed mixed 全符预期。未注册默认或正式图工作区升级。[编译参数入口](../bind-llvm-compile-route-research/README.zh-CN.md) 明确 O0/O2 与正式/独立范围；[两项图转换负性能结果](../bind-mother-clone-conversion-research/README.zh-CN.md) 局部复制优化无稳定净收益，未合并。 |
| G10 | [CSV实际分块35例](../bind-csv-cut-check/CSV-CUT-CHECK.zh-CN.md) 全单切点及错误不泄漏部分结果；[新24可选库目录](../bind-public-library-current-stage-research/TEXT-CATALOG.zh-CN.md) 原22/21/17与默认不变，新 Unicode split、首次partition 均已实测，原521实际组合键值列表应用检查与6次运行成功。[新24普通项目完整真实路径](../bind-public-library-current-stage-research/ORDINARY-TEXT24.zh-CN.md) 从可读草案和独立8规则完成自动/显式锁双plan12字段一致，原start实际Gate8/8，保存后8 Source及另外8独立IR一致；真实稳定N57改变分隔符触发E_VALIDATOR且原Pin/DB不变。 [正向图小提交](../bind-public-library-current-stage-research/POSITIVE-TEXT24.zh-CN.md) 实际等价布尔结构替换 N17，原Gate8/8、新r2 Pin、8 Source+8独立IR，根ID和两端口保持、旧3后代退休/新4节点，整图只有该条件改变，真实E_STALE/E_ID_RETIRED。仍非全输入正确证明或正式安装。 [只读文件组合项目](../bind-file-readonly-pin-v2/README.zh-CN.md) 原4小包与明确输入许可，原Gate3、真实Source/独立IR；v1 有真实错误提交拒绝但结构编辑和并发Pin发布缺口。新独立v2真实合法leaf小提交r2和原子不覆盖的新Pin发布，真实现场100字节双执行、旧Pin拒绝；提交后竞态恢复未实测。 |
| G11 | [无符号常量位移](../bind-v188-static-typed-leaf/hosted-research/constant-shift/README.zh-CN.md) 在原真实拒绝后形成窄候选，322输入四路径1,288次一致；[u32/u64最高合法计数边界](../bind-v188-static-typed-leaf/hosted-research/constant-shift/width/WIDTH-BOUNDARY.zh-CN.md) 另一322输入四路径1,288次一致，负计数/超宽真实拒绝，零位移经GCC折叠；不是一般C或原正式入口升级。 [两个及三个私有函数真实调用链](../bind-v188-static-typed-leaf/hosted-research/HOSTED-STATIC-DAG.zh-CN.md) 分别真实1,296次四路线一致；递归拒绝。 [固定局部数组](../bind-v188-static-typed-leaf/hosted-research/LOCAL-ARRAY-ROUTE.zh-CN.md) 原正式显式manifest支持受检局部写和指针偏移读，545组四路径2,180次一致、8未初始化/越界拒绝，直接array_ref实际不支持；共同薄入口仅委托原路线。 [纯具名 record](../bind-v188-static-typed-leaf/hosted-research/PURE-RECORD.zh-CN.md) 真实 1,296 次四路线；[固定图编辑、生成 C、再导入](../bind-v188-static-typed-leaf/hosted-research/PURE-RECORD-REVERSE.zh-CN.md) 新旧共 1,944 次实际执行，结果差 +6、新标准和 IR 逐字相同；不是任意 record。 [可复用纯 record 反向入口](../bind-v188-static-typed-leaf/hosted-research/PURE-RECORD-MANIFEST-REVERSE.zh-CN.md) 第二个具名结构体真实从原 manifest 重编、同字段单表达式编辑、自然 C 真实再导入新标准/IR 精确一致；1,944 次已执行一致（后续独立新 UBSan 324 全过，第一次空间终止保留）。 |

| G07 | [多路径布尔短路反推](../bind-root-path-invert-research/README.zh-CN.md)：实际原 checked IR 四条结构前驱，明确有限域 8,008,002 种组合，不枚举具体输入，自动得到五个见证，10 次 Source/独立 IR 均匹配独立目标；复杂条件、预算外、无可行域仍 UNKNOWN，不是全域证明。 [统一只读预测接口](../bind-root-prediction/README.zh-CN.md) 同一稳定 NodeID/指纹与两求解器真实五份结果逐字一致；候选未执行、不自动批准。[从预测到实际独立测试](../bind-root-prediction/VERIFY-WITNESS.zh-CN.md) 同一真实 N60 的新见证再次 Source/IR 执行，以独立既有目标实际 MATCH，反例实际 CONFLICT，未知预期运行前 UNKNOWN；不改图或业务 Gate。 |
| G10 | [文件只读项目独立 v3](../bind-file-readonly-pin-v3/README.zh-CN.md)：固定真实版本化学习验证器而不是可变根入口，实际新项目 r1→r2、Gate3、原子 Pin 发布及 100 字节 Source/IR 双执行；旧 v2 拒绝且未迁移；真实 r2→r3 后 CAS 独立竞争者抢占 Pin，E_PIN_PUBLICATION 指明已提交，哨兵未覆盖，recover-pin 新路径后 Gate3/Source/IR 再通过。 |
| G09 | [Bool 返回普通 detached 源候选](../bind-llvm-bool-dispatch-research/README.zh-CN.md)：真实新组件生成先前 490 次机器验证相同的 O2 对象，旧 i64 选择不变，明确拒绝未支持的条件；[实际常数/重复/恒定分支优化与严格 SHLD 机器审核](../bind-llvm-shld-audit-research/README.zh-CN.md) 新独立三组件完整审核后新 O2 对象 146 次一致，原真实拒绝保留；精确 526 源闭包已计算，尚未物化或整条 CLI 验收，正式 525 注册仍 HOLD。 [统一 527 内存闭包](../bind-unified-source-527-research/README.zh-CN.md) 合入批次与 Bool 两支，原 524 新增 3、改 14、510 原样；未物化验收。 [同一527新增严格 SHLD 审核闭包](../bind-unified-source-527-shld-research/README.zh-CN.md) 3组件实改、7处精确 SHA 绑定、517 源原样，实际旧 signed/Bool 机器审核证明逐项同；未物化。 |

| G10 | [公开根明确可选25库目录](../bind-public-library-current-stage-research/CATALOG-ENTRY.zh-CN.md) 实际默认17及显式25查询原样一致；[普通 Radix 单库项目](../bind-public-library-current-stage-research/RADIX-ORDINARY.zh-CN.md) 真实独立 Gate3、保存图3次和独立IR3次，最小整数/非法进制均符合；未运行完整25目录 prepare。 [新 Bind.Int.ParseRadix@1](../bind-int-parse-radix-library/README.zh-CN.md) 纯组合补齐整数2–36进制反向解析，30组双路60次与独立任意精度参考一致，原默认与格式化库不变；[普通双库项目](../bind-public-library-current-stage-research/examples-radix-dual/README.zh-CN.md) 已真实 Gate7、保存图7次与独立 IR7次一致；原空间 guard 失败保留，后续归档和 HEAD 验回，未改默认目录。 |

新增源码路径目前仍有可选入口。下一步是统一到相同的公开工具版本选择、项目编辑和标准库工作流，而不是继续增加用户必须理解的内部版本或 profile。G14 大型软件长期维护、正式跨平台工具链及原生性能覆盖仍未达到成熟标准。

## 十四项独立目标

| 原冻结目标 | 实际已有的能力与当前新增证据 | 主要缺口 |
| --- | --- | --- |
| [G01](../bind-v120-docs/language-goals/G01.md) 统一可组合底层规则 | 部分：类型、值、操作、连接、激活、函数/模块可在同一图组合；已有库泛型及类型检查。V186 不增加底层语法。 | 通用效果、资源/所有权、异常、并发和泛型推断完整统一，减少 profile 和专用规则。 |
| [G02](../bind-v120-docs/language-goals/G02.md) 唯一程序对象本体 | 部分：持久对象图、Node/Port ID、版本 Pin、局部查找；实际普通工程可修改一个比较节点并保持 ID，原 Pin 拒绝陈旧写入。 | 任意结构、动态连接和跨模块操作的完整统一图编辑；更强的局部索引和增量派生。 |
| [G03](../bind-v120-docs/language-goals/G03.md) 自动传播与小提交 | 部分：已有稳定调用关系、签名配方、新旧参数映射、原子修改、类型检查和门禁；正式组装及全新安装均实际通过独立工程并发和原签名回归。 | 同一大图多人/多 AI 并发编辑自动处理冲突；任意跨包接口、类型迁移、复杂动态调用。 |
| [G04](../bind-v120-docs/language-goals/G04.md) 独立业务约束 | 部分：原规则门禁保持，故意改坏拒绝发布；在另给的独立有限关系中，报价、库存可实际发现原规则未覆盖的反例，溢出无法观察报告 UNKNOWN。 | 完整业务状态/效果、资源和时序约束；一般性证明。未定义或未覆盖的业务意图不能靠通过有限规则自动推知。 |
| [G05](../bind-v120-docs/language-goals/G05.md) 自动流程图 | 部分：普通图的节点、边、调用及结构摘要可从同一 Pin 派生；工作台真实 HTTP 接口已展示静态结构。 | 完整多层图、动态图及并发/异常/状态/效果轨迹统一；静态可能路径不等于实际执行。 |
| [G06](../bind-v120-docs/language-goals/G06.md) 目标与实际流程对齐 | 部分：真实七模块实例在单独给出的独立流程下发现同值但调用顺序错误，源码/IR 实际过程一致。 | 任意跨层因果、角色、外部效果、全部输入的分析与实际运行对照。 |
| [G07](../bind-v120-docs/language-goals/G07.md) 分支预测/模拟 | 部分：普通项目可由真实分支目录和明确有限输入，发现新路径见证并实际运行源/IR；未批准见证不会自动写进规则或改变 Pin。 | 通用分支求解、循环/递归、真实故障、并发组合与外部环境复现，不把未知当无分支。 |
| [G08](../bind-v120-docs/language-goals/G08.md) 自动纠错 | 部分：独立流程发现错序、提出相邻安全移动，合成项目明确接受后完整重检原 15 条规则，提交新 r2；真实非空 WAL 可只读观察，仍拒绝该模式下的新修复提交。 | 任意结构及非相邻依赖、多解、异常/业务状态修复。须以独立业务目标为依据，不能猜测、自动批准。 |
| [G09](../bind-v120-docs/language-goals/G09.md) 独立编译与性能 | 部分：有真正独立 VM/IR 执行和部分直接 ELF 机器码；历史普通纯 i64 LLVM O0/O1/O2/O3/Os 对照。此次未重编核心，无新性能结论。 | 全语言原生覆盖、复杂内存/资源/状态、跨平台链接、模块增量编译和真实 C/Rust 同条件大工程性能。 |
| [G10](../bind-v120-docs/language-goals/G10.md) 标准库 | 部分：有版本化精确库锁、JSON/CSV/UTF-8/MapPatch/Index 等有限实用能力，真实双库工程。另有公开库源码扩展，依赖/锁明示。 | 完备 Unicode、浮点、通用 IO、网络、时间、并发、日志、测试、更多平台标准能力；库数量不等于覆盖。 |
| [G11](../bind-v120-docs/language-goals/G11.md) 自动双向语言转换 | 部分：有限 C/Python 图往返，已有 C 固定数组、局部闭合回调真实对照；V186 保持原 C 回归，未用旧适配器覆盖。 | 任意 C/C++/Python、宏/别名/资源/异常/动态语义、广泛其他语言；不能宣称全量互转。 |
| [G12](../bind-v120-docs/language-goals/G12.md) 兼容库、ABI、平台生态 | 部分：Linux x86-64 有限普通 C/Bind ABI 和库依赖，已存在的库能力显式绑定；另有跨平台对象边界研究。 | Windows/Android/Rust 的完整开发工具链和生态、任意 ABI、资源所有权、通用 SDK/包管理。WSL 学习版不等于 Windows 原生。 |
| [G13](../bind-v120-docs/language-goals/G13.md) 人类可视编辑和 AI 接口 | 部分：可读/可改稳定节点、局部查询、调用关系、图形工作台的真实 HTTP；本轮封存前和全新安装前台工作台 13 HTTP 均实际通过，真实 Gate、静态图、来源/令牌/无授权提交拒绝保留；未声称浏览器实际渲染。 | 最新 GUI 的真实浏览器点击/渲染、完整图形调试/便签与高级编辑、统一入口和外部独立新手评估。 |
| [G14](../bind-v120-docs/language-goals/G14.md) 大型真实软件长期维护 | 未充分证明：已有自身编译器、多模块库存、跨库和独立工程并发维护等有限实际工程。 | 大型独立真实软件长期开发，与成熟工具在同等信息、相同任务、成本和正确性约束下公平对照。 |

## 不应误当成最终目标的工程里程碑

- 自举已有代表性多代运行，不是全工具链已完整自举。
- Linux 0.12 已有一真实函数自动转换、生成 i386 机器码并替换运行的历史证据；全内核转换、链接和成功启动未完成。
- 继续优先 G05–G08 的图/独立流程/分支/修复与 G10–G12 实用生态，并以 G14 大型长期应用来反推缺失的统一语义。不能只增加测试和版本号。

下一步：把真实普通入口中的新图能力进一步收敛；扩展独立约束和未知边界；在公开可重建环境完成完整的外部用户工作流，随后用足够大的独立软件检验实际开发质量。

扩展入口：[独立有限关系](../bind-finite-relation-research/README.zh-CN.md) · [源图与独立流程](../bind-v180-source-local-flow-reference/README.zh-CN.md) · [分支观察](../bind-v176-source-local-branch/README.zh-CN.md) · [经明确接受的相邻修复与 WAL](../bind-v183-source-local-reviewed-order-commit/README.zh-CN.md) · [历史目标现状](../bind-v169-local-signature-recipe/GOAL-MATRIX.zh-CN.md)。

- 补充实测：[同一独立常量图 O0/O1/O2/O3/Os 五档](../bind-llvm-shld-five-levels/README.zh-CN.md) 共730条机器记录与独立数学预期一致（每档146），仅限原 O0 与新独立 SHLD 审核；正式后端未替换。C [mixed signed-long/int32 记录](../bind-v188-static-typed-leaf/hosted-research/MIXED-RECORD.zh-CN.md) 真实保留成员宽度和显式宽化，C/GCC、UBSan、Source、独立 IR 共1296次一致及类型错误拒绝，未正式注册。

- [独立因果目标自动定位稳定根修复候选](../bind-causal-auto-propose-research/README.zh-CN.md)：实际原 flow8 证据与当前图查询，未输入 N8/N90，得到两份 canonical 请求与先前独立已验证候选相同；不唯一/单向意图 UNKNOWN。此次为 PROPOSED_NOT_PREVIEWED，不执行候选、不自动批准或提交，正式批次仍 HOLD。

- [稳定整数 ID 去重/分组](../bind-sequence-unique-i64-library/README.zh-CN.md)：纯 Bind 现有原语，稳定首次序/计数/首次索引/逆向位置映射，128项上限，独立22组双路44次实际一致；未加入默认目录；后续[真实普通订单批次新工程](../bind-public-library-current-stage-research/examples-order-batch/README.zh-CN.md) Gate6/6，保存Source和独立IR各6次实际一致。公开根 `flow repair-hypothesis` 同一真实 G06 再查询得到两处修复假设，独立目标不唯一 UNKNOWN，旧 flow propose 正常，原正式批次仍 HOLD。

- [混合记录窄反向研究](../bind-v188-static-typed-leaf/hosted-research/MIXED-RECORD-REVERSE.zh-CN.md)：真实 int32 字段单 literal 修改、自然 C 的严格类型/显式 long 宽化、fresh GCC/libclang 再导入 canonical/IR/字段身份精确，新目标 Source/独立IR/GCC/UBSan 共1296实际一致；错误宽度入口拒绝，原正式拒绝保持。

- [同一有保护小程序 Bind 与 C/GCC 对比](../bind-gcc-checked-constant-research/README.zh-CN.md)：四档584 oracle记录、20坏载体及4096混合输入对齐，真实8轮各524288次中位 Bind O2 5.126ms / GCC O2 4.644ms（此例GCC约快9.4%），仅本机个例。

- [真实同宽 int32 字段 checked 加减乘](../bind-v188-static-typed-leaf/hosted-research/MIXED-RECORD-ARITHMETIC.zh-CN.md)：324合法输入四路1296次、三项溢出 Source/IR六拒绝与UBSan三拒绝、错 i64 operand拒绝；仅独立研究，不注册正式或任意类型提升。

- [窄 checked-i64 add 独立优化](../bind-llvm-checked-add-intrinsic-research/README.zh-CN.md)：逐步燃料和原独立IR/机审不变，Z3数学反例UNSAT，新真实O2 .text673→517B、207→185指令，原完整机审实际接受、146+5真实输入符合预期；同4096实际输入八轮各524288调用，新中位7.467ms/原8.799ms/GCC7.272ms，首错误计时排除，新相对原耗时低15.1%，此例仍与GCC接近但不声称领先；非正式工具切换或全语言速度结论。

- [同宽 i32 字段算术单 literal 操作数反向](../bind-v188-static-typed-leaf/hosted-research/MIXED-I32-ARITHMETIC-REVERSE.zh-CN.md)：真实改1→4，生成自然 C 并再导入 canonical/IR/身份精确，24次合法独立测试及9次保护拒绝；原逆向拒绝保留，未注册任意 promotion 或 ABI。

- [同一个527件候选源码闭包再收敛 checked-add](../bind-unified-source-527-shld-add-research/README.zh-CN.md)：1实际源码变更、6依赖SHA变化、520原样；两种内存闭包精确一致。原固定当前工作树校验拒绝保留，新独立基于真实历史Git源码，不物化或注册，不承诺旧普通行为重新验收。

- [真实118定义Mother局部维护导航](../bind-direct-wire-index-research/MOTHER-MAINTENANCE.zh-CN.md)：真实旧current-flow r2 两跨模块直接调用/稳定PortID/下游非叶关系查询正向，原七权威文件不变；实际有界输出约24–28秒，原 affected E_SCOPE，不能宣称大图增量或长期维护已过。

- [有界独立结构化关系观察](../bind-structured-relation-research/README.zh-CN.md)：代替只比较完整 expected 的候选检查跨字段/列表量化，实际订单原6对真实保存记录重新核验匹配、3合成CONFLICT和6合成UNKNOWN；未新执行、批准或接入正式Gate。

- [实际新结构化独立观察](../bind-structured-relation-research/LIVE-OBSERVATION.zh-CN.md)：此前原6对真实记录外的新输入，既有r1原正常 Source 与独立IR 两次各224步，独立期望吻合、公开关系检查均MATCH，原数据库/Pin/策略/locator哈希不变；非新Gate或批准。

- [同一527件内存源码收敛导航批组与自有图静态影响](../bind-unified-source-527-navigation-research/README.zh-CN.md)：两独立闭包全字节/模式同，7改520保持，原身份和门禁检查未删除；另有[own影响纯布局13项](../bind-own-affected-design/README-FIXTURE.zh-CN.md)，均非正规新引擎/大图/原子批次实际验收，新own身份必须真新工程。

- [参数化结构化关系真实只读观察入口](../bind-structured-relation-live-research/README.zh-CN.md)：原current521认证、真实新 Source/IR各310步和关系MATCH720步；错误Pin/结构两实测零执行拒绝。未自动批准、未改变既有Gate，仍非统一正式新命令。

- [独立527源码投影准备器](../bind-unified-source-527-projector/README.zh-CN.md)：真实原独立522/524身份核验及527件内存完整预检通过；保持原外部路径守卫，不产生安装权限。尚未物化或运行新引擎。

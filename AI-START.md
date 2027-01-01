# AI 使用 Bind：先查图，再小提交（外部使用指南）

**不要把 Bind 当普通文件语言。** 已接受的程序是有版本的对象图，不是可自由覆盖的文本文件。可读文字仅是冷启动草案或当前图的投影。AI 默认只取得任务相关的定义、节点、端口及引用，再提出最小语义操作；不要把整个源 JSON、SQLite 或文字导出读入上下文后重写。

**命令入口先确认。** Bash 的 `bind` 是 Readline 内建命令，不是本工具。所有示例用真实绝对路径 `"$BIND"`；不要依赖 PATH、alias 或 shell 内建。帮助或实际返回的 `start_command` / `commit_command` 可能仍以裸 `bind` 开头：人工检查参数，若首词恰为 `bind`，仅把这一个首词替换为 `"$BIND"`，其他参数、审核路径及令牌保持原样。不要 `eval` 回执，也不要自动执行其中的命令。

用户入门：[第一次写程序](v24/START-HERE.zh-CN.md)。AI 短路线：[AI-ROUTES.json](AI-ROUTES.json)。当前版本与支持范围从 [当前工具](CURRENT-TOOLS.md) 和实际 project doctor / guide 确认。

**只有公开 GitHub 源码？** [从当前已实际本机构建验证的 V165 公开源码自己构建学习版](v24/bind-v165-public-source-learning/README.zh-CN.md)。实际 GCC14.2 构建、Hello、独立两数相加、双库7条原规则及稳定比较操作 r2 真实通过；使用实际本机构建证明、locator 和 local-pin，不冒充正式安装，不自动迁移旧工程。

[语言速查](LANGUAGE-REFERENCE.md)：选择可表达的实际语法、类型和运算，不凭 Python 习惯猜 Bind 语法。

## V166：修改某个表达式而不是文件

原图根身份和实际函数端口可构成标准结构化请求，复用既有 standard_replace_expression_v1；查询当前 Pin 后提案，独立规则和真实流程重新检验，明确批准才可提交。此处限定静态纯表达式。实际[九模块图编辑教程](v24/bind-v166-locked-expression-and-compile/LOCKED-EXPRESSION.zh-CN.md)。

## V165：复用既有语句移动，当前工作区读取不再重复

以真实当前 Pin 和稳定 BlockID / StatementID 查询图。锁定多模块有限相邻总纯 APP 调用的独立顺序冲突，可通过原 `standard_statement_move_v1` 提出候选，须完整原 Gate 和独立实际流程重新验证；不更新原图、不批准。当前普通文件工程的只读元数据返回同一结构，原完整身份和规则验证保留，无跨请求缓存。戳[六模块可复制练习](v24/bind-v165-locked-order-and-read/LOCKED-ORDER-REPAIR.zh-CN.md)。

## V164：实际锁定多模块缺失调用的有限修复

先有实际 Pin、独立规则及独立流程参考，再查真实调用节点。使用 standard-locked-workflow-goal-review 的明确 case、stable NodeID/指纹和独立关系；支持 app 根纯 i64 >= 常量守卫的有限 missing-call repair 家族。候选只来自原批准输入和当前阈值，必须完整原 Gate 和实际 source/IR 生命周期重新通过，唯一候选才返回未批准结构请求。不能自动修改已接受程序；证据不足不猜。详见[可复制流程纠错教程](v24/bind-v164-locked-flow-repair/LOCKED-FLOW-REPAIR.zh-CN.md)，不要拿文本重写图。

## V163：精准局部查找、真实文件与跨模块流程

- standard-find-expression 在实际当前 Pin 与明确 DefID 内精确匹配指定 canonical 表达式结构，返回实际稳定 NodeID/指纹和原直接参数节点。零匹配或过期 Pin 不猜。读图不是编辑权。
- 原 CSV 文本文件项目提供 project file review-text/start-text。用真实可读 Bind 源、独立文件案例、原属性模板审核，之后每次运行独立明确输入和新输出、原 scoped grant；新属性另行审核，不自动授权、覆盖或降级执行。
- 原 locked workflow goal review 支持明确原已批准 case ID 与实际稳定跨模块 callsite 的独立 count/order 参考。真实源+IR 事件完整一致才比较，错误逆序即使结果正确也冲突，证据不全 UNKNOWN，无自动提交。

[文件实际命令与可复制例子](v24/bind-v163-file-and-locked-flow/FILE-WORKFLOW.zh-CN.md) · [当前有限能力](v24/bind-v163-file-and-locked-flow/README.zh-CN.md)。

## V162：实际多模块应用与局部查图

- 正常已有安装中，普通多模块 manifest + 明确 use + 独立 rules 可直接 project plan，使用真实 installed catalogue 的精确纯包锁；原显式锁路线仍有效，不自行生成锁或授权。全规则必须独立审核。
- 已接受工程先查当前真实定义 standard-definition 与同一定义 node-list，用原实际 path 与 canonical SHA 验证找到唯一语义目标，别逐个查 112 表达式或读取全项目。
- 有独立签名流程要求，使用实际目标和当前 Pin；有限 incoming-literal-ordered-guard-v1 在原有候选值内尝试修复错误阈值。原 Gate 与真实独立流程通过才有未批准提案，原预览/提交另行明示；不自动迁移旧目标。

[实际规则审核与图查询，含具体命令](v24/bind-v162-multimodule-catalogue-ordered-goal/GRAPH-REVIEW-WORKFLOW.zh-CN.md) · [当前有限能力](v24/bind-v162-multimodule-catalogue-ordered-goal/README.zh-CN.md)。

## V161：索引、图形配方与受限 C 互转

- 需要按唯一键快速读取业务记录：查询实际库目录和签名，使用 Bind.Data.Index@1::build / lookup 的显式闭合泛型；先处理 Error（重复键、缺失、容量），不要猜类型或把整个图读进上下文。
- Studio 新签名配方复用原明确常量或稳定 PortID、原预览和两级确认；当前实际 HTTP 后端通过，新界面真实浏览器点击/渲染尚未验证。CLI 原图查询和 request-file 仍是 AI 首选。
- C 多文件互转使用原 c-lp64-embedded-array-project 显式 profile、原 AST 与真实源清单，业务规则另行提供，只在支持的稳定图范围修改再返回 C。任意 C/C++ 程序、任意指针/ABI 不在这次范围。

[实际入口与边界](v24/bind-v161-index-studio-c-roundtrip/README.zh-CN.md)。

## V160 普通图进阶：一个稳定操作处理多个调用或模块

- 精确当前 DefID/PortID 和 standard-refs 查全部调用，standard-signature-recipe 使用显式统一常量或原端口拷贝配方；返回原 GraphMove 请求，照常 preview 和 commit，独立 Gate 不通过就拒绝，不猜新参数。
- 多模块 use 允许明确闭合泛型参数，各模块声明全项目唯一别名，原公共包使用同一实际锁，不生成额外公共坐标。
- 普通纯标量图用 project branch --pin pin.json --output <NEW_EXTERNAL_EVIDENCE> 查询稳定分支静态目录。独立有限域和参考案例明确后，--request-file 执行原规则观察，缺省不搜索，--searches 1 最多一个明确未观察目标；见证 UNKNOWN、无自动规则或批准。

[实际范围和操作](v24/bind-v160-ordinary-graph-workflow/README.zh-CN.md)。不把整张图重新生成，不跨越原有批准边界。

## V159 普通已接受图直接 LLVM 五档优化

在实际所持 V159 Linux 工具包的真实当前普通接受工程：

~~~bash
"$BIND" project compile --pin pin.json --target freestanding-object -O2 --output optimized/app.o
~~~

输出目录先建立，文件必须是新的。另可明确 -O0/-O1/-O3/-Os；省略 -O 保持原路线。仅支持有界纯 signed i64 函数图的加减乘、比较分支及调用。实际原 checked IR、当前 revision、原 Gate 和燃料错误保持，不生成业务 C 源码，不支持的范围拒绝；返回的 ABI/状态约定不是 V158 固定嵌套记录产品 ABI。参照 [实际范围与用法](v24/bind-v159-ordinary-llvm-update/README.zh-CN.md)。性能比较只限明确合成算例，不推论整语言。

## V158 已接受图直接生成 C ABI 原生库

先查询当前真实 Pin 和主入口 DefID，普通单包纯同步固定 i64/Bool 与嵌套记录可用：

```bash
"$BIND" project compile --pin pin.json --target c-abi-native-product --cabi-export bind_inventory=App.Local@1::main --output native/libinventory.so
```

只有真实 V158 及实际符合范围的工程才使用。输出目录必须存在且新文件，C 符号名与 DefID 必须明确；无需导出/重写图或生成业务 C 代码。原业务规则不变，C 头文件实际声明输入/输出布局和状态，拒绝过期 Pin。若输出状态 UNKNOWN，先核查实际目的文件，不盲重试。实际支持边界见 [V158 用法](v24/bind-v158-accepted-native-product/README.zh-CN.md)。不自动授予宿主权限，不冒充任意 C ABI。

## V157 泛型库真实文本入口与有限目标自动化

在普通单文件新应用草案中，可明确原泛型字典参数：

```bind
use("Bind.Data.MapPatch@1::apply", "patch", {"T":"i64"})
def main(base: Param("patch","base"), changes: Param("patch","changes")) -> Returns("patch"):
    return patch(base=base, changes=changes)
```

不要自行构造一个公共具体类型库。实际工具生成应用自己的私有具体类型适配定义，原库唯一坐标和类型检查不变。当前实际图可通过 standard-definitions、node-list、node 和 standard-ports 查真实本地/原泛型端口；禁止绕过锁库范围强行导出整个图。完整闭合类型参数字典有限，Any、漏名、错名、仅返回类型参数、类型不匹配以及多文件新增泛型入口明确谢绝。原 Gate 仍需独立业务预期。

已有原 typed-match 支持范围可在真实独立目标绑定和准确有限输入域上执行 `project goal analyze --execute-coverage --branch-domain <actual-file>`，缺省0次搜索；明确授权测试探索一次时使用 `--coverage-searches 1`。未观察不等于不可达；新见证不能自动批准或补写预期。原有有界同函数相邻顺序修复通过 `standard-goal-diagnose repair`，实际独立目标和原 Gate 一致才返回稳定移动提案；相等输入不区分时 UNKNOWN。修复仍须核对新鲜预览与实际 Pin、经独立确认和原 Gate/CAS 提交，不自动修改生产程序。另建合成工程已实际明示审核、提交 r2，再用同一未变独立目标观察原 Source/IR，三个案例全部MATCH且不再提案。

## V156 静态流程图与现有 MapPatch 标准库

普通默认 GraphMove 工程的真实当前 Pin：

```bash
"$BIND" project flow --pin pin.json
"$BIND" project flow --pin pin.json --definition "$DEF" --output NEW.dot
```

DEF 来自实际定义查询，NEW.dot 必须是新文件（实际渲染器支持时也可用新 SVG）。原 checked IR 推导的结构可能路径和精确直接调用来源，不是实际执行、预测或独立目标；大纲可能省略块或操作标签，原返回明确提示。原同步 sidecar 安全检查在打开之前和全过程执行，原程序权威不改。实际独立目标分析另有原 signed origin/GoalStore 流程，不从程序推导虚假的业务要求。

```bash
"$BIND" project library find '' --all
"$BIND" project library inspect Bind.Data.MapPatch@1 --export apply
```

原 MapPatch@1 已进入106项实际安装目录，使用已有泛型 apply[T]，不提供库存专用公共库。原 V156 可用明确类型应用的结构化本地包走 `project library prepare` 自动精确锁定；V157 单文件可读显式类型 use 见上节。批量旧值冲突返回整个 Error，不返回部分更新结果。单条使用原 get/put 即可。

## V155 普通工程日常图开发（确认当前工具后）

默认普通无锁单包工作区直接查看真实能力，不扫描文件或混用另一个 profile：

```bash
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request '{"relation":"standard-development-capabilities","max_bytes":12288}'
```

选择实际 NodeID，通过 `standard-development-options` 获取当前节点和原指纹上的请求模板。有限 `standard_replace_expression_v1` 允许替换自有表达式子树；根 NodeID 保留，旧后代明确退休，新后代分配新 ID；原检查与 Gate/CAS 仍必需。语句插入/删除用真实 BlockID、相邻 StatementID 或精确旧声明指纹；不得猜位置或修改数据库。实际 61 条普通 CLI 检查覆盖表达式 x+1→x*2、插入删除和严格规则拒绝，其他列出的操作按实际支持范围。

普通工程还支持：

```bash
"$BIND" project impact --pin pin.json --request-file edit.json --cases-file cases.json
```

仅限准确当前的普通默认纯同步静态标量单包工程、一个同型标量常量或受支持二元比较修改。用下节案例格式提供独立预期，实际 Gate3 通过却发现独立参考3720→3680冲突；严格另建 Gate4 使相同修改真实拒绝。无参考仍 UNKNOWN，不自动提交，也不宣称通用表达式均可做 impact。初始 Gate 拒绝只有确定未接受且自身暂存已删除时可修正后重试；已接受/未知必须保留，绝不可覆盖。先确认真实工具和原 Pin。

## V154 专项：图节点操作与规则覆盖缺口（仅实际更新并核验后）

V154 是 Bind 0.1 的工具增强，不是新语言标准。以下仅适用于 **实际核验的 V154 工具或已更新 V145 本地学习入口，且相应能力查询成功**；旧版未更新入口仍按原范围执行；固定 V145 公开学习路线可使用[第二次合并更新](v24/bind-graph-first-workflow-v2-update/README.zh-CN.md)。不把源码候选、版本名或帮助注册当作能力。先运行原工具核验及 doctor，确认实际 CLI。已有程序仍以对象图与当前 Pin 为准，不能重写初始草案。

### 先查实际可编辑范围
依次查询，保存每次所需结果而非整图：
```json
{"relation":"standard-definitions","max_bytes":8192}
```
实际 `entry` / `definitions[].definition_id` 给出 DefID；按 `next_cursor` 翻页。选择实际自有定义，再查：
```json
{"relation":"node-list","definition_id":"<actual DefID>","max_bytes":8192}
```
```json
{"relation":"standard-edit-options","node_id":"<actual NodeID>","max_bytes":8192}
```
已安装普通工作区逐次调用：
```sh
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json --request-file query.json
```
本机源码工作区逐次调用：
```sh
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file query.json
```
只在 `operator_edit_supported: true` 时复制工具真实返回的 `request_template`，将 `new_operator` 设置为其 `allowed_operators` 中所需的一项。例如仅改 < 为 <= 时，实际请求形如：
```json
{"op":"standard_replace_operator_v1","node_id":"<actual>","old_node_sha":"<actual>","new_operator":"le"}
```
当前范围：自有的二元 i64 比较，操作数为 i64 参数引用或整数常量；保持节点身份、操作数及顺序；并非任意表达式或结构替换。普通 V154 支持指定无锁单包 GraphMove（实测）与原锁定普通配置（候选范围，未在此次普通实测覆盖）；不支持外部锁库、任意多包无锁、冻结或堆叠编辑器。按本节以外原 preview/commit 方式提交，不猜 Pin 或绕开 Gate。

### Gate 全通过还可能漏掉真实业务错误
例如折扣由 7% 改为 8%，原规则可能没覆盖批量订单；不要因为 Gate 15/15 通过就声称业务正确。V154 本机 source-local 可在提交前对 **一个同类型常量叶或受支持比较符** 的候选做只读影响探测。现有规则与另外提供的参考答案不是一回事。示例 `cases.json`（仅当你的独立业务规格确实定义 40 件、档位 2 的参考值为 3720；这不是其他订单的通用答案）：
```json
{"cases":[{"args":{"qty":40,"tier":2},"expected":3720,"reference":"independent quote example"},{"args":{"qty":20,"tier":2}}]}
```
```sh
"$BIND" project source-local impact --locator "$LOC" --local-pin "$PIN" --request-file edit.json --cases-file cases.json > impact.json
```
也可明确给每个 i64 根端口范围 `{"domain":{"qty":{"min":1,"max":40},"tier":{"min":1,"max":2}}}`，工具仅采样边缘/中点组合；最多 16 个合计唯一探测，现有批准规则超过 24 条不重放。参考 `expected` 必须配明确的独立来源描述；来源是调用者声明，工具不代替人验证。
- `existing_gate.status = ALL_EXISTING_APPROVED_CASES_TESTED_PASS`：现有规则跑过，不是全部输入正确。
- `probes[].exact_input_coverage = NOT_IN_EXISTING_APPROVED_ROOT_CASES` + `observed_change = CHANGED_AT_THIS_INPUT`：发现未覆盖变化，应要求补独立规则，不是自动判错。
- `business_truth = CONFLICTS_WITH_SUPPLIED_REFERENCE`：候选输出与另给参考冲突；先解决差异、独立审查新增规则，**不要提交**；`UNKNOWN_NO_INDEPENDENT_EXPECTED` 只是观察，不可将程序输出自封正确答案。
- `coverage_of_other_inputs = UNKNOWN`：其他输入未知；`committed = false`、`business_approval_granted = false`，不会修改图、批准规则或授予宿主权限。
探测只对实际纯 source/独立 checked-IR 同源结果比较，不能证明动态路径覆盖、全部输入或业务流程。当前没有对应普通已安装的通用 impact 命令，不能凭这个文档切换已有项目权限。

### 新项目失败和新语法
本机新建时，若 start 返回 `initial_gate_rejected`、`requested_directory_not_published: true`、`failed_stage_removed: true`，原业务规则拒绝的未发布临时工程已经由工具清除；修正草案或经独立审查后的真实规格后要重新 plan，不能重用旧审核令牌。若 `retained_stage` 非空、`acceptance_state: unconfirmed` 或 `do_not_retry_retained_stage: true`，保留现场核实，禁止盲重试或删除用户工程。

仅新建单文件草案支持显式 i64 算术 /、//、%、双参数 min/max、初始化顶层局部标量类型和有限增量赋值、整条返回/绑定值的惰性条件表达式；具体语义看 [语言速查](LANGUAGE-REFERENCE.md)。图查询有实际生成的辅助定义；不要误认为核心新增了一套运算节点。旧的 div/mod 仍向零截断；新 //、% 用 floor 语义，不能混淆。已有图不能用冷启动语法投影规则自动做任意结构修改。

## 1. 判定使用哪种真实入口

- **已取得并核验的正式 Linux x86-64 工具包：** 最新公开使用范围以[当前工具说明](CURRENT-TOOLS.md)和实际已核验工具中的 doctor/guide 为准；历史实现索引不是当前入口。当前正式记录为 V157：相邻私下更新已在独立新目录实装，15,911文件、五导览、Hello；新增真实单文件可读泛型 use 与有限目标探索和修复实际证明；GitHub 没有公开完整机器包。标准仍为 Bind 0.1。
- **只有公开仓库：** [真实可复现的 V165 源码学习入口](v24/bind-v165-public-source-learning/README.zh-CN.md)，从完整公开 Git 克隆本机构建、首次运行、稳定图修改、明确库目录和独立规则。已实际以 GCC14.2 编译复现，不是正式 V165 安装。只用实际本地证明、locator 和 local-pin，不使用正式安装 Pin 或伪造安装清单。
- 若已有工程，保持实际原工作区及其核心、规则、库锁和权限；不能以历史文档中另一个版本替换。当前 V157 工具包的核验方式（在真实工具包根目录，非 GitHub checkout）：

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v157-next/bind"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
"$BIND" project guide --topic start --limit 4 --max-bytes 8192
```

核验或 doctor 失败就停，不能跳过。对已验证的旧工具包，按那个工具包自身指南选择实际绝对 CLI；不要将路径里的 V157 猜成其他版本。以后以真实 doctor 的 `current_cli` 和实际指南为准。如果只能本地源码构建，不能用正式安装 doctor 的失败当作伪造清单的理由。

## 2. 已接受工程：AI 默认操作图

以下是普通安装工作区的选定受支持路线，不保证所有编辑 profile 都支持。先保存实际权威票据文件。如果用户已接受过工程，不能另建项目冒充修改。

1. **查当前权威及权限。** 明确现有 `workspace.json` 和实际当前 `pin.json`。Pin 包含 Store、版本和快照/源摘要；它指定你正在看的版本，不等于人已批准新修改。精确查询已接受的范围：

```sh
"$BIND" project guide --workspace workspace.json --pin pin.json --feature leaf_edit
"$BIND" project guide --workspace workspace.json --pin pin.json --topic graph --limit 4
```

先读实际结果的 `status`、`original_route` 和 `required_explicit_inputs`（如返回），不把“命令已注册”当成“当前工程允许”。若无当前票据但用户明确选择当前普通工作区，从工作目录用 `"$BIND" project current-pin --output pin-current.json` 保存真实当前版本到新文件。历史/并发头变化须重新读取，不能把旧 Pin 直接当当前。

2. **查局部结构与引用。** 查询实际函数 DefID（优先使用已有工程或创建回执中的真实 ID；本机新建工程的实际 plan 中 `entry`、或 `source-local check` 的 `core.entry` 可用于选择入口，不猜名字）。若未知且当前范围支持，尝试 `project inspect --workspace workspace.json --pin pin.json --limit 2 --max-bytes 8192` 的目录页，拒绝就要求明确目标 DefID。下面的 `DEF` 是前面实际得到的应用函数 ID，不是任意文字名。

```sh
# DEF 已设置为实际 DefID。在工作目录外使用时，显式传真实文件路径。
"$BIND" project graph --pin pin.json --definition "$DEF" --references --max-bytes 8192 > refs.json
```

对单一查询可用实际 CLI 的 `--request-file`（与 `--request` 二选一），不必把 JSON 塞进长 shell 命令。以下四种请求分别按需生成；不是全图导出。将占位符换为真实查询输出，不把占位符发给工具。

```json
{"relation":"standard-definition","definition_id":"<actual DefID>","max_bytes":8192}
```
```json
{"relation":"standard-ports","definition_id":"<actual DefID>","max_bytes":8192}
```
```json
{"relation":"node-list","definition_id":"<actual DefID>","cursor":0,"max_bytes":8192}
```
```json
{"relation":"node","node_id":"<actual NodeID>","max_bytes":8192}
```

把一种请求写入 `query.json`，运行：

```sh
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json --request-file query.json > query-result.json
```

`node-list` 返回节点 ID、路径和指纹；在同一 Pin 下用返回的 `next_cursor` 翻页（为空结束）。`node` 返回 `node.node_id`、`node.node_sha`、`node.value`。端口 ID（PortID）以查询返回为准，显示名称不是身份。跨定义引用使用 `standard-refs`（与前面的 `project graph --references` 同一类实际查询）。若 `E_BUDGET` 或页游标未推进，缩小选择或在当前工具支持的范围内提高 `max_bytes`（如 65536）；不要跳过遗漏数据。不要用文件名、文本行号或自己编出的节点编号作为身份。

3. **构造最小语义修改。** 例如在入门程序的条件 `a < 0` 中，确认实际查询定位的是阈值常量 0 的节点，而非整个比较表达式。计划只将该常量改为 1、类型不变。原规则要求 `a=-2,0,1; b=5` 的结果分别为 5,5,6，阈值改为 1 不改变这三项结果。只在实际 `node` 查询回执是该已选择 i64 常量时生成请求。

```json
{
  "op":"standard_replace_leaf_v1",
  "node_id":"<node.node_id>",
  "old_node_sha":"<node.node_sha>",
  "value":{"op":"const","value":1}
}
```

保存为 `edit.json`。不改整个定义、源文件、已接受规则、数据库、Pin 或哈希。只用编辑范围允许的原语；此请求的语法与可编辑范围是不同问题。源中存在的 `standard_replace_node_v1` 并不表示可以替换任意旧表达式：真实 direct profile 仍要求旧节点是允许的叶；本机源码普通开发只接受 `standard_replace_leaf_v1`。因此普通文本把 `< 0` 改为 `<= 0`，或改变任意语法结构、删除空行，不是这个原语的工作。不能把拒绝解释成“换一种整图重写即可”。当前范围未支持时明确说未支持；需要另行实现或按原 profile 的实际结构编辑路线。

4. **先预览，再由使用者确认。**

```sh
"$BIND" project preview --pin pin.json --request-file edit.json > preview.json
# 只读取所需字段，保留完整原回执
python3 -c 'import json; p=json.load(open("preview.json")); print(p["ok"],p["preview"]["status"],p["preview"]["preview_token"])'
```

检查实际预览的原请求、候选版本和变化，`checked_candidate_execution_pending`（若返回）只说明原检查和候选，不说明业务运行已通过。人明确确认独立业务规则下这个候选及原令牌后，才执行提交。下面是命令模板；设定的 TOKEN 必须来自本次实际预览的 `preview.preview_token`，绝不伪造、混用版本或重用旧 token。

```sh
"$BIND" project commit --pin pin.json --request-file edit.json --preview-token "$TOKEN" --next-pin pin-r2.json > commit.json
"$BIND" project run --pin pin-r2.json --args-text input.bind > run.json
```

只有成功确认新版本（原独立 Gate 与原 CAS 即对比预期当前版本再写入）且 `pin-r2.json` 真正已发布，才使用该文件运行。运行只读输出本任务关心的 `core.value` 等实际字段；不能将 `ok: true` 单独当作所有输入都正确。新业务需求必须另行明确审查，不得篡改预期让失败的程序通过。

## 3. 冷启动只在没有已接受图时

先用新目录写一个小程序草案和独立样例规则（不要执行程序后倒推答案）。参见[具体零基础例子](v24/START-HERE.zh-CN.md)。已核验安装的可读冷启动：

```sh
"$BIND" project plan --text-source main.bind --rules-text rules.bind --review review.json > plan.json
```

这是未批准草案。读完整独立规则，确认后检查实际 `start_command`，按首段方式换掉裸 `bind`；保持其余参数原样。实际 start 必须使用由计划返回的审核令牌和明确接受规则的参数，不猜 SHA。不在此文自动执行该命令。成功后以真正生成的 workspace 和 Pin 为权威，停止直接维护初始草案，转到第 2 节。输入是明确的可读参数文件（例如 `args(a=1, b=5)`）而非重写程序。

## 4. 本机源码构建的工程是另一个路线

先完成[实际 V158 本机源码学习构建/Hello 指南](v24/bind-v158-public-source-learning/README.zh-CN.md)。仅使用它实际生成的绝对 CLI，原 `locator.json`、本地 `pin.json` 及实际构建证明。创建新本机工程时实际原 `project source-local plan` 需要文本、独立规则、真实 attestation 路径和其构建回执的 SHA、显式新目录和审核输出；只有源码预览时应使用显式真实 `--library-dir`（无库用真实空目录）；`--library-lock` 若指定须与目录配对，不凭空填。实际命令参数：

```sh
"$BIND" project source-local plan --text-source main.bind --rules-text rules.bind --attestation "$ATTESTATION" --attestation-sha256 "$ATTESTATION_SHA" --library-dir "$LIBDIR" --directory "$NEW_DIR" --review local-review.json > local-plan.json
```

明确确认计划中的完整独立规则后，核对并复制实际返回的 start 命令（裸 `bind` 首词需替换）；使用实际接受回执给出的 locator 与本地 Pin。默认包/函数名若实际计划不一致，以实际回执为准。

本机图查询仍使用第 2 节的六类精确请求：`standard-project`、`standard-definition`、`standard-ports`、`standard-refs`、`node-list`、`node`。命令不同，不能混用 `--workspace`/正式 Pin：

```sh
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file query.json > query-result.json
"$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" --request-file edit.json > preview.json
# 独立审核确认实际 preview 和本次 TOKEN 后，另行调用：
"$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" --request-file edit.json --preview-token "$TOKEN" --next-pin local-r2.json > commit.json
"$BIND" project source-local run --locator "$LOC" --local-pin local-r2.json --args-text input.bind > run.json
```

本机图编辑普通范围是稳定标量叶替换，非任意控制流或运算符修改。另有明确授权的受限结构 authoring，不能据此推断全部结构编辑。遇到 `E_SCOPE` 或 `E_EDIT` 停止不支持的操作；不能切换权威、编辑锁定库或规避检查。文本投影确实可能因为修改换行符被拒绝，应回到图查询和节点操作，不把它当普通文本编辑器。原文本预览/提交若有需要，按 [V117 历史本机文本说明](v24/bind-v117-source-local-text-edit/README.md) 的精确实际形状，当前已安装相应版本支持 `--receipt compact`（可选 `--full-receipt NEW` 保存完整回执；两种 text preview/commit 路线，非通用 graph 参数）。

## 5. Pin 和失败处理

不同旧路线上 `program` 不同意思。优先使用成功操作真正发布的下一 Pin 文件；检查实际回执状态。
- `init/start` 成功的 `program` 是首个已接受 Pin。
- 普通 graph commit / `project commit` 成功的 `program` 是新 Pin，`previous_program` 是旧 Pin。
- 普通安装 `text commit` 的历史字段 `program` 是旧 Pin、`new_program` 是新 Pin；不是所有命令同义。
- 本机 `project source-local commit` / `text commit` 成功的 `program` 是新 Pin。实际外层 `head_program`（若存在且确认接受）才是本次确认的头；预览不是头，历史读取也不证明当前头。部分有严格大小上限的读取不会装饰这几个字段。
- `E_STALE`：重新查询实际头和局部结构，当前 Pin 确定后重新构造提案；禁止沿用旧指纹/token。
- `E_TYPE` / `E_EDIT` / `E_SCOPE`：不支持或类型错误。查看实际节点和能力，修改提案而非改源文件或权限。
- `E_VALIDATOR`：原独立业务规则拒绝。保留已接受版本和失败原因，不自动改规则。
- `E_PIN_PUBLISH_AFTER_COMMIT` / `E_POSTCOMMIT`、`E_LOCAL_COMMIT_UNCONFIRMED`、超时或丢失回执：可能已提交，禁止盲重试。普通已确认接受可用 `project current-pin --output NEW` 在原工作目录读取实际头，比较原回执（可能有并发版本）。本机使用实际 `recovery_locator` 的只读 `"$BIND" project source-local read --locator "$RECOVERY"` 核查 `status`、`program` 和 `actual_current_head`；不能将恢复 locator 当可写工作区。若无法确认，保持 UNKNOWN。禁止直接查询/修改 SQLite 来“恢复”。
- 业务流程和目标证据不足的 UNKNOWN 不是证明安全、不发生或已修复。不能以值相同代替过程符合目标。

## 6. 把上下文留给任务

默认 `"$BIND" --help` 是常用入口；`--help-full` 才是完整旧帮助。先 `project guide --topic graph`（或 start/library）和准确的子命令 `--help`；不把整个长历史清单、完整图或完整回执塞进 AI 上下文。Guide 分页的 `omitted_routes` 是整个页外数量；使用 `offset + returned >= total_routes` 判断结束，续页核对 `full_topic_sha256` 一致。保存完整原回执到独立文件，读取本任务字段；不要截掉或丢弃失败 evidence。库查询使用真实目录 `project library find` → `inspect` → `plan`，只有真实 selected-entry check 才说明该入口检查结果；目录声明不等于全库可运行。

**文档证据边界：** 上述命令依据公开原 CLI/adapter 及历史实际操作。全新公开完整克隆的固定 V145 本机源码路线已实际查询 12 个稳定节点，一处常量 0→1 成功预览及 Gate3 提交、r2 运行得到 6；旧 Pin E_STALE；1→2 被 E_VALIDATOR 拒绝，未发布 pin3 且 r2 仍返回 6。这条历史源码例子不是正式安装路径或全语言验收。具体版本/工程仍以真实核验结果为准；公开研究不等于安装能力。当前语言不是成熟的任意文本/结构编辑器。

## 公开源码多模块开发

仅有 GitHub 源码时，可使用[已实际复验的公开 V167 多模块学习入口](v24/bind-v167-public-source-learning/README.zh-CN.md)，按模块清单起盘、绑定真实本机核心、查当前稳定身份和小提交。已从完整公开 Git 全新本机构建实际复验；真实新本机核心与原本机核心字节一致，且单/多模块实际通过，不代表正式安装。

## V167：多模块公开源码路径与 C 互转

公开源码学习可实际按模块清单、独立规则、精确库锁和当前稳定节点小提交，影响分析可在提交前以另给的独立预期揭示有限原规则覆盖缺口。正式 V167 的 C 互转实际限 C11 LP64 固定结构体/数组等受支持规则。详见[公开多模块路线](v24/bind-v167-public-source-learning/README.zh-CN.md)和[C 实际可复制教程](v24/bind-v167-c-partial-initializers/C-ROUNDTRIP.zh-CN.md)。

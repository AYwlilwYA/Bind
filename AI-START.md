# AI 使用 Bind：先查图，再小提交

**已有程序先用[图编辑快捷引导](v24/bind-graph-guide/README.zh-CN.md)（[简短机器路线](v24/bind-graph-guide/AI-QUICK.json)），只读查询实际操作、节点与调用端口，不猜 JSON 模板或权限。**

**统一的普通开发入口：** 从公开仓库根使用 [`./bindlang`](README.md#第一次使用)。先使用自己实际可用的学习目录，生成明确的 context；已有程序必须使用原工具、真实 locator 及当前已确认的 Pin。不读取当前目录猜工作区，不自动切换版本或迁移图。

- [图优先统一命令和真实示例](v24/bind-current-wrapper/README.zh-CN.md)：plan/start、run、graph、preview/commit 全部经过原工具。
- [当前公开图开发工具](v24/bind-current-learning/README.zh-CN.md)：真实 521 源码学习入口支持受影响定义查询；只读调用闭包不裁剪原完整 Gate。原 V180 工具仍独立支持旧工程，affected 可能返回 E_SCOPE。
- [统一版本选择](v24/bind-toolsets/README.zh-CN.md)：默认 current，新的 current-flow 源码工具使用同一根入口但须明确选择自己真实的新学习根；已有旧项目按原 context 使用。联合图关系、非相邻提案及非空 WAL 只读工作台的具体范围见[源码合并说明](v24/bind-current-flow-merge/README.zh-CN.md)。不把可选源码认作正式安装。

**Bind 是图语言，不是文件语言。** 程序本体是已接受的带版本对象图；函数、节点和端口拥有稳定身份。可读文字是新建程序的草案或查看图的投影。已有工程不要用 `sed` 修改导出文字、重写整张 JSON 或直接修改 SQLite。只提取任务相关的节点、定义、端口和调用关系。

## 1. 先确定真实工具和项目

- Bash 内建 `bind` 与本工具重名。所有命令使用实际可执行文件的绝对路径 `"$BIND"`。先执行 `export PYTHONDONTWRITEBYTECODE=1`，避免在工具目录生成临时 Python 缓存。当前正式 V169 和公开本机学习路线的实际 plan 已返回真实 CLI 绝对路径开头的 start_command，无需手工替换。历史回执若仍以裸 `bind` 开头，只换首词为真实路径，其余审核参数保持原样；不要 `eval`。
- 持有正式 Linux x86-64 工具包：先按[当前工具说明](CURRENT-TOOLS.md)核验真实包，运行 `"$BIND" project doctor` 和 `"$BIND" project guide --topic graph --limit 4`。以真实版本、能力和 Pin 为准。
- 只有公开 GitHub 源码：按[首个程序教程](LEARN.zh-CN.md)准备工具；根 `./bindlang --context CONTEXT tool-info` 核对实际 CLI。图形模式见[同一工具的工作台](STUDIO.zh-CN.md)。本机认证核心不是正式安装，不能替换已有正式工程的权限。
- 已有工程：先取得其真实当前 Pin、workspace 或 locator，不另建工程冒充修改。只有新项目才使用 plan/start。 如果你只有导出的纯对象图、还没有已接受工作区，可以使用[已有图的本机起盘路线](v24/bind-v172-multifile-typed-locals/OWN-GRAPH.zh-CN.md)，独立规则需要你自己确认。

## 2. 已有程序：查局部图，提出小修改

日常路线是 **查能力和当前 Pin → 查目标 DefID/NodeID/PortID → 选择原语 → 预览 → 独立规则与提交 → 使用新 Pin**。

公开本机已有程序，先保持项目原工具和明确的 locator/Pin。例如从仓库根调用，`CONTEXT` 是你实际保存的配置：

```bash
./bindlang --context "$CONTEXT" graph ops
./bindlang --context "$CONTEXT" graph defs
./bindlang --context "$CONTEXT" graph ports 'ACTUAL_DEF_ID'
./bindlang --context "$CONTEXT" graph refs 'ACTUAL_DEF_ID'
# 支持 affected 的实际工具可直接查跨调用闭包：
./bindlang --context "$CONTEXT" graph affected --definition-id 'ACTUAL_DEF_ID'
```

替换 ACTUAL_DEF_ID 为真实查询所得，不猜名字或节点编号。若 E_SCOPE，按实际工具能力继续，不自动改工具身份。

当真实 current 521 context 已经可用时，可选择[单次局部查询](v24/bind-intent-text/README-FOCUS.zh-CN.md)，取得一张不超过 16 KiB 的节点/端口/反向引用/静态影响卡片；仅在显式给定当前独立目标包时附业务期望。若超限须缩小查询，不读整图。该候选不改变根 bindlang 或批准权限。需要记录解释而非修改程序时，用[独立便签](v24/bind-intent-text/README-NOTES.zh-CN.md)：便签 CAS 和程序 CAS 不同。

正式工作区，先查能力（路径均来自实际项目）：

```bash
"$BIND" project guide --workspace workspace.json --pin pin.json --topic graph --limit 4
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json --request-file query.json > query-result.json
```

公开本机源码工作区则使用原 locator 与本地 Pin：

```bash
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file query.json > query-result.json
```

查询文件是小型结构化请求，不是程序源码。按实际需要选择 `standard-definition`、`standard-ports`、`standard-refs`、`node-list` 或 `node`。例如当前项目已有 `App.Local@1::invalid_batch`，需要找其中的小于比较：

```json
{"relation":"standard-find-expression","definition_id":"App.Local@1::invalid_batch","match":{"op":"prim","name":"lt"}}
```

上例的函数名只属于配套练习；在实际项目用真实查询到的 DefID。该精确查找在公开 V168 实际支持，其他工具先查自己的能力。查不到唯一目标则停止，不能猜 ID、旧指纹、函数签名或来源端口。`node-list` 按实际游标分页，不把全图读进上下文。

选择对应编辑原语，不根据文本编辑器的限制推断图编辑：

| 目的 | 入口（必须检查当前图能力） |
|---|---|
| 同类型常量替换 | `standard_replace_leaf_v1`，实际节点与旧指纹 |
| 受限 i64 比较符替换 | `standard_replace_operator_v1`，按 `standard-edit-options` 返回的模板和操作符 |
| 受限纯表达式替换成其他表达式或已有函数调用 | `standard_replace_expression_v1`，按 `standard-development-capabilities`、`standard-development-options` 和实际 `standard-ports` |
| 私有参数显示名，不改ABI和PortID | `standard_port_display_rename_v1`；[V175 实际候选](v24/bind-v175-private-port-display/README.zh-CN.md)，按真实当前 capability，非任意函数重命名 |
| 私有函数新增参数，逐调用点明确自己的输入 | `standard-signature-draft` → `standard_signature_add_v1`；[V174 本机候选及真实例子](v24/bind-v174-explicit-site-signature/README.zh-CN.md)，当前能力查询必须支持，不能猜每个调用点的参数；人类可用[图形逐调用签名面板](v24/bind-v177-source-local-explicit-site-studio/README.zh-CN.md) |
| 私有函数新增参数、同步完整同应用静态调用 | `standard-signature-recipe` 查询真实草案与配方，`standard_signature_add_recipe_v1`；[实际例子](v24/bind-v169-local-signature-recipe/README.zh-CN.md)，仅安全复制或明确常量 |
| 语句移动、参数删除或其他结构操作 | 选择实际 `project guide` / 当前 `standard-development-options` 公开并允许的操作；无支持则停止，不以重写图替代 |

**多 AI 同图协作：** [真实同图小提交教程](v24/bind-g03-same-graph/README.zh-CN.md)。若其他人先提交导致 E_STALE，从新接受回执取得真实 Pin，再查询原 NodeID 与指纹。不同节点且原指纹、独立业务意图均有效，才重新 preview 取得新 token；若同节点已改，停止冲突提案，不能把新指纹静默替换进旧请求。原 Gate 仍完整重检。 若涉及函数签名的跨调用点迁移，使用[完整静态足迹重提案助手](v24/bind-signature-reproposal-guide/README.zh-CN.md)：旧 draft 绝不能复用，调用根指纹变化须重新逐处审查与明确绑定。 对已保存的同型标量常量或受支持的 i64 比较符请求，现有[只读重提案助手](v24/bind-reproposal-guide/README.zh-CN.md)可通过真实当前查询给出原样重预览建议；它不执行预览、提交或业务批准。

**别猜 `--request-file` 格式。** 用工具返回的模板，保留真实 NodeID/旧哈希，填入经过类型检查的表达式值和实际 PortID。示范：[同类型常量和比较符](v24/bind-v167-public-source-learning/README.zh-CN.md)；[把比较换成函数调用：真实五模块双库完整请求](v24/bind-v168-public-source-learning/EXPRESSION.zh-CN.md)；[正式锁定工程结构编辑](v24/bind-v166-locked-expression-and-compile/LOCKED-EXPRESSION.zh-CN.md)。后者的权限和本机路线不同。

如果人类希望通过图形工作台操作，使用[同一工具的图工作台教程](STUDIO.zh-CN.md)。它与原 source-local CLI 使用同一图查询、预览与提交，不是文件编辑器；当前实际 HTTP/CLI 与模拟 DOM 已验证，真实浏览器及正式安装待验证。查看并逐级返回实际静态调用节点参见[调用导航](v24/bind-v176-source-local-call-navigation/README.zh-CN.md)，不要把静态边当运行轨迹。直接修改比较符号参见[图形比较编辑](v24/bind-v175-source-local-comparator-studio/README.zh-CN.md)，保留原操作数与身份。跨函数复制同型表达式可用[本地图剪贴板](v24/bind-v174-source-local-graph-clipboard/README.zh-CN.md)，明确绑定真实 PortID，不复制源身份、便签或权限。

## 3. 预览、独立规则、提交

正式工作区（当前实际 Pin）：先进入实际包含 `workspace.json` 的工程目录，使用：

```bash
"$BIND" project preview --pin pin.json --request-file edit.json > preview.json
# 检查本次真实 preview 后明确批准；TOKEN 来自 preview.preview_token
"$BIND" project commit --pin pin.json --request-file edit.json --preview-token "$TOKEN" --next-pin pin-r2.json > commit.json
"$BIND" project run --pin pin-r2.json --args-text input.bind > run.json
```

本机源码版本使用对应的 `project source-local preview/commit/run`，明确 `--locator "$LOC" --local-pin "$PIN"`；[精确实际命令与 JSON 模板](v24/bind-v168-public-source-learning/EXPRESSION.zh-CN.md)。原 Gate 与原 CAS（提交时核对当前版本）均保留。旧 Pin 不可用于新编辑。只在新 Pin 实际成功发布后使用它。

类型正确不意味着业务正确，Gate 全通过也仅证明已列规则。 [真实不同节点的业务冲突](v24/bind-semantic-collaboration-impact/README.zh-CN.md)：旧5规则全部通过，数量110的新候选88仍违反独立期望99；不得自动提交。 [只读业务审查助手](v24/bind-business-review-guide/README.zh-CN.md) 可执行明确独立期望并核对实际同候选 SHA；任何冲突、UNKNOWN 或身份不一致均拒绝，有限通过仍须明确审查。[独立函数静态边界](v24/bind-v186-static-function-boundary/README.zh-CN.md)另查真实已校验 IR 全部静态潜在调用闭包及纯能力/出口上限，不能依赖现有测试碰巧执行不到违规调用。有限只读影响分析可以提供独立参考用例，不修改图或规则：[公开本机复合输入影响分析](v24/bind-v167-public-source-learning/README.zh-CN.md)。没有参考答案的变化标记 UNKNOWN，不将程序自己的输出作为业务真值。另有[独立有限业务关系观察](v24/bind-finite-relation-research/README.zh-CN.md)：源/IR 比较显式有限输入域，不修改原 Gate，不把 UNKNOWN 当作通过；可以先用[可读关系草案](v24/bind-relation-draft-research/README.zh-CN.md)转换独立请求，避免手写 JSON。 可选[独立业务边界探查](v24/bind-v171-independent-boundary-probes/README.zh-CN.md)生成有限明确输入与独立预期，然后用原 source-local impact 比较，不把旧输出当真值。程序最终结果相同也不代表执行顺序正确；独立流程目标需另外证明。[本机独立流程对齐](v24/bind-v180-source-local-flow-reference/README.zh-CN.md)已在独立累计源码候选中用真实源/IR比较调用发生和先后；当前累计 V180 本机学习入口已实际可用，不是正式安装版。另有[相邻顺序自动纠错建议](v24/bind-v181-source-local-order-repair/README.zh-CN.md)：后继独立 V181 源码预览，实际独立目标与原 Gate 检查，不自动提交，旧学习工具不冒充支持。参见[正式流程诊断实操](v24/bind-v174-nonadjacent-flow-repair/README.zh-CN.md)；新非相邻纠错目前只在隔离源码中实际验证，不是已安装能力。另见[分支组合探索](v24/bind-v175-complete-branch-path/README.zh-CN.md)，边级已覆盖不等于组合已覆盖；新自动目标尚未集成正式 CLI。另有实际[本机源码 CLI 分支组合探索](v24/bind-v176-source-local-branch/README.zh-CN.md)，只可在原检查支持的无环纯标量范围执行；遇到 UNKNOWN 不得自行批准。人类可用[同一工具的只读分支工作台](STUDIO.zh-CN.md)明确输入域和一次探索。

**真实六模块联合流程练习：** [从独立意图绑定实际流图并审查修复](v24/bind-g06-flow-collaboration/README.zh-CN.md)，原8数值规则全过仍查出流程顺序和价格来源错误；真实安全相邻移动经明确接受至r2，八情景MATCH。错误来源和截断观察仍拒绝/UNKNOWN。

[真实漏测分支和受限 schema5 局部观察](v24/bind-g07-flow-branch-coverage/README.zh-CN.md)：独立标量 sibling 原solver发现未覆盖实际路径、源与IR一致、独立目标冲突，明确修复。原schema5真实受限闭包观察及独立schema1模型仅在实际checked闭包精确一致时使用，不宣称全根路径预测。

[独立业务意图可读文本](v24/bind-intent-text/README.zh-CN.md) 可从明确调用/顺序/禁止和有限输入目标生成原参考与搜索意图，真实稳定绑定与原JSON同字节；[真实test-only及路径搜索](v24/bind-g07-root-witness/README-PATH-SEARCH.zh-CN.md) 在原接受图中只读观察用户独立指定的新输入，未执行候选仍UNKNOWN，不改原独立批准规则。

**按目标节点反推输入。** [真实当前图预测命令](v24/bind-root-prediction/GRAPH-PREDICT.zh-CN.md) 直接指定根 DefID、条件 NodeID、方向和可读有限域；先查实际指纹和当前 Pin，再生成请求，返回未执行的候选，不手拼整图或猜业务真值。 随后[实际独立 test-only 验证](v24/bind-root-prediction/VERIFY-WITNESS.zh-CN.md)，只对明确独立业务目标给出 MATCH/CONFLICT/UNKNOWN，不自动更新规则。

**日常直接观察流程、预测分支和定位修复。** 统一入口仍使用原工程的真实 context、locator 和当前 Pin。先执行 `./bindlang --context "$CTX" tool-info`；已有接受图查单节点用 `./bindlang --context "$CTX" graph node "$NODE"`，不要用不存在的顶层 `node`。`file nodes` 是另一条文件项目路线，需要自己的 context、目录、真实 build receipt 与 Pin；不能拿它代替普通图的 locator/Pin。下面三个新只读入口只在已验证的 current（521）工具范围使用；不能因为 GitHub 有 525/527 源码就假定已安装或可提交。

**一个不手拼图 JSON 的只读工作流**（在仓库根；以[六模块订单练习](v24/bind-g06-flow-collaboration/README.zh-CN.md)实际目标为例，不将示例 ID 或目标套进其他项目）。设 `CTX` 为已有当前 context，`INTENT` 为独立事先给定的业务目标 JSON（可用该练习的 `example/independent-flow-intent.json` 或按[可读意图教程](v24/bind-intent-text/README.zh-CN.md)转出）；`DOMAIN` 为[有限根输入域文件](v24/bind-root-prediction/GRAPH-PREDICT.zh-CN.md)；`OUT` 为新绝对证据目录，必须在工程、学习根、仓库及 intent 所在目录之外。实例命令如下，实际图从查询取得 DEF/NODE，例中为 `App.Local@1::main` / `N60`：

```sh
sha() { sha256sum "$1" | cut -d' ' -f1; }
mkdir "$OUT"
./bindlang --context "$CTX" graph node "$NODE"
./bindlang --context "$CTX" flow catalog --output "$OUT/catalog" > "$OUT/catalog.stdout"
# 用完整 STATIC_CATALOG_ONLY 回执与独立目标绑定稳定节点，不手写全图：
python3 -B v24/bind-g06-flow-collaboration/make-reference.py "$OUT/catalog.stdout" "$INTENT" "$OUT/reference.json" "$OUT/static.json"
./bindlang --context "$CTX" flow observe --request-file "$OUT/reference.json" --request-sha256 "$(sha "$OUT/reference.json")" --output "$OUT/flow"
# 对明确独立目标的冲突推导局部修改假设（不是原 flow propose 顺序提案）：
./bindlang --context "$CTX" flow repair-hypothesis --intent "$INTENT" --intent-sha256 "$(sha "$INTENT")" --flow "$OUT/flow" --flow-sha256 "$(sha "$OUT/flow/call-flow-reference.json")" --output "$OUT/repair"
# 也可对实际选中根条件反推一个有限域输入，保存完整根 stdout：
./bindlang --context "$CTX" branch predict --definition "$DEF" --node "$NODE" --condition true --domain "$DOMAIN" --domain-sha256 "$(sha "$DOMAIN")" --catalog "$OUT/catalog.stdout" --checked-ir "$OUT/catalog/checked/checked-ir.json" --output "$OUT/predict" > "$OUT/predict.stdout"
# 只有预测给出实际候选、且已明确独立预期，才实际只读 test-only 验证：
./bindlang --context "$CTX" branch verify --prediction "$OUT/predict.stdout" --prediction-sha256 "$(sha "$OUT/predict.stdout")" --prediction-report "$OUT/predict/prediction/report.json" --catalog "$OUT/catalog.stdout" --checked-source "$OUT/catalog/checked/transport.json" --checked-ir "$OUT/catalog/checked/checked-ir.json" --intent "$INTENT" --intent-sha256 "$(sha "$INTENT")" --case audit_denied --expected-i64 -30 --test-only --output "$OUT/verify"
```

逐步人工/AI核对返回状态，再进行下一步；不要整体脚本盲跑。特别是 `--catalog` 要完整目录命令 stdout（不是输出目录内同名 `catalog.json` 内层表）；`--prediction-sha256` 要根 stdout 文件的字节 SHA，不能取其 JSON 内 `prediction_stdout_sha256` 字段（那是下层报告的摘要）。两种错误已用实际公开根验证均拒绝，原图不改。 `PROPOSED_NOT_PREVIEWED` 是假设、`PREDICTED_NOT_EXECUTED` 是未执行见证，`MATCH` 仅代表本次明确有限独立测试匹配，不是批准或全输入正确。 `UNKNOWN` / `CONFLICT` 不视为通过，新证据不能自动改原独立规则或 Pin；接受新版本后必须重新查图、生成同一新 Pin 的目录和证据。当前正式复合批次仍 HOLD，不能拼两个模板/令牌来提交。

原 `flow catalog / observe / propose`、`branch catalog / observe / search` 仍按真实工具支持范围执行，原顺序提案不自动提交；完整帮助、适用范围见[统一入口教程](v24/bind-toolsets/README.zh-CN.md)、[根预测](v24/bind-root-prediction/GRAPH-PREDICT.zh-CN.md)、[真实独立验证](v24/bind-root-prediction/VERIFY-WITNESS.zh-CN.md)、[因果修复假设](v24/bind-causal-auto-propose-research/README.zh-CN.md)。

## 4. 新项目：草案只用于起盘

没有已接受图时，只有公开源码的新手先用[第一课](LEARN.zh-CN.md)新建可读程序和独立业务规则；已有正式工具的用户看[正式工具入门](v24/START-HERE.zh-CN.md)。正式工具执行 `project plan --text-source main.bind --rules-text rules.bind --review review.json`。审查完整规则后再按真实生成的 start 命令建立项目。公开本机单/多模块分别按[本机真实教程](v24/bind-v167-public-source-learning/README.zh-CN.md)，使用真实本机证明和库锁。成功接受后立即转到第 2 节，不继续维护草案并期望图自动同步。

## 5. 失败、并发和输出读取

- `E_STALE`：停止当前提案，取得实际最近一次成功提交发布的新 Pin，再查当前图、重新提案；不用旧指纹/令牌。正常本机 locator 本身不提供取得新 Pin 的权限：从实际操作者或明确成功回执的 `--next-pin` 文件取得后继票据；若无法确认，不猜、不复制旧 Pin 或重新建工程代替。只有原工具明确返回的只读 recovery locator 才可用于下条恢复流程。正式 `project current-pin --output NEW` 仅从实际包含 `workspace.json` 的已明确正式工作区目录使用。
- `E_TYPE` / `E_EDIT` / `E_SCOPE`：实际类型或操作范围不支持。查当前能力，不切换身份或绕过门禁。
- `E_VALIDATOR`：独立规则拒绝，保留旧版本，不自动改规则。
- `E_OUTPUT`：先阅读实际错误文字。当前正式 V169 的实际 plan 在审核文件已存在时返回明确的 `review output already exists; no overwrite`，并保留原文件。换新的审核文件名，不覆盖或删除旧证据。
- `E_PIN_PUBLISH_AFTER_COMMIT` / `E_POSTCOMMIT` / `E_LOCAL_COMMIT_UNCONFIRMED` 或丢失回执：可能已提交，禁止盲重试。正式在实际工作区读取当前 Pin；本机按实际返回的只读 recovery locator 执行 `project source-local read --locator "$RECOVERY"`，不能用恢复 locator 编辑。无法确认就保留 UNKNOWN。
- 旧命令 `program` / `new_program` 定义曾有差异：正式 graph commit 和本机 source-local commit 的 `program` 为新 Pin，旧正式 text commit 的 `program` 是旧 Pin、`new_program` 是新 Pin。优先实际成功发布的 `--next-pin` 文件及确认后的 `head_program`（若提供），预览不是头。

**更多资料：** [运算、类型、循环与语法速查](LANGUAGE-REFERENCE.md) · [机器可读命令路线](AI-ROUTES.json) · [工具选择](CURRENT-TOOLS.md)。默认 `--help` 和精确子命令 `--help` 即可，无需 `--help-full` 历史清单。完整回执保存到文件，AI 只读取当前任务需要的字段。 可选使用[简洁回执工具](v24/bind-brief/README.zh-CN.md)，小型 query 仍可直接调用原 CLI。历次内部工程演进与历史试验移至[开发记录](DEVELOPMENT-HISTORY.md)与[历史工具范围](DEVELOPMENT-TOOLS-HISTORY.md)，不是入门必读。

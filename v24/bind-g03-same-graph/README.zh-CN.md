# 多个人/AI 同时改一张 Bind 程序图

程序是一张已接受、带版本号的图，不是可以让每个 AI 各自覆盖的源文件。**小提交**的基本单位是一个明确语义请求，既不是一整份导出文本，也不是整图 JSON。

先完成[第一课](../../LEARN.zh-CN.md)及[图编辑教程](../bind-graph-guide/README.zh-CN.md)。创建自己独立的合成项目，不使用他人的 Store/Pin。以下说明同一 Store 内两个 AI 的协调方法。

## 两个不同的节点

1. A、B 各从当前接受的同一个 Pin 查询自己的稳定 NodeID、节点指纹及原操作模板，明确具体业务目标。不要猜 ID 或用数组位置作为身份。
2. 各写一个小请求 JSON：使用原查询返回的模板填写明确的新表达式。分别调用原 preview。预览不是独立规则通过，也不产生新版本。
3. 独立审查 A 的候选和实际规则后，显式提交 A。只有原完整 Gate/CAS 通过且新 Pin 真正发布，才承认 head 已推进。
4. B 的旧 Pin/旧候选即使曾预览成功，也不能继续提交到新 head。保留拒绝，不做无限重试，不覆盖任何 Pin。
5. B 需要从 A 的真实接受回执获取新 Pin，再查询自己的 NodeID。仅当身份和原指纹未变化、上下游语义仍适用、独立业务预期允许时，才可重新提案。原请求仍引用原节点指纹；新的 preview token 应来自新 head，不能移用旧 token。
6. 独立审查这一新候选后显式提交。完整 Gate 仍会运行；不绕过它。新 Pin 运行结果应和独立预期对照。

## 同一个节点

如果 B 的原目标已被 A 改过，即使 B 能获得新 Pin，旧指纹也已经不成立。停止，不把新指纹悄悄替换进旧意图；需要重新讨论业务含义，生成一个新的、经过独立审查的语义请求。

## 统一入口：先查当前图

若已按入门文档配置根工具 `bindlang` 与自己的项目 context，查询当前接受图中的真实节点：

```bash
./bindlang --context "$CONTEXT" --pin "$HEAD_PIN" graph node "$NODE_ID"
```

`NODE_ID` 来自你先前的实际图查询；`HEAD_PIN` 来自真实最新接受回执。实际输出的 `program.revision` 是当前版本，`node.node_sha` 是节点指纹。本例对 r3 的真实 `N94` 查询返回数量上限 120；它不是任意项目的节点号。统一入口 `query`、`preview`、`commit` 的真实请求参数见[图优先操作](../bind-current-wrapper/README.zh-CN.md)。

## 原工具命令

以下 BIND 是教程中核实的实际绝对路径，不使用 Bash 内建的同名 bind。对于冻结的本机学习源码路线，使用已核实的 Python 并禁止生成字节码缓存：

```bash
export PYTHONDONTWRITEBYTECODE=1
python3 -B "$BIND" project source-local query \
  --locator "$LOCATOR" --local-pin "$HEAD_PIN" --request-file node-query.json

python3 -B "$BIND" project source-local preview \
  --locator "$LOCATOR" --local-pin "$HEAD_PIN" --request-file edit.json

# 审查后填写上一步真实的 preview.preview_token；next-pin 为从未使用的新路径。
python3 -B "$BIND" project source-local commit \
  --locator "$LOCATOR" --local-pin "$HEAD_PIN" --request-file edit.json \
  --preview-token "$TOKEN" --next-pin "$NEXT_PIN"
```

需要查询当前真实 head 时，按现有回执与恢复规则操作，不猜票据。提交失败或未知时不移动/覆盖旧票据。任何读写、重提案和提交都要使用同一原 Store 的确切已接受 Pin。真实操作模板及支持边界见原图编辑教程。这里不提供自动重放、自动合并、自动业务批准或任意图编辑的承诺。

## 已实际验证的范围

使用当前学习源码工具，在独立合成三模块 invoice 项目中（六个锁定依赖）：

- 初始图 r1 接受时原独立 Gate 的 18 个案例精确通过。
- A 提案改变数量上限 100→120；B 提案改变单价字段文本字节上限 128→64；C 竞争提案改变与 A 相同的数量上限 100→110。三个候选都基于同一个 r1，均实际预览成功，未改变原图。
- A 明确接受，完整原 Gate 18/18 真正提交到 r2。B、C 使用原 r1 Pin 和各自原 token 的提交均被原工具返回 E_STALE，未发布新 Pin。
- r2 上查询发现 B 的稳定 NodeID 及原指纹均不变；C 对应的节点身份仍在但指纹已变。C 用真实 r2 Pin 及原请求预览仍返回 E_STALE（exact current root fingerprint），没有将新指纹静默填入。
- B 在 r2 用同样的显式业务请求重新预览，取得新 token 后明确接受，完整原 Gate 18/18 真正提交到 r3。最终 A/B 稳定节点及指纹精确匹配两份接受候选，另一个未修改字段仍为原节点与原指纹。
- r1、r2、r3 的原 18 个规则编号、参数及独立期望逐项相同；没有为接受候选改写原规则。旧 Pin 保留原字节，拒绝没有新 Pin。

这里证明的是**同一张图上的并发提案、原 CAS 拒绝旧版本、人工/AI 明确协调后重提案且完整独立 Gate 保持**。没有自动协调/合并的结论，也没有对全部输入的数学证明、任意冲突自动化、不同平台或真实生产订单批准。

r3 又实际通过原 checked IR 独立校验。使用 3 个代表性原案例和 7 个提前确定的新增边界案例，从保存图运行与独立 IR 运行各一次（20 次），全部值、执行步数及独立预期匹配：数量 100/110/120 的单价 2.00 无折扣总额分别为 200.00/220.00/240.00；121 被拒；65 字节单价字段被原结构验证拒绝，64 字节非法单价通过结构验证后被定点解析拒绝；65 字节非法折扣仍按未修改的原折扣规则进入定点拒绝。正常折后 89.77、半偶舍入 0.13 和超过 1 的折扣拒绝三个原对照也保持。

这是现有合成项目的有限验证，不是对任意大小工程、任意并行调度、全部输入、所有 ABI/优化路径或所有业务规则的证明。

已保存旧请求和成功预览时，可以使用[只读重提案助手](../bind-reproposal-guide/README.zh-CN.md)检查能否原样重新预览。当前真实实测范围为 i64 常量表达式和 `<`→`<=` 比较符，不执行自动合并、预览、批准或提交。

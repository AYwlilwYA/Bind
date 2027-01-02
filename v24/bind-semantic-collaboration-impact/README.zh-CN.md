# 两个不同图节点也可能产生业务冲突

同一张 Bind 程序图上两个小提交的 NodeID 不同，并且旧请求目标指纹仍然相同，并不意味着业务意图不冲突。即使原来的有限 Gate 全通过，也不能据此自动接受后一个请求。

此处是真实运行的**合成订单练习**，单价固定为 1，金额按整数算，返回 -1 表示拒绝输入。不涉及真实收费。

## 独立业务目标

- 初始只允许数量 1–100，统一折扣 10%。
- A：扩大允许数量到 120，新增的 101–120 仍然享受原 10%。
- B：原 1–100 范围折扣升到 20%，不能扩大该新折扣的适用范围。

`example/rules.bind` 是故意保留的初始有限独立规则，仅覆盖小数量、无效输入和超过 120 的情况，不能声称完整覆盖业务。另有提前独立确定的 `example/independent-business-cases.json`，包含 q80 应为64、q110 应为99、q121 应拒绝。它不是程序执行结果，也不自动批准新的规则。

## 复现路径

按[第一课](../../LEARN.zh-CN.md)、[图编辑](../bind-graph-guide/README.zh-CN.md)与[重提案助手](../bind-reproposal-guide/README.zh-CN.md)取得真实当前 source-local 工具。另在自己的新目录用本例 app.bind、policy.bind、modules.bind、rules.bind 和原公开 `Bind.Std.Pure.Values@1.json` 走原 plan → 独立阅读规则与 review → 明确 start，得到实际 r1 Pin。不要改任何已有接受图、旧规则或旧 Pin。

从 r1 的实际图查 A 和 B：

1. 在 `App.Local@1::quote` 查比较 gt，再查常量 100。原图里有两个 100，必须选择 gt 比较节点第二个操作数的那个，不是除法分母；通过真实表达式查询得到稳定 NodeID 与旧指纹。填原 replace_expression 模板，值 120。
2. 在 `App.Local@1::discount_rate` 查唯一常量 10，通过原表达式模板提出 20。两个请求从同一 r1 分别原 preview。预览只检查候选，不代表已接受。
3. 独立审查 A 后明确执行原 commit，经原完整 Gate 成功得到 r2。B 的原目标 NodeID、指纹不变，只读重提案助手会给出结构性的重预览建议。另以真实 r2 Pin 及原 B 请求执行新 preview。
4. **真正的 B 业务目标不是全局 20%。** 使用原只读 impact 对同一个候选检验提前确定的独立范围规则。原 impact 支持精确标量 leaf 和比较符请求；在这个例子中 B 恰好是同一个标量常量叶，可按原 documented leaf 操作填写同一 NodeID、同一旧指纹、同一值 20。不要把不支持的复杂表达式转换成 leaf。
5. 以真实 r2 head、明确 B 的标量 leaf 请求，以及独立期望文件运行原工具（不提交）：

```bash
export PYTHONDONTWRITEBYTECODE=1
python3 -B "$BIND" project source-local impact \
  --locator "$LOCATOR" --local-pin "$ACTUAL_R2_PIN" \
  --request-file B-impact-leaf.request.json \
  --cases-file independent-business-cases.json > observation.json
```

必须核对原 impact 返回的 candidate_source_sha256 与此前 B 实际表达式 preview 的 candidate_source_sha256 完全一致；如果不一致，不把一个候选的证据套到另一个。原 impact 仅在实际纯 Source 和独立 checked IR 输出及执行步数一致时给出 OBSERVED；原 Gate replay、独立期望和观察值始终区分。

## 实际运行结果

使用真实当前学习源码工具、锁定原纯值库，独立两模块项目初始 Gate 5/5。A 的真实原提交 Gate 5/5，实际 r2。B 的真实重预览后，原 impact 对完全相同候选运行五条原 Gate，返回 ALL_EXISTING_APPROVED_CASES_TESTED_PASS；但原规则没有 q110 这个输入覆盖。实际原 Source 与独立 checked IR 验证的结果如下：

| 数量 | 保存图 r2（A） | 未接受候选（A+B 全局折扣） | 预先独立期望 |
|---:|---:|---:|---:|
| 80 | 72 | 64 | 64 |
| 110 | 99 | 88 | 99 |
| 121 | -1 | -1 | -1 |

q110 的实际 impact 状态为 CONFLICTS_WITH_SUPPLIED_REFERENCE。虽然 B 图节点仍与原指纹一致、结构助手可建议重预览、原五条 Gate 也全绿，**明确独立的业务意图不允许这个候选接受**。没有执行 B commit，不发布 r3；真实保存图 r2 之后再运行 q110 仍为99，原数据库/WAL、旧 Pin、规则和旧请求字节保持。

这是原工具对明确有限业务见证的真实观察，不是求解器自动推断业务意图，也不认证独立期望来源。须由开发者重新设计 B 的范围分支并独立审查和测试，不能通过删除或弱化旧规则让错误候选通过。此例没有提供自动修复、自动审批或全输入证明。

可用[只读业务审查助手](../bind-business-review-guide/README.zh-CN.md) 执行真实影响检查并核对候选身份：明确独立期望、冲突或 UNKNOWN 拒绝，有限通过也仅建议审查。另有同样结构但正确限制新折扣适用范围的真实独立正例。

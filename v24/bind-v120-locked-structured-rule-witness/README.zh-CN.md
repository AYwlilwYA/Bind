# 明确独立规则的结构化最小反例建议

这不是自动批准或自动执行输入的工具。它支持一种明确、有限的结构化输入模板：一条采购订单、一条收货记录，两个非负整数重量字段作为变量，用准确三位十进制公斤编码构造 CSV bytes。其他字段由独立规则作者原样固定。不能把任意 CSV、未知字段、其他根类型或完整程序语义猜成可解约束。

## 两步

1. 固定现有纯锁库普通工程 ProgramPin、原 Gate 批准、两个明确的原整数判断叶编辑，以及独立声明的有限域、模板、规则条件和完整期望结果。工具只实际检查原/候选 source 和 independently checked IR，确认两处确切局部 load/const/compare/branch 的旧新差异。然后使用现有 SMT 求解器找每条独立规则下、原 Gate 中未出现的候选输入，逐分量求字典序最小并证明严格更小的模型 UNSAT。覆盖义只限明示局部整数约束、域和模板；不声称根程序静态可达或全 CSV 支持。预算耗尽、实际不支持的组合、独立规则在同一最小模型产生不同期待等必须 UNKNOWN。
2. 工具输出的是未批准、未执行的完整候选输入与独立期望。要验证真正的运行结果，独立作者需审核这些实际生成的具体输入，单独建立明确批准的诊断 GoalStore（不是原 Gate），再使用现有 `standard-locked-rule-coverage-gap` 做实际 source/IR、独立目标和原 Gate 检查。生成器不做这件事、不自动建立批准、不提交、不升级原 policy。

```sh
bind standard-locked-structured-rule-witness \
  --workspace workspace.json --pin pin.json \
  --request request.json --request-sha256 <确切请求摘要> \
  --rule independent-rule.json --rule-sha256 <独立规则文件摘要> \
  --output <新私有证据目录>
```

请求 schema `bind.standard-locked-structured-rule-witness-v1`：`rule_sha256` 固定规则文件；`sites` 两项分别声明 `variable`（order_grams 或 receipt_grams）和显式原叶编辑 `edit`（node_id、old_node_sha、value）。变量和真实分支之间的对应由作者明确选择，工具不会从业务名字推测。

独立规则 schema `bind.explicit-finite-structured-weight-rule-v1` 固定以下内容：root_def_id、original_policy_sha256、provenance、domain（两个非负整数 min/max）、minimization（order_grams,receipt_grams）、input_template（year/month、订单 ASCII CSV 模板和一条收货模板，weight_kg 字段唯一 placeholder，CRLF 固定、指定三位小数编码）、independent_rules（id、selected_independent_role、有限 when 比较谓词、完整 expected typed value）、expected_new_witness_claim（独立有限规则声明说明）。规则作者需先独立给定这些，而不是从候选输出生成期待。

输出每个建议的确切 args/hash、完整独立期望、明确局部 checked 分支 identity、SMT 模型、严格更小 UNSAT 证据、原 Gate 输入是否已存在，以及 NOT_APPROVED_NOT_EXECUTED。原 Gate 不在生成阶段运行；真正执行、根路径验证、原 Gate 状态和是否补充新批准是后续明确不同的步骤。

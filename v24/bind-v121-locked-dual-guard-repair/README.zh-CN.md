# 已独立批准的两个局部分支目标驱动双阈值诊断修复

仅支持已有固定 checked IR schema5 的普通纯同步锁库工程。程序、原 Gate 批准、独立目标均固定。工具不添加语言规则、不自动批准或提交。

输入是明确的两个不同 owned 函数内、原存在的整数比较常量叶节点，以及显式的错误草案值。两个分支必须由一个直接同步 callee 返回的已检查 Sum Ok i64 payload，经同一成功 match arm 绑定到局部槽后立即 load/const/compare/jump。实际源/独立 IR 的完整调用生命周期中，要见到相同父 activation、确切子调用来源、完整 scalar return、确定的紧邻 match/branch 事件，并核对检查后的槽和指令。match事件本身不含 payload 时，不伪造它。没有明确实际输入证据或完整事件流时，不推测。

独立目标是另行明确批准的纯只读诊断具体输入（不是原 Gate 输入），含完整 typed 最终返回和明确两个分支目标。每个输入每处所选分支至多一个明确期望 occurrence。额外实际下游分支不冒充已批准 occurrence。根据原/错误草案实际同位置、同 callee 输入及同 scalar operand 的证据，建立必要局部阈值约束；只在显式给定的完整整数阈值区间内求唯一解。必须 SAT 且排除其他值对 UNSAT，两个明确错误锚点均存在。预测先冻结，之后实际检查/运行修复候选，全部独立目标及原完整 Gate 都通过才报告诊断候选。证据不足、多解或预算不足时 UNKNOWN，不凭模型猜测。若正确候选正是当前已接受源码，建议丢弃坏草案而不是产生无意义提交。

```sh
bind standard-locked-dual-guard-repair \
  --workspace workspace.json --pin pin.json \
  --request request.json --request-sha256 <确切请求摘要> \
  --output <新私有证据目录>
```

请求 schema `bind.standard-locked-dual-guard-repair-v1`：
- `diagnostic_scope = explicit-independent-pure-read-only-diagnostic-not-gate`，原 Gate 与只读诊断目录仍独立；
- `original_policy_sha256` 固定原批准；
- `sites` 两个明确叶编辑（node_id、old_node_sha、value），表示错误草案而非待推测正确值；
- `family` 明确同一有符号 i64 区间 min/max，用于两个独立阈值；
- `typed_goals`、`branch_goals` 沿用完整独立 GoalStore concrete case 格式 id/store/revision/approved_sha256/args，必须同一有限 omitted-input 目录。`--max-queries` 1 或2；单次预算不足时不冒充唯一性。

完整范围唯一性仅指这两个可修改常量和本次独立必要观察约束，不是全程序所有可能修复的唯一性。原 25 项 Gate 与新增独立目标是不同证据。坏草案的原 Gate 在本工具内不重复执行（可另用覆盖缺口工具验证）；真正的修复候选必须实际验证原 Gate。不产生可提交的多叶 preview token，不运行 native，不自动增加 policy 或生产批准。实际 transport 使用旧核心和等价独立检查，避免重复临时保存全 translate stdout；有 64 MiB 临时空间保守停止边界。

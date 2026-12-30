# 独立目标驱动的相邻调用顺序修复

两个调用的最终值和业务结果都正确，执行顺序也可能错。普通图编辑中，独立目标明确两个输入观察次序时，可以验证一个有限修复族：保留当前顺序，或交换原相邻两个绑定调用。两个绑定的值都须实际被后续图引用；工具不能随便删除其中一个调用。

使用已有普通 GraphMove 工程，仅支持实际现有 schema1 纯同步 i64 根、单个原批准调用输入观察通道；函数、调用和参数均以稳定身份核对。工具从独立选择器与当前源定位唯一两个相邻绑定，原 graph-move planner 检查真实词法引用和稳定节点、独立 checked IR 检查原调用边。请求 schema `bind.standard-graph-order-goal-repair-v1`，字段为原 policy SHA、独立批准 GoalStore 引用、1–4 个原 case ID 和 `candidate_family: retain-or-swap-unique-adjacent-required-bind-calls-v1`。在原目标已单独明确审批后运行：

```sh
bind standard-graph-order-goal-repair --workspace WORKSPACE --pin PIN \
  --request REQUEST --request-sha256 REQUEST_SHA256 --output OUTPUT
```

每个候选真实源和独立 IR 执行，核对完整事件流及稳定调用位置，独立观察目标明确区分顺序且唯一候选通过原完整业务门禁后才输出隔离修复建议。不自动改程序/目标或批准；仍需正常重新预览、批准、原 Gate/CAS。

独立合成测试从先前 Python range 两个边界函数的兼容性示例衍生，并非原中型项目已支持跨根图移动。独立测试规则来自 Python 参数从左到右求值，结果计数 max(0,b-a)。刻意颠倒两条绑定的隔离原项目数值 Gate4 通过；其中3个不同参数输入的流程目标实际冲突，4个最终值均正确。正确交换后4个独立流程目标和原完整4项 Gate 实际通过。相同参数的单独案例无法从值区分两个调用，两个候选均显示 MATCH，但选择状态 UNKNOWN，不提案；缺独立目标、预算不足或轨迹截断也不提案。没有全局等价、任意调用顺序、跨作用域重排、有副作用调用或动态调用支持承诺。

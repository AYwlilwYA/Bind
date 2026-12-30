# 锁库工程：有限草案自动纠错

这一命令扩展独立目标流程检查，而不是改 Bind 语言规则、编译器、依赖锁、用户审批或已接受工程。只纠正一个明确的、尚未发布的错误应用参数草案。确认原工程版本和真正独立批准的有限具体输入/调用顺序、标量输入序列；必须真实检查原始业务 Gate。

`bind standard-locked-workflow-goal-repair --workspace <workspace.json> --pin <program.json> --request <request.json> --request-sha256 <原文件SHA> --output <新私有目录>`

请求复用 V112 中已独立批准的 GoalStore 精确版本/输入：
```
{"schema":"bind.standard-locked-workflow-goal-repair-v1","goals":[...],
 "rejected_draft":{"op":"standard_replace_leaf_v1","node_id":"<真实NodeID>",
 "old_node_sha":"<原叶SHA>","value":{"op":"const","value":3}},
 "allowed_replacements":[{"op":"const","value":1},{"op":"const","value":2}]}
```

显式选择候选才允许验证，不凭代码自动猜业务目标。当前仅普通锁库同步工程、单个旧整数标量参数叶、最多四个不同候选；候选可为整数常量或两个显式整数常量组成的 add/sub（语义及溢出由原 checked core 判定，不在工具中另造执行器）。原程序与错草案、每个候选从同一原接受快照独立真实计划和执行，比较源执行与独立 IR 完整的实际流程事件，稳定参数 NodeID/消费 PortID、全体旧身份/库锁及原 Gate 约束。新纯计算子节点只能在目标参数下面新分配，旧身份不变。

只有明确原接受状态匹配、错草案实际目标冲突且原 Gate 拒绝、至少一个精确稳定参数冲突恢复、所有候选已明确验证/拒绝且仅一个成功才输出唯一纠错建议。若修正结果与原已接受源码完全相同，行动标明 DISCARD_BAD_DRAFT_RESTORE_ACCEPTED，即丢弃草案、不需要新提交。否则只生成可人工复核的新草案。任何多解、截断、未知、没覆盖的目标、错审批均拒绝作唯一选择。观察顺序不等于数据依赖，不证明全输入或原生运行，不会修改独立批准、不自动发布。

真实既有月度收货工程（39 个链接定义、6 锁库、原25 Gate）历史错误 N7483 scale2→3。合成独立所有者明确审批的两种实际输入要求重量/价格依次按3、2解析后乘法按2；无效价格不乘。候选1、3实际冲突且旧Gate拒绝；候选2实际恢复稳定参数/消费port:50和全部原Gate。另明确允许表达式 add(1,1) 时，等价候选若同样实际通过，应显示歧义而不是擅自偏好。该要求为独立合成测试目标，不是从源自动批准，也不是生产用户审批。

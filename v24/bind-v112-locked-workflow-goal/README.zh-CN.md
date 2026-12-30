# 已锁依赖工程：独立目标流程检查（只读）

不改语言、编译器核心、库锁、原工程验收规则，也不生成业务目标。输入是已经独立批准的 GoalStore 精确版本和哈希，以及工程已接受 ProgramPin。开发者可选择一组明确的同步函数调用参数及执行先后要求，检查真实源执行及独立 checked IR 执行。现有 `standard-locked-typed-goal-review` 继续负责最终结构化 Result。

使用 `bind standard-locked-workflow-goal-review --workspace <workspace.json> --pin <program.json> --request <request.json> --request-sha256 <原文件SHA256> --output <新私有证据目录>`。请求结构 `{"schema":"bind.standard-locked-workflow-goal-review-v1","goals":[{"id":"case-id","store":"<独立GoalStore路径>","revision":1,"approved_sha256":"<已批准对象SHA256>","args":{...}}],"draft":null}`。可选 draft 只接受应用自己一个既有明确 `standard_replace_leaf_v1`，从不直接发布。所有目标必须完整提供其已批准的具体输入且属于原工程 Gate。现有独立 GoalStore `--leaf-profile` 定义 `activation_input` 选择器、无 value_path 的标量端口、one 或 sequence 闭合通道、明确每次的期望标量和 `observed_order` 关系。不要从待测程序推导并自动批准目标。

输出能看到实际调用节点、稳定参数 NodeID、真实消费 PortID、独立 checked 调用位置、实际开始和返回序号，同一直接调用者的前一次返回是否先于后一次开始。顺序与参数值分别对齐。完整同步调用事件才能证明有限输入没有某次调用；事件截断、目标定位丢失、参数不可见、非支持范围等保持 UNKNOWN 或明确拒绝。只支持当前精确普通锁库项目，无动态调用、泛型、并发、外部状态、未知型或跨作用域。不是数学数据因果、全输入、原生执行或自动审批证明。

已测：既有月度收货工程六个锁定依赖、39 个实际链接定义、25 原独立 Gate。合成独立所有者明确要求重量/价格依次按 scale3、scale2 解析后以 scale2 计算；价格格式错误不得调用乘法。该顺序是明确的另立合成要求，非原 Python 数值对照自动批准。成功、价格错误两个原输入完整真实事件 1951/1179。实际历史维护叶 N7483 改 scale2→3 的隔离草案定位本地 N7483/调用 N7486/锁库消费 port:50，数值业务 Gate 仍一票否决。不存在自动发布。旧程序/库锁及目标不改。

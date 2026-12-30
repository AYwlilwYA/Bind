# 本地闭包高阶工程：实际动态调用观察与独立目标对照

同一现有 Bind 0.1 已接受对象，使用其现有 exact local-closed-data engine 与独立批准 policy。不是新的语言规则、运行授权、或从程序推测业务目标。仅选择已有独立批准的确切 root、最多三个 case。固定解释核心、原15M fuel和65536 heap对象预算、无宿主与调度授权。实际重新核对原 checked source/IR/有限闭包证明，独立执行 source 与 checked IR，对照完整类型化结果和实际保留轨迹。

    bind standard-local-closed-observed-flow --workspace workspace.json --pin pin.json --request selected.json --request-sha256 <请求文件SHA256> --output evidence

请求示例（原独立已批准 policy 摘要、准确 DefID 与已有 case ID 由宿主提供）：

    {"schema":"bind.standard-local-closed-observed-flow-v1","original_policy_sha256":"<原批准摘要>","entry":"Example.InvoiceReport@1::main","case_ids":["empty","one","mixed"]}

实际 activation 的 callsite.kind=invoke、PC/path 和 callee identity 与独立 checked IR 对照，证明实际选中的目标；有限静态目标集合只是核验边界，不能当成实际运行结果。每次 invoker 的稳定 NodeID、实际目标函数 PortID、输入边求值次序及能保留的实际投影可以查询，闭包接口 PortID 是既有 exact callable analysis 推导的接口身份，非新存储权威。

静态 closure 声明、捕获端口与 alias 规则来自原 checked proof；不推断已构造的是哪个运行闭包，也不将 root 参数值冒充实际捕获值。当前 trace 对 alias 标注 alias_not_read_for_trace，并仅给部分不透明 ref inspection 值，不能把这些连接到运行 invoke 的对象身份。相应对象对应和 alias 捕获实际值明确 UNKNOWN。完整控制轨迹与独立完整输出的 MATCH 是不同事实；原独立 policy 不含期望控制路径，目标路径始终 UNKNOWN_NOT_INDEPENDENTLY_APPROVED。

--trace-limit 1 等截断仍可比独立完整返回，但实际控制流 UNKNOWN，不画出猜测路径。图的实际动态调用列表来自按 seq 的完整实际 activation，静态捕获和原批准结果是独立展示部分，不暗示任意数据因果。未选 case 不重新验证，原门禁收据不是本次全量门禁运行。所有操作本地、读只、无新DB、原生编译、提交、审批或发布。

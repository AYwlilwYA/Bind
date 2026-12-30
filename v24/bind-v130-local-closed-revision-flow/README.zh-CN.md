# 已接受工程改前改后：实际动态流程和新增节点验证

现有唯一 Bind 0.1 local closed editor 精确工程，不新建 Store、不迁移原批准。宿主明确给出同一 Store 的历史相邻 ProgramPin 与当前已接受 ProgramPin，原独立 policy 摘要与最多三个已批准 root case ID。

    bind standard-local-closed-revision-flow --workspace workspace.json --pin current-pin.json --before-pin historical-pin.json --request selected.json --request-sha256 <原始请求文件SHA256> --output evidence

请求格式：

    {"schema":"bind.standard-local-closed-revision-flow-v1","original_policy_sha256":"<原独立批准摘要>","entry":"Example.InvoiceReport@1::main","case_ids":["empty","one","mixed"]}

仅支持这类可精确验证的局部增量：保持其他所有 source/registry、锁、接口和闭包证明一致，稳定标量 ref 节点改为浅层 ref ± i64 literal，实际新增两子节点；独立 checked owner 必须严格直线（无控制转移或调用、只有末尾正常 end），原 load 替换为明确的 load/const/prim 三条连续已检指令。不能证明全差异和指令形状即拒绝，不声称任意编辑支持。

重新独立准备每个接受版本实际 source/checked IR，按已批准输入实际运行 source/IR 并验证各自完整结果；原历史门禁收据不是本次全量门禁重跑。对照实际稳定 NodeID、实际动态目标、PortID、调用关系和真实分支。在当前运行前冻结条件步数预测：若实际路径不变，每次该函数的正常激活增加两条 checked 指令，按独立实际旧版激活数算预测差；随后以当前实际结果和实际路径核对。新增节点的结构执行见证要求实际完整 activation→return 轨迹、无内嵌事件、实际末尾 PC 和准确步差覆盖直线 checked code。不是原始逐指令轨迹；截断或无法证明时 UNKNOWN，未发生目标函数激活时 NOT_OBSERVED。

人类图展示原独立完整结果、同一稳定节点与新子节点、两版实际路径、条件预测和实际差；机器 JSON 保留具体实际序号和稳定对象。未批准目标控制路径 UNKNOWN；不透明运行闭包对象→invoke、未读 alias 捕获值 UNKNOWN。只核实际选中原案例，不声明全域等价、不提交或发布。原 V129 旧读只命令保持原范围。

兼容范围补充：同一叶节点改前改后验证也可在 exact closed-capture-signature editor 已接受工程使用，原 scalar editor 路径保持。签名编辑本身并不在本工具的局部叶表达式变更覆盖范围内；不能将签名版的历史 Pin 冒充当前，实际 r2→r3 签名变化会拒绝。

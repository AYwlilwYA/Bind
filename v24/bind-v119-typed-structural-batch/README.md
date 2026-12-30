# 同一程序图的多处类型约束编辑草案

Bind 的底层标准没有变化。AI 如果需要同时修改多个节点，不必展平并重写整个源图；可用已经确定稳定 ID 的节点引用、语句位置和当前 Pin 来构造精确的编辑草案。

现有命令：

    bind preview-typed-structural-batch --workspace <现有工程定位> --pin <精确当前Pin> --request-file <有版本的编辑请求> --output <新的草案文件>

原请求 schema bind-typed-structural-batch-request-v1 仍按原规则验证。v2 请求的明确 schema 是 bind-typed-structural-batch-request-v2，包含原完整 program Pin 和 edits 列表。每项引用或语句变更使用实际查询出的稳定 NodeID/BlockID/PortID、旧节点/块摘要及准确表达式。不应猜身份或任意构造摘要。v2 可分别插入纯类型条件返回语句、替换已有同型引用，或组合使用；一次有界最多16项。这是精确草案，不是已接受业务修改。

例如从某个函数返回 a 改为 b，同时在 a < 0 的情况下提前返回 b+1。这两项在同一原 Pin 上一起预览，原 checker 检查全部候选源图与稳定身份，实际独立 IR 由原 checker/translate 生成。原独立规则、已接受程序、旧节点和原历史未被自动替换。

真实独立 signed-i32 测试中，reference-only、guard-only 和 mixed 三种各运行三项，9 个实际解释/独立 IR 结果与预先独立数学预期完全一致；旧 v1 可接受 mixed 和等价 v2 产生相同候选源图、身份表与 IR。15 个错误请求被实际拒绝，原已接受测试工程未改变。错误宽度/符号、外部引用、未知调用、重复/过量编辑、零或动态除数、过期节点/Pin 等不会产生可接受草案。原 v1 对纯操作的拒绝保持。

当前范围仅为 detached 草案与原独立检查，不意味着已接受新业务版本，不是任意结构、动态调用或一般浮点语义。后续实际提交必须在原授权的业务门禁范围，经过原完整 Gate/CAS；未经真实结果不要认为代码已更新。

# 从一个实际 Bind 0.1 ProgramPin 阅读程序（不需要读 JSON）

这是当前普通 direct PortID 项目的只读结构文本视图。程序的权威仍是原 Project 对象、原 ProgramPin、原独立 Gate；这里既不生成第二份源码，也不把它当作 Python/可执行文本。将来要修改仍用既有图编辑、明确小提交及原业务检查。

在已批准的本地工作区里，用原 pin 文件：
    
    bind text view --workspace workspace.json --pin project.pin

默认显示自家定义目录；明确列出定义 DefID、参数名称、稳定 PortID 和类型；已锁定库函数不全部展开。选中一个函数：

    bind text view --workspace workspace.json --pin project.pin --definition Example.MonthlyReceiving@1::read_row

展示 if/while/match、返回值、数据结构、调用和真实原有序参数连接。签名按显示顺序，调用按原语义图保存的有序边；不把两种顺序混淆成 ABI 或运行路径。每条语句和块的原 NodeID/BlockID 在注释上，复杂重复类型集中成派生 T1/T2 等别名（不是可以另行编辑的类型声明）。--show-map 附原节点稳定身份/位置/指纹、精确调用站点、每个 PortID 的原显示名和 ABI 名以及确切类型指纹。

只阅读一个已存在稳定节点：

    bind text view --workspace workspace.json --pin project.pin --node-id N7483

这里 N7483 是实际月度收货样例的金额精度表达式，属于其专有真实 ProgramPin；其它项目或修订的 NodeID 必须从相应的视图选择，不能复用这个值猜身份。若需要更严格的同版节点校验，传相应完整 --expected-node-sha。输出预算默认65,536 bytes，明确允许1,024–1,048,576 bytes；超预算不截断伪造完整视图，请选择较小节点或提高明确上限。使用 --output 只能新建只读视图文件，不覆盖已有文件或源码。

当前范围：实际已接受、普通无名义role的 direct-static-v1 PortID 源（named-callable-compat-v1 或当前 direct-declared-callable-v1 编码中的已支持静态操作），所显示的操作来自真实已验证图。未知操作明确拒绝，不承诺所有动态/role/host图文本投影。本实现使用原 Workspace.read 做原 accepted snapshot 验证，响应有界但并非无全量源读取/全量验证成本的稀疏缓存。不执行任何代码作为文本内容、不允许标准项目 text preview/commit/roundtrip 将派生文本当权威。原旧 flat schema1 的 text view/roundtrip 流程保持原样。

原 V106 月度入库应用实证：同一旧 Pin 的旧 text view 拒绝，现在 read_row 原结构81,165 canonical bytes 投影为6,309 bytes、所有39可达定义都可查看，3,815个真实节点/块、59个静态调用站点和122条原有序调用边逐项核对。原业务的程序运行和 DB/Pin/policy 均未因阅读变更。

# IPv4地址与子网库存预览
Bind.Net.IPv4@1 是纯值库：parse 解析严格点分十进制IPv4地址，format 格式化有效整数地址，parse_network 将带前缀的规范网络转换成半开数值范围 [start,end)。例如 192.0.2.0/24 的范围起点3221225984、终点3221226240。支持 /0 至 /32；拒绝主机位、前导零、空白、非ASCII或歧义语法，返回明确错误种类与从零起算的UTF-8字节位置。输入最多18字节；没有IPv6、DNS、扫描、路由、防火墙操作或网络权限。
Example.SubnetInventory@1::preview 使用该库和现有 Bind.Interval.I64@1 / Bind.Ordered.I64@1 对两段调用者提供的网络地址库存做纯重叠预览，空结果代表不重叠，不代表实际地址可用。完全不改变原配置或申请权限。先查看 examples/policy.draft.json 的独立合成预期，它不是用户批准。
在实际包含此精确目录项且经过合并验证的安装中，使用普通 bind project library find/inspect/plan 查询 Bind.Net.IPv4@1；project library prepare --package examples/Example.SubnetInventory@1.json --entry preview --directory NEW --args-file examples/args.json 仅用于显式预览：实际锁定、检查并运行所给参数，写入全新分离目录；不为发现而执行，不产生业务批准。只有独立审核并明确批准对应合成规则摘要后方可创建自己的测试工作区。
此前V149原始三个库入口已通过静态检查、翻译及独立IR，后续41个定义范围内输入的source/IR双路径82次实际执行经独立复核匹配预期（14成功、27类型化错误）；示例静态检查通过。首轮测试器误漏整数端口元数据的失败记录保留。此目录候选尚未验证V150合并安装、业务Gate或原生；不作完整网络标准或生产授权结论。

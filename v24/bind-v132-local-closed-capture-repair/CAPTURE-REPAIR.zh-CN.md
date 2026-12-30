# 已有高阶闭包签名草案：独立业务规则有限纠错
在当前已验收、无捕获退役历史的明确闭包签名编辑工作区中，提供
原有待审批签名草案、原独立已批准 policy SHA、明确原 case 目录
和有限 i64 捕获常量候选。不提供“正确值”。使用
`bind standard-local-closed-capture-repair --workspace WORKSPACE --pin PIN
--request REQUEST --request-sha256 SHA --output NEW_DIR`。
请求 schema: bind.standard-local-closed-capture-repair-v1；
字段 original_policy_sha256、entry、seed_case_id、catalog_case_ids、
bad_request（原 standard_signature_add_v1 完整草案）、
allowed_capture_values（1–8 个互异 i64，含原错误值）。
默认 trace 上限16384、额外见证最多4、输入行最多32，都是有界。
原 planner 核对当前草案、真实单独新增捕获的稳定 PortID/NodeID、
原完整求值顺序及独立 checked IR；不修改原编译器或业务审批。
自动从独立输入目录选择原 seed 与最少额外见证，先冻结预测再运行。
每个候选与错误草案仅差一个已核证源码 literal，实际运行 source 与
independent IR，核对完整 route、实际目标与独立预期输出。被捕获槽
的真实运行值及闭包对象身份未被当前运行器记录，不从源码猜运行值。
仅当明确候选家族内唯一匹配、真实局部冲突且完整原独立 Gate 复验
通过，返回修复草案。候选范围外无保证。缺证据、只测试空集合、
轨迹截断、多个匹配者都不建议任意值；不自动批准、提交或者发布。
若采用草案，仍须正常原 preview、授权、Gate/CAS。

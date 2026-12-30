# 有限局部条件向量修复：1–4 个稳定 guard

命令 `bind standard-locked-local-guard-repair --workspace WORKSPACE --pin PIN --request REQUEST --request-sha256 RAW --output NEW`。
请求 schema `bind.standard-locked-local-guard-repair-v1`，字段仅为原明确
纯只读诊断 diagnostic_scope、original_policy_sha256、typed_goals、
branch_goals、family（i64 min/max）。不输入历史正确代码、旧版本、
坏草案、待编辑身份或正确阈值。

在当前已接受错误的普通锁定工程上，独立批准目标选择 1–4 个不同的稳定分支，
实际定位至简单局部 i64 比较第二个常量。沿用原已验证的纯同步
直接子函数返回→match绑定→局部读取→比较→分支规则。
当前真实 source 和独立 checked IR 均执行；仅完整准确的实际操作数和
独立批准期望布尔值构成必要约束。额外发生的未期望分支作为冲突证据，
不凭空添加期望操作数或值。

统一求解器按实际站数建立一个整数向量，最多两次 SMT：首个模型、
排除任意其他向量。不同解、无解、预算不足、未观察到精确操作数、截断等
均不会提出候选。只有每个目标站存在独立可验证的现行冲突，且完整 typed
目标冲突，才进入唯一局部候选验证。预测先冻结，原稳定叶替换保持锁、
源图及 PortID；候选再经完整真实 source/IR、独立目标、原 Gate 验证，
才给只读草案。不自动批准、提交或发行，不生成可直接提交的 preview token。

真实验证范围：一个错误 guard 的新独立 Store 已通过旧25项门禁，但独立
新目标失败；唯一修复后旧25和新目标通过。原双错误 guard 独立已接受 Store
也用此统一入口实际复验，旧双站入口仍保留。3、4站目前只有向量求解器
单元检查，不声称完整业务运行实证。局部唯一只对实际观察操作数和显式域，
不等于所有可能程序改法的全局唯一；动态/复杂分支不猜测。

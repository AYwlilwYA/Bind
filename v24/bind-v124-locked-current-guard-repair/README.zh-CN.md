# 当前版本已接受但业务错误：从独立目标自动定位修复

`bind standard-locked-current-guard-repair --workspace WORKSPACE --pin PIN --request REQUEST --request-sha256 RAW --output NEW`

请求 schema `bind.standard-locked-current-guard-repair-v1`，字段只有
diagnostic_scope（原明确独立纯只读诊断）、original_policy_sha256、
typed_goals、branch_goals、family（min/max 两个 i64）。不输入历史正确
代码、旧版本、坏草案、需要编辑的节点或答案阈值。

适用于旧测试能够接受已经出错的当前普通锁定项目，又有明确独立批准的
新诊断目标。工具从当前接受对象及已批准分支 selectors 唯一定位两处
局部 i64 比较的常量和稳定节点；使用原闭合纯同步 checked IR、同一 activation
的真实子函数返回和 match binder 读取证据，核对当前实际 source/IR 分支与完整
typed 最终值。预期没有发生的分支如果额外发生，记录冲突，不凭这条额外事件
虚构一个期望值或必要约束。

只从当前真实操作数与独立批准期望布尔值，提出受限局部阈值约束。
在执行候选之前冻结预测和求解，另一个可行模型或预算不足均不产生建议。
确定的候选须由原稳定节点精确替换、实际 source/IR 和整个独立目标验证、
原业务 Gate 重新测试成功，才建议用户查看。无自动提交、批准或预览 token。

范围是两个已独立选择的不同 owned 定义中的简单直接比较，且其操作数具有
现有严格可验证的直接纯子函数返回→match绑定→正常局部读取形状。唯一性
只相对于已观察操作数及显式有限 i64 区间，不是任意程序改法的全局唯一；
候选改变路径或操作数的情况必须另由实际完整运行核验。动态/复杂形状、
断开的实际证据、错误批准、未给完整独立目录均不会被当成可修复结论。

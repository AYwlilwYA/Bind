# 从实际错误草案与已批准目标自动定位两处条件修复

此外围开发工具使用同一 Bind 0.1 普通锁定项目、原 ProgramPin、
稳定 NodeID、独立 GoalStore 和原小提交门禁。不新增语言原语或新的程序权威。

命令：`bind standard-locked-auto-dual-guard --workspace WORKSPACE --pin PIN --request REQUEST --request-sha256 RAW --draft DRAFT --draft-sha256 RAW --output NEW`。
REQUEST 只有 schema=`bind.standard-locked-auto-dual-guard-v1`、diagnostic_scope
（同原明确独立纯只读诊断）、original_policy_sha256、typed_goals、
branch_goals、family（min/max 两个 i64）。**没有 sites、编辑节点、
旧/新阈值字段。** DRAFT 是调用者已存在的完整错误程序对象，原始文件单独固定
SHA，不是从目标自动产生坏代码。

1. 实际核查独立批准的精确输入与 branch selectors、当前程序及原规则。
2. 通过已批准分支语句和当前稳定索引唯一找到普通比较语句及第二个
   i64 常量，取供给草案实际值，原独立 leaf transform 和完整源码等价
   核证只存在这个重复双阈值变化。先保存定位证据，明确此时还没有运行证明。
3. 复用原 `standard-locked-dual-guard-repair` 的真实源执行、
   独立 checked IR、同一 activation 的子函数返回/匹配绑定/分支实际证据、
   局部 SMT 两次（含其他解排除）、原 Gate 和独立目标实际复验。
   仅在实际冲突和唯一候选均成立时提出草案。候选不发表，无预览 token，
   不自动批准任何目标或更改原门禁。
4. 额外源码差异、不唯一的位置、无唯一解、未支持的 checked 形状、
   截断或缺失实际证据均不能产生建议；批准/Pin 不一致明确拒绝。
   保持原 exact 的弱目标及其他解证据。

范围：**两个独立目标已明确选择的、同型简单局部比较、同原值/同错值的双常量变化**。
不是仅根据最终结果猜测任意业务目标；不证明所有潜在路径、不修复动态调用或
任意跨模块数据流，不支持用户未批准的目标，也不声称 native 实证。
完整草案文件上限 2MiB。实际工作耗时仍以原完整门禁和实际双通道验证为主。

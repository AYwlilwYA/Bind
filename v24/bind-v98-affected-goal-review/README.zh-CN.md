# 共享函数小提交后，仅复测受影响入口的独立目标（V98）

这是 Bind 0.1 外围开发工具，不新增语言 primitive/type/profile，也不会生成或批准用户目标。先用既有认证索引比较两个相邻已接受 ProgramPin；自动挑出需要重验/未知的原批准入口。每个入口用用户指定的独立 GoalStore 最新获准版本与已确认 SHA；目标的具体输入从原项目独立 policy 按输入哈希准确对应。没有匹配的输入、无目标、路径漂移、截断证据、尚未支持的目标，不可算作 MATCH。

示例命令（目录及 SHA 从已有工作台或 `bind goal view --store ... --head` 取得；不手写每个 case 的 JSON）：

    bind standard-affected-goal-review \
      --workspace project.json --base-pin before.json --pin after.json \
      --index-cache ./private-index --output ./goal-review \
      --goal 'Package@1::rootA' rootA-goal.sqlite 1 APPROVED_SHA_A \
      --goal 'Package@1::rootB' rootB-goal.sqlite 1 APPROVED_SHA_B

如果另有明确允许的**现有文字常量**修复家族，可追加：

    --repair-node N10978 --candidate-text metadata --candidate-text imports

没有显式候选就没有修复计划。不自动猜。仅在原受影响根已完整观察到冲突且有限候选恰一项全部通过时，产生 `UNIQUE_EXPLICIT_DRAFT`；每一候选调用原 Profile 的 plan/validate 检查，全部旧独立 Gate 执行；未选根的 checked IR 必须保持原样，否则 UNKNOWN。不会提交、不会给编辑权限，不改变原 GoalStore 或审批，不声称无静态路径的目标通过。结果 `review.json` 含根、原输入 hash、真实事件/稳定 NodeID、独立期望/实际分支、候选 Gate/目标结果，供现有工作台接入。

支持边界：精确普通 role-free multi-entry-edit、固定纯 schema1/5 现有解释核心、独立 branch leaf（无额外关系谓词），同一 Store 相邻 accepted Pin，原 GoalStore 最新批准版本，最多8根/16独立输入/4文字候选；无独立输入hash对应、unsupported goal、trace截断、位置漂移为UNKNOWN或明示原scope拒绝。不是任意 typed-match/并发/外部状态目标或通用语义修复，不是全域覆盖证明，不声称 native。旧 V87 typed/call-flow/目标工作台不改。

认证暖影响定位本身15 records、181387B、0 source/0 semantic scan；后续真实目标复测**需要**读原权威与运行已选根，不能误把整项工作宣传为零源码。

V97/V66原母118定义保留不变的隔离三scalar root桥真实试验：121 definitions, 6 packages, original 6 case Gate. 真实两个共享checker入口独立目标 CONFLICT（程序结果同为true），Linker NOT_REVALIDATED。metadata明确候选保留冲突，imports明确候选恢复同一完整原源码SHA，原6 Gate全过，两个已选根全部5独立目标case实际source/IR MATCH。候选只读，原r2 DB、两个独立synthetic GoalStore、Policy和ProgramPin全部字节保持。错误批准SHA E_PIN；trace_limit=1两个入口UNKNOWN，不出候选。不是正式母编译器 any root 支持，非用户真实新批准。

集成：新增 `standard_affected_goal_review.py` 和 active bind两小注册/调度hunks。原V66真实module-helper调用已验；最终物理bind发布后需使用该版本确切认证索引重新build（CLI pin变化），不可绕过原HMAC版本校验。

缺独立目标负控：仅指定 Compiler 已批准目标，Compiler 真实CONFLICT、Front明确UNKNOWN（未提供独立目标）、Linker仍NOT_REVALIDATED，不能给出修复草案。

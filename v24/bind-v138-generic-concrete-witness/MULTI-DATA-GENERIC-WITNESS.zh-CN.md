# 具体多入口工程：泛型调用与完整根有限控制预测
只读已有权威的精确当前 accepted ProgramPin，选择 1–3 个原独立已批准具体案例 ID（可先用 standard-goal-diagnose catalog 查实际案例，无需手填业务输入/节点/类型）。
    bind standard-multi-data-generic-witness --workspace WORKSPACE --pin PIN --case ORIGINAL_CASE_ID --output NEW_DIR
可重复 --case；--max-static-steps 1..20000、--trace-limit 1..16384。原有自动局部覆盖入口不变。
精确运行独立 checker proof helper，不接受外部声明的类型见证；每根自己的原 checked transport/IR identity 与原 Gate receipt 校验，按真实 caller DefID/index/PC/path/ordered PortID 把 checker 已证 lexical term 解析到当前分析 frame 的闭合类型。复用旧具体值、primitive 和检查规则；仅新增 bounded 严格具体 List slice [lo,hi)，0≤lo≤hi≤len，不猜动态/Any/文本或未支持 primitive。静态模型不改执行IR。
实际原三根2/2/2个完整正证：普通 caller→泛型 sort 的完整 Record 类型，sort→check_rows 的 lexical T→T。两站在不同根的实际 index 可能不同；不能交换任一 checked IR 的静态证明。
两选定原案例事前冻结完整根有限预测，再实际 source/独立IR控制/调用顺序、稳定节点、返回、步数和原独立完整结果一致。一个实际路径经过4个预先预测的泛型激活和1个预测的空List slice（861步/113事件），另一个错误出口不经过泛型（100步/20事件）；运行时具体泛型绑定及slice operand没有被实际trace观测，保持UNKNOWN。原33门禁未全重跑，31其它案例未重新验证。独立预期控制路径未批准，UNKNOWN；没有全域可达性证明。
独立 List slice 边界另有20个实际原core source/IR对照：标量和Record元素两种 List，12个有效和8个严格E_BOUNDS；模型对无正常结果的索引保持UNKNOWN。缺正证/预算不足不实际运行该选定案例；截断trace即使最终结果MATCH也不能声称完整控制路径。错原Pin/不存在的原案例拒，无编辑、无批准、无自动提交。

# 独立 checked IR 泛型调用静态证明投影

这是一项分析前置，不是新编译器，不新增语言规则，不改变 checked wire、旧 checker、VM、native 或 Project 权威。链接 V37 原独立最终 CFG verifier 对象以及原 JSON/identity/digest 对象，不链接 frontend、emitter、linker 或 VM。仅调用原 load_checked_ir_v5() 再读取其内部 positive type_bindings；调用者不能注入 type_args。

在精确历史对象和头文件可用且摘要吻合时构建：
    python build.py INCLUDE_DIR EXACT_V37_LOADER_OBJECT EXACT_V33_SHARED_DIR NEW_BUILD_DIR

使用真实原工具 translate 并独立 check-ir 得到 canonical schema5 IR 和 raw/canonical SHA，再调用新只读 helper：
    checked-generic-proof CHECKED-IR.json EXPECTED_RAW_AND_CANONICAL_SHA256

只允许纯、同步、无 imports/constraints/atomic 的 schema5。要求输入原始字节与 canonical identity 均等于同一既定 SHA；不从 ProgramPin/业务批准生成它。上层仍须使用原 checked transport receipt 与 ProgramPin 按原规则绑定。
输出每条完整正证的 caller DefID/index、PC、source path、target DefID/index、实际有序 dense edge index/PortID、caller lexical type params、checker_positive_lexical_seeds。它不是运行观察到的泛型类型：例如 T→T 必须以后从准确 caller frame 的已证明 T 实例解析。仅接受旧 checker 已推导的完整单位/Bool/i64/Text/List/Map/Record/Sum/lexical term 子集。未支持的其它正证类型、Any、dead/unproved、不完整 seed 不导出正证，只计 UNKNOWN；不把存在于 wire 的调用站点当可达。资源上界：input 2MiB、output 1MiB、generic sites 4096，另有原 checker 自身边界。强制每个完整的 seed 与 caller lexical scope、目标参数集合吻合。
真实最小原 core translate/check-ir 三例：7完整正证（两个包同名不同DefID、一个内部泛型调用站点 lexical T→T 与两个外层具体 i64/text、空List和空Map的确切类型见证、明确端口顺序）；Any 和 dead site 都没有导出该正证。注入 type_args、错序异型端口、重复端口、错误旧Pin、非canonical wire 拒。两个同型端口交换是新的合法 IR identity，不能猜其业务意图：旧Pin拒，新Pin如 checker 同意则准确投影其新顺序。真实通过旧 checker 的 effect scope 仍被 helper 拒绝。
以上不执行该程序，不授予业务批准，不声称已有实际泛型分支预测/覆盖或任何新的运行/原生能力。下一步只有在 per-Pin/IR 已认证、实际完整 seed、caller lexical substitution 和旧 static model primitives 均支持时，才可作有限预测并用实际 source/IR 轨迹独立核证；否则 UNKNOWN。

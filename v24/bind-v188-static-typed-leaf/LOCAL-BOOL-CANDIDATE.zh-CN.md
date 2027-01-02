# G11：真实 GCC 本地 _Bool 语义桥研究（未安装/未正式注册）

## 正式入口仍拒绝
原 formal V186 standard_language_translation.py 行29,101 SHA8dfd3040c8d3cc71375fba687ade8917bdc1be9492e2e9924eee23801a163112：c-gcc14-byte-memory/reachable 精确注册 gnu11 + lp64-signed-char。真实 hosted C11 入站首先返回 E_FOREIGN_DIALECT，未到 converter；原拒绝保留。即使单独改 route 也不正确：原 memory_ingest.py SHA4e93f3245bb86d38ed473da01af1f2ec56379f9dcba525ea38a9d85dd2716a0e 固定 -std=gnu11 -O0 -ffreestanding -fno-builtin -nostdinc、枚举闭合源头私有 staging；真实原公开 V95 C11 LP64 hosted 有系统头/对象/外部 effects。原 memory_ssa.py SHA cc5ad4ce3ef468c3ead8a9000068bbba691df224f3288f4abd954aa462afe0a6 要求外部 scalar root，不能把内部静态函数冒充对外 C ABI。
本研究只在进程内按精确 anchor 对以上 pinned old memory_ssa 源做候选变更，不修改正式文件/正式CLI/标准或语言profile。

## 通用窄候选
- 从真实 GCC AST integer_type/type_decl/unql 边证明别名精度与 sign，基于实际 typedef 节点及原 SSA 用名；精确 const unsigned8 pointee 和 pointer size/alignment64，仅只读借用。资格不明、冲突、带限定标量、非标宽度/任意指针不自动扩展。选择入口/fixture 上限为独立显式参数，不把函数名或函数体写入 lowering。
- GCC SSA _Bool 只允许 compiler local；映射 existing Bind Bool，而不是将 bool 当任意整型。仅 local integer comparisons 产生 Bool、严格 Bool operands 的 and/or/xor、0/1 literal 和同型 SSA assignment，以及 eq/ne Bool condition；禁止 _Bool ABI 参数或返回、Bool→integer cast、非 Bool mixed logical operands、任意 Bool ordering。既有 dominance/CFG/phi、类型/borrow/memory/effects containment 完全维持。只额外识别实际 GCC continue predictor 的精确非语义注释，未知注释不默默吞掉。
- 原 alias-only old parser 真实 utf8 拒 unsupported actual typed local _Bool _14；新候选实际生成该 private static leaf 的25块、7φ、2 read、0 store、0 call、6 Bool locals。原 static root 仍拒 actual external scalar root absent。另真实 le 旧解析（已核 alias）和新候选均接受原4块、2φ、1 read、0 store、0 call、0 Bool locals。输出 Bind-only test root 接受 bytes、initialized、显式上限，构造原 existing read-only region；没有原 C ABI/host permission/业务批准/Pin/可外部调用 static。
- 候选输入只接受本轮 GCC 实际公开 V95 原源 exact AST/SSA SHA（9fde39fa... / 89fe40b4...）；绝非任意外部 raw 的生产认证。候选正式层若要接受新源，必须通过独立实际编译证据重放，不能靠放宽本研究 hash。

## 实际结果
pinned core SHA72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8；独立 source checker + checkIR GO，effect_mask0。原 C GCC14 C11 LP64 普通+UBSan 与 Python strict UTF8/int.from_bytes 独立 oracle。
- utf8 527组、原C/UBSan1054次、Bind source/IR1054次，精确值/steps一致；图 SHA b942b33924206e3923cf85eeb2949d2d99f627bd2bc55983442d0a0564362323、IR SHA3280924d029bf2ddd218771712ae23760c0c349137a902ae99361ee112c2cd0d。
- le 非 Bool 回归412组、原C/UBsan824次、Bind source/IR824次，值/steps一致；图 SHA7782aac4d1034ca374a2609aaf2732484e4132574336d154d207cfa7bf1fc71b、IR SHA6da90af57902eeb454442b3d76691361754e44e8446d67eb6a2a39a4bbbdcbef。原C le n>8 不执行。
- 真实两入口各8运行拒绝，共16：overcapacity、metadata长度不一致、uninitialized 三种 source/IR E_BOUNDS，错元素类型两路 E_TYPE；无原C undefined-domain调用。
- 7合成 SSA 内存负面对照全部拒：非法Bool literal2、mixed integer logical、Bool ordering、Bool return ABI、Bool param ABI、未知非Bool operation、未知注释。只检原接纳门槛，不生成/执行合成图，不冒充真实 GCC。
- 最终 replay-local-bool.sh 实际从公开原源固定 GCC/cc1/3项目头重新建真实 AST/SSA 两者 exact SHA，再生成两组图/IR exact byte equality。重新实际编译、运行原C/UBsan 1878次、Bind 1878次与16拒绝；两次完整 fresh replay 均对齐。无需前次私有 raw、项目或权威。临时编译产物仅在 own mktemp 清理；输出新外部路径，与原源/kit 隔离，不能当防恶意并发/系统头长期闭包的安全沙箱。

## 下一步正式 hosted intake
目前只解决两个内部静态叶子原算法的 private lowering；此前 le 有独立标量测试 fixture 的真实逆向 C，utf8 本轮未尝试 C 逆向。尚缺 hosted C11 正式入口、动态span逆向、statement_args record/output mutation/borrow、memchr/memcmp 外部终点、SQLite provider effects；更不能说通用C或Linux完成。
正式外围入口应绑定真实 C11 compiler identity/target/flags/manifest/系统头与项目头实际 -M 闭包，精确限制受控 staging + 编译执行权限，比较完整被读依赖/内容，捕获真实 AST/SSA，验证 TU/声明/可达闭包，区分选定 private static 与外部 ABI 权限。既有 freestanding adapter 的 profile/拒绝不变。随后才把上述已证 canonical/local Bool 通用子能力挂到实际 hosted compiler evidence 入口。未审核的 host terminal、raw pointer、写或返回别名仍拒。不新增语言profile、不通过假外部包装隐藏 static。

## 候选公开白名单（仅原创脚本、本文，仍需 independent review）
replay-local-bool.sh（复用加固后输出路径验证）、local_bool_candidate.py（原 pinned parser/lower 的 exact anchor diff 内存候选）、local_bool_negative.py（内存诊断）、run-local-bool.py（独立自编输入/测试 oracle）、probe.c（include 已公开源的原 C 测试 fixture）；及本说明。不要公开 private AST/SSA、生成图/IR、ELF、Pin/DB/authority、旧 receipts、其他试验输出。不复制原 C 函数体。正式源文件均未修改，不推送。

后续：[真实 hosted C11 窄入口](hosted-research/README.zh-CN.md) 使用第二个独立 C 源、实际固定编译器和头依赖，自行捕获 AST/SSA，生成普通 Bind 标准候选源并通过真实正式静态预检；仍需独立 Gate 接受，原正式转换注册不变。

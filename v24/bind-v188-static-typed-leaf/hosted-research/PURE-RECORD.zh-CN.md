# C 具名纯 scalar record：小研究候选（非任意 C struct/ABI）

实际 V186 正式 c-lp64-local-struct 入口拒 E_PIN：缺旧 bind-c-struct-v47/struct_bridge.py，未安装/替换该组件。明确存在的 current embedded-array project 适配器原要求至少一个 embedded fixed array；同一自写纯 scalar 记录 manifest 经真实 GCC 后拒 actual embedded fixed array required。新 c_pure_record.py 只在内存中精确锁定原6组件，把该 guard 改为仅允许所有成员为 scalar plain signed-long（不是自动泛化别的 C 类型），增加实际 libclang field offset/record size/alignment 核对。原 GCC C11编译、真实closed object linkage、独立 libclang 语义交叉检查、精确 header/source set、具名字段/稳定ID、初始化/非逃逸借用/成员读写、原 direct standard constructor和正式预检均保持，不改原正式工具或ABI。此适配器基于真实 GCC 检查/pycparser AST + 官方 libclang C 语义，不是 GCC SSA 转译；不冒称实际内存字节级 layout 或 C pointer ABI。

真实两TU自编 Pair 记录包含 base/amount signed long。实际 root 局部 struct Pair a={2L} 零补 amount（helper先读再写 amount），helper 借用该对象并返回结果，root 读新字段。actual libclang19 field身份 base offset0bits、amount64bits，两个 canonical long、size16B/align8B、跨TU USR/selected field及call sites 精确；原 graph 使用 list<record{F_base:i64,F_amount:i64}> 固定类型而非 Any/不明指针。正式原 checker GO effect0、独立IR f505bd6b616195406693b9abc90f08d17b76d5843a438cc180efbcba71e9df69、checked transport fb4252d39bd67075ddd40beb1c1280e83979c8f8e6a5be341072fdf632d1c958，非 business acceptance。

实际原 checker 两项独立合成图内存负控：将真实常量字段 get 改为未知 key → 静态 E_TYPE unknown record field；将实际原i64字段重构值改 text → 静态 E_TYPE expected record...i64 got ...text。无执行、不产生图，不改变原标准候选源。实际 C typo amunt 则直接真实 GCC TU 拒绝 struct Pair has no member named amunt，无图。

324组定义 signed-long输入（256小值、边界、随机）原 C GCC及UBSan与实际 Bind source/独立IR共1296次都与独立 2+2*x 一致；原 Bind steps精确相同；4个溢出值×2原执行8条 E_OVERFLOW拒，未执行这些 C UB。C probe实际 -MM 核对本例 root.c/helper.c/record.h。所有 C 域、字段及布局均此固定窄范围，不能称任意 struct、布局或外部 ABI、union或任意指针支持。

## 使用
固定 V186 kit、真实 GCC14/libclang19 与原候选源码依赖。将 c_pure_record.py 置于 hosted-research 根，4份自写正例 source-set 放 pure-record/src/，test_record.py/probe_record.c 也放 pure-record/；坏 helper.c/project.json 放 pure-record/bad-template/（同 record.h 和 root.c 由正例复制到新的独立坏目录）。manifest 成员 SHA 精确锁定。输出外部全新路径。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    D="$R/pure-record"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-record-demo.XXXXXX)"
    python3 -B "$R/c_pure_record.py" "$KIT" "$D/src/project.json" Pure.Record 1 "$T/new"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -MM "$D/src/root.c" "$D/src/helper.c" "$D/probe_record.c"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 "$D/src/root.c" "$D/src/helper.c" "$D/probe_record.c" -o "$T/gcc.elf"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -fsanitize=undefined -fno-sanitize-recover=all "$D/src/root.c" "$D/src/helper.c" "$D/probe_record.c" -o "$T/ubsan.elf"
    python3 -B "$D/test_record.py" "$KIT" "$T/new" "$T"
    mkdir "$T/bad"
    cp "$D/src/record.h" "$D/src/root.c" "$T/bad/"
    cp "$D/bad-template/helper.c" "$D/bad-template/project.json" "$T/bad/"
    python3 -B "$R/c_pure_record.py" "$KIT" "$T/bad/project.json" Pure.Record 1 "$T/refused" # 应拒

实际正例完整原 GCC/libclang及标准预检已执行；实际 C 与 Bind source/IR 分别用同一324独立集合执行。无业务Store或权限创建。仅公开原创候选及 fixtures、探针、小测试和本文；原失败原件、成功标准源/实际origin、编译结果证据保留，成功 ELF仅无损逐字核对后压缩。未正式注册新 route。

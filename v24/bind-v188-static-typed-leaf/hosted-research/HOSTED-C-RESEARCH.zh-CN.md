# 共同 C11 研究入口（不是正式注册）

不要让开发者猜用哪个适配器。hosted_c_research.py 通过原真实 GCC 编译 AST/SSA 和原 canonical type/read-only/ABI/unknown-header/依赖等门禁后，根据实际已解析有类型 CFG 作**唯一**分派：

- 实际无环 DAG → 固定字节偏移候选。每次读取及其指针加法必须被实际 length>offset 边支配。
- 实际有环且 SSA 包含 lshift/rshift → 原无符号常量位移循环候选（literal 0<=count<actual width）。
- 实际有环且无该操作 → 原单0起始/+1/strict index<length 有界扫描候选。

这是分类，不是猜测正确性。选中路线后仍须通过该路线的完整严格证明；失败直接拒绝，不尝试另一候选。没有新增原语、无需更改正式编译器或注册 profile。只接受原窄 hosted C11单 static readonly byte span + LP64 size_t length/scalar return，仅允许三种已证有限控制/访问形态。未知任意 C、任意指针/数组/调用/外部 ABI、系统内核仍不支持。实际 ordinary formal translate-language 入口未放宽或注册。源码不得含调用者自带 AST/SSA。

## 实际证据

ordinary 第二源 tally 重新做真实 GCC C11捕获，21依赖精确，AST72915883acaa6ca0478151a6eccfd7c39296714a11fe42cc52a553c5aa2a4c0c、SSAef1d7e73aafb7e1db6ac321c5dce83dd4b55e8a5c94db39d8eb7d911cf0868b5 与早期已证 receipt 完全一致，选择原 loop。原 width 实际保留 ASTa57e6090…/SSA8eeb3359… 选择 literal shift loop，原 offset实际保留 AST04fd04a5…/SSA0699b903… 选择 DAG。每套统一 proof 除新增 actual_scope_route 字段与各自独立真实 proof 完全相同，原 lower 生成函数定义与先前经过实际 core/独立 IR 检查的对应 wire 定义逐结构一致。三真实捕获的21依赖均精确重核。实际 offset 长度保护不足 n<=1，仍由 DAG proof 拒绝 fixed read lacks actual dominating length>offset edge，与原单候选拒绝相同，不fallback。未执行含UB的负例。

另实际走通统一入口 offset 的完整编译/证明/原 core/独立IR/原正式 standard预检。真实 compiler重捕 AST/SSA、wire632ad6bb029fb7100d59e46111dd449d131623019ff78ba9c2da2ae888ba154e、IR82b8b3670d9b1046e04cc2637b2bac8ff35e4acd14c2eccc1cb5970d1a409056、standarde929339350ecd33544db0a2b2c446c6397027ffc02c58687e4a4bd2885a8a222 与原独立 offset 结果精确相同，effect0，actual_scope_route 记录在 receipt，非业务接受。为节省本次云空间，实际复核使用已经存在的20个只读精确头 staging，而非重复复制头；成功 wire/IR/standard经逐字可解压验证保留压缩件，避免双份体积。未对另两 route 重做完整生成路径和全部 C 运行，使用上述真实分类/原 lower等价与先前已证结果；不声称新环境整条复建已重新执行。

## 如何使用唯一入口
保持以下原研究源码路径和 SHA（不必另外选择 scope/profile）。hosted_c_research.py 位于 hosted-research 根。使用固定 V186 kit / GCC14 / 系统头，输出为全新外部目录（不在源文件/kit内）。普通运行仍执行原完整 pinned staging，所以需要充足空间。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-c-research.XXXXXX)"
    python3 -B "$R/hosted_c_research.py" "$KIT" "$R/second.c" tally 64 "$T/tally"
    python3 -B "$R/hosted_c_research.py" "$KIT" "$R/constant-shift/width/shift_scan.c" shift_scan 64 "$T/shift"
    python3 -B "$R/hosted_c_research.py" "$KIT" "$R/guarded-offset/offset_scan.c" offset_scan 64 "$T/offset"
    python3 -B "$R/hosted_c_research.py" "$KIT" "$R/guarded-offset/bad.c" offset_scan 64 "$T/bad" # 应拒绝

三个成功结果在 receipt.json 的 span_proof.actual_scope_route 显示实际选中类型；正式 check 仍只是标准候选预检，使用者随后需要独立业务规则、plan/start 及真实 Gate 才能得到可运行的正式项目。旧独立候选没有被废弃，仍保留作回归/对照。

本次仅新增统一入口原创源码及本文。原候选及其测试、头锁仍保持；不公开 raw compiler evidence、系统头、图/IR、生成物或任何业务授权/Pin/DB。

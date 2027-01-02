# C 研究统一入口第八路线：i386 GNU89 / ILP32 纯值

明确 ilp32-value-research 路线，给定 KIT、公开 V180 research root、C source、entry、gnu89、ilp32-signed-char、新外部 output，全程固定 child SHA3a651d70ce96111a6626276b361659b41a2fd21dd2145842545bd0c40340dfbf。原七路线不改，不自动推断或降级，严格保留独立 child 的原 patch、ABI、i32/u32/Bool、计算/反导 helper guard、真实GCC及原 checker/IR；不支持指针、全局、内核状态或任意 GNU89。

    export PYTHONDONTWRITEBYTECODE=1
    V24="/actual/Bind-source/v24"
    KIT="/actual/exact-kit"
    R="$V24/bind-v180-ilp32-value-research"
    U="$V24/bind-v188-static-typed-leaf/hosted-research"
    T="$(mktemp -d /tmp/bind-ilp32-unified.XXXXXX)"
    python3 -B "$U/c_research_entry_v2.py" ilp32-value-research "$KIT" "$R" "$R/examples/quota.c" reserve_blocks gnu89 ilp32-signed-char "$T/graph"

实际普通CLI使用已公开真实 quota 重新 GCC14 freestanding i386 / 原 checker 与独立IR / natural C reimport，两个真实 ELF32 object、实际 graph、map、reverse C、checked IR、research receipt均与独立路线此前真实输出逐字一致。graph SHA54e172c63d799bbd94a574b6ef60c463ba78ed3aeeb38437bdd6a28dc4bfb7d8、IR4a249d609ca6411de29cf6dcb55ba10a303e27340749eb3543a85b7ee4015733；真实错gnu11与错LP64拒绝、无输出目录。原七路线真实参数委托argv逐字不变，没有重复V180的214或新12执行。未运行宿主i386机器码、未正式注册/赋权，也非Linux sys_dup 或全内核转换。

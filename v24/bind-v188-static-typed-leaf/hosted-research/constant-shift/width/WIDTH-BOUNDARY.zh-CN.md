# 实际 u32/u64 常量位移边界复验

不更改 hosted_literal_shift.py。实际独立 width/shift_scan.c 通过原候选真实 GCC SSA 类型、原有限只读 byte-span 边界/支配/无逃逸证明、原 core check、独立 IR 和正式标准检查。真实 SSA 保留 u32 的 left/right count31、u64 的 left/right count63。源程序中 x<<0、w>>0 实际被 GCC 规范化为同型直接赋值，故不是零位移原语执行证据。含无符号数值环绕。

实际完整 322 组（0/全部256单字节/64长度/随机长度）原 C GCC、UBSan、Bind source、IR 1288次与独立算式 sum(2*x+(x%2)*(2**31+2**63+2)) modulo 2**64 完全一致，source/IR steps一致。原标准检查仅预检，不是业务 Gate 接受。checked IR ccbae6ecc62d5db3310a8978fa566620a133f4d8b42c87de24074069d1788d73；wire e7694c659361dc21c2c3a312c2570a724e5ac32dccb9948dd514a00cfc29ad0b；standard 558de7233126e78c2627fcac9b603ea6b8603859725a4dcf12c6e997de217820。前次实际 GCC AST a57e609073d2cd4088423f733035d6c48feff258beee78752d8cae67da9e2454，SSA8eeb33597c830a909afe134dd06eab2cb5d11bce43b84af6aeb4d0e799220359；本次实际 C/UBSan 独立补验对照同一组原图，不重构图替换证据。

两项新实际输入拒绝：u32-count32.c 的 uint32_t left=x<<32 被真实 GCC shift count >= width warning 拒绝；u64-negative-count.c 的 uint64_t high=w<<(-1) 被真实 GCC count negative warning 拒绝。旧入口已有“任何 GCC stderr 即拒绝”规则，未豁免，未产生图，更未执行含UB的源。此前动态count和超宽u64负例保留。这仍不是泛用 C、C ABI 或任意内存操作。

## 可复建（准确 kit / GCC14 / 头锁，足量空间）
将本文及 test_width.py、shift_scan.c 和两个负例置于 constant-shift/width/；沿用上一阶段 constant-shift/probe_shift.c，但先复制至全新临时 T 目录再编译，避免引号 include 优先误读 probe 原目录的旧 shift_scan.c。实际历史编译同样使用外部临时 probe 路径和 -I width 目录。实际候选和核心未改。以下普通命令是可复建路径；本轮为节约云空间，实际新负例验证使用精确既存20个已锁头的只读 staging、记录全部编译失败 stdout/stderr/rc，不重新复制头；正例用上一阶段已生成并验证的真实图继续独立执行。未在受限空间重新执行整条复制输出流程。

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    D="$R/constant-shift/width"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-width-test.XXXXXX)"
    python3 -B "$R/constant-shift/hosted_literal_shift.py" "$KIT" "$D/shift_scan.c" shift_scan 64 "$T/new"
    cp "$R/constant-shift/probe_shift.c" "$T/probe_shift.c"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -I"$D" -MM "$T/probe_shift.c" # 必须列出 width/shift_scan.c
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -I"$D" "$T/probe_shift.c" -o "$T/gcc"
    gcc-14 -std=c11 -m64 -fsigned-char -O1 -fsanitize=undefined -fno-sanitize-recover=all -I"$D" "$T/probe_shift.c" -o "$T/ubsan"
    python3 -B "$D/test_width.py" "$KIT" "$T/new" "$T"
    python3 -B "$R/constant-shift/hosted_literal_shift.py" "$KIT" "$D/u32-count32.c" shift_scan 64 "$T/refused32" # 应拒绝
    python3 -B "$R/constant-shift/hosted_literal_shift.py" "$KIT" "$D/u64-negative-count.c" shift_scan 64 "$T/refused-negative" # 应拒绝

首次扩展实验因临时空间超预算中止，实际已产生的唯一 AST/SSA/graph/IR/standard、失败记录及后续只读 checker/运行证据全部保留。随后在清理空间后仅补实际 C+UBSan 和两新真实编译拒绝，未删除失败或重新制造已有图。公开只含原创 fixture、测试和本说明，不公开系统头、凭证、图、IR、二进制与原始日志。

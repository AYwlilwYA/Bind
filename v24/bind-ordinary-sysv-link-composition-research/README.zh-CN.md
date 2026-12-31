# 普通 C ABI：Bind 机器码 → C → Bind（明确的静态链接研究边界）

本独立研究不是原核心已检查的外部 Bind 操作，也不是新的语言标准。原 V37 checker 的 bind-c-v1 foreign_type 不支持完整 u64，schema5 明确禁止外部 import。不能把 C 调用藏在纯 checked IR 中。本例复用上一独立研究中真实已检查的 bind_sysv_mix8 普通 C ABI 机器叶函数，用单独明确的 CONTRACT.json 研究链接边界，实现实际机器调用 Bind→C→Bind（外部普通 C caller 调用组合入口）。外部边界是独立审查契约，没有项目/用户授权、host grant 或原核心外部操作接受记录。

普通 uint64_t bind_link_composed8(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f,uint64_t g,uint64_t h) 使用真实 SysV AMD64：前6寄存器、后2栈参数、RAX返回。调用按 bind_sysv_mix8(a,...,h) → own_c_mix8(pre,b,...,h) → bind_sysv_mix8(external,b,...,h) 顺序，无隐藏 out/status/fuel；组合器只直接产生目标机器字节，不生成 C/汇编作替代。外部 C 自有 leaf 单独由 GCC 编译。无指针/任意符号/任意签名或通用 FFI。

独立复核的实际有限证据：旧 Bind 独立 checked IR e998981e27a10799be24819b71c4f25bf1b7b775594e0d8672b3d38144eebb49，原真实机器叶对象 7ee46b6232431a12b48a3fc162b73cf62b1269f84646cfc36798b09ae1c98083。新直接组合对象 SHA 1f3d71544d66772fa7f27541cf79511294de75900c32692e1fe2b464e74c2c78、203B text、80B 本地帧、3条 PLT32(-4) relocation，分别指向 Bind/C/Bind。独立 GCC14.2 普通 C leaf 对象（normal/UBSan 同字节）SHA 350eab62558d60dda5cd8b5a1bd173b1ea41f771e58c22baf7311f67771410d8，无 undefined symbol；实际链接后反汇编可见3个直接 CALL。普通 C caller 和 UBSan C caller 各164/164 独立预冻结输入与独立数学模型完整相同，输出 SHA cc233f3c40ddaf81f509f20b84d16b973c39bac34a57ba18d710e9fd91faa471，均rc0/stderr空。UBSan 只约束编译 C，不证明机器码自身插桩；本 leaf unsigned total，UBSan provider 实际同字节。原工具树9121文件内容及身份未变、新测试前后守卫一致，历史已记录普通 CLI 目录元数据变化仍是历史 HOLD，不追认其严格外层PASS。

## 复现草案（已有精确 V145 Linux x86-64 工具的开发者）

先按同仓库 v24/bind-ordinary-sysv-u64-research/README.zh-CN.md 的实际精确 core/check/translate/independent check-ir 和 direct emitter 路径生成原 checked-ir.json、direct/mix8.o 和 cases.json。本目录不附带机器对象、私有回执或权威文件。若前置文件或上述 SHA 不匹配，停止，不以不同对象代替。

设置绝对路径 KIT、EXAMPLE（本目录）、PREVIOUS（上一步空输出目录），在新的空目录：

    python3 -I -S -B "$EXAMPLE/freeze.py" --prior-cases "$PREVIOUS/cases.json" --output model
    python3 -I -S -B "$EXAMPLE/emit_link.py" --kit "$KIT" --checked-ir "$PREVIOUS/checked-ir.json" --bind-object "$PREVIOUS/direct/mix8.o" --output wrapper
    sha256sum wrapper/composition.o model/expected.txt
    readelf -h -SW -sW -rW wrapper/composition.o
    objdump -dr wrapper/composition.o
    gcc-14 -std=c11 -O2 -Wall -Wextra -Werror -ffreestanding -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables -c "$EXAMPLE/provider.c" -o provider.o
    sha256sum provider.o
    nm -P provider.o
    gcc-14 -std=c11 -O2 -Wall -Wextra -Werror -c "$EXAMPLE/caller.c" -o caller.o
    gcc-14 -Wl,-z,noexecstack -Wl,--no-undefined caller.o wrapper/composition.o "$PREVIOUS/direct/mix8.o" provider.o -o normal
    objdump -d --disassemble=bind_link_composed8 normal
    ./normal < model/input.txt > normal.txt
    cmp model/expected.txt normal.txt

UBSan 重复编译 provider 和 caller、链接时都加 -fsanitize=undefined -fno-sanitize-recover=all；使用新输出文件名，运行 UBSAN_OPTIONS=halt_on_error=1，比较同一独立 model/expected.txt。CONTRACT.json 精确记录原工具链、源码、模型和有序调用计划；只在信任本机并明确批准独立合成研究时使用。实际机器 emitter 核心与已测源相同，公开参数化路径及 README 不是本次重新全量执行过的公共冷启动脚本。不修改当前外部操作语义，也不宣称完整用户项目 C 兼容。

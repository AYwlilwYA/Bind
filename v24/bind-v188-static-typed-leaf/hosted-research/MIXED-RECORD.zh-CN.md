# C mixed signed-long / signed-int 具名记录（研究）

已有纯声明记录研究入口只接受 signed long。实际原正式 C11 embedded-array 路线及原纯记录研究入口，在实际 GCC14.2 编译合法 Mixed 源之后，均真实 E_TYPE（正式）/拒绝 long scalar or fixed long array only。

新独立 c_mixed_record.py 锁定六个原编译器、pycparser/libclang19 adapter 源，只增加具名纯 signed long / signed int 成员的限定语义。真实 LP64 int=32、long=64，field identity 包含实际声明的 scalar 类型。官方 libclang 对每个实际字段的 canonical type、size、alignment、offset，与按明确成员序及宽度计算的记录布局全一致；保留原非逃逸 owner/borrow、初始化、函数身份及闭合链接约束。原 Bind core 类型是真 i32（不是 i64），i32 成员写入只允许本身合法 signed int 十进制常量或同宽字段值；常量 token 必须在正向 signed-int 限值内（不承认 -2147483648 的特殊长整型 token）；缺省字段按 C positional initialization 清零。i32 成员读入 long 必须显式 (long)field，生成原 cast_int checked 宽化。i32 算术/隐式 C promotion/窄化、任意指针、数组、其他标量、反向 C emitter、正式新路线或 ABI 均不在本候选承诺内。保持旧正式 adapter 不变。

## 实测

自编 Mixed{long total; int count;} 两个真实 C TU，先读取初始count=3，根据符号写入 +/-2147483647，再以真实显式宽化读取。真实 libclang count int/off64，total long/off0，record size16/alignment8；原 GCC14.2 链接无 undefined symbol。原标准文件 SHA40d826d0175c3fba564b8efb2fd03e934546584d33985f8f2bd83e2c37a7f35c，独立 checked IR SHA5cbf10ef8ec81d4f5c80bcac371bf74dd613dce43a2be76b2af7ba1d108d022a。原标准 check GO 但非 business acceptance。把同一真实 i32 字段写入图里的常量换成 i64，原 checker E_TYPE，信息明确预期字段为 signed int32、实际 i64。

324 组共享输入包含 256 小值、i64 两端四值和 seed725 的64随机值；独立预期为8+2*(x<0?-2147483647:2147483647)。实际 C/GCC、UBSan、Bind Source、独立 IR 共1296次执行全部与预期逐字相同；输入 SHA82e63c55cf687757c958d86373d47f01ef3f87657dacc4490a0efd9990f43a4e，输出 SHA984f12c5d10564aa10ad7c4559523c6c755d5ca0cf8724dbac98da3b4a8bbbfa。最初执行用 ELF 构建触达空间安全限制 SIGTERM，原失败保留未运行；追加新独立编译 rc0，两套执行均rc0无诊断；不是追认旧失败。仅本次研究/原核心预检，不注册正式新能力。

## 复建

脚本与本说明放 hosted-research 根；自编四个 source members 放 mixed-record/src；复建 test_mixed_record.py 位于 mixed-record。使用精确原 V186 kit、实际 GCC14.2/libclang19。所有输出外部新目录：

    export PYTHONDONTWRITEBYTECODE=1
    R="$(realpath hosted-research)"
    KIT="/actual/exact-kit"
    T="$(mktemp -d /tmp/bind-mixed-record.XXXXXX)"
    S="$R/mixed-record/src"
    python3 -B "$R/c_mixed_record.py" "$KIT" "$S/project.json" Mixed.Record 1 "$T/graph"
    mkdir "$T/bin"
    gcc-14 -std=c11 -O1 -g0 -pipe -Wall -Wextra -Werror -Dquote=compute "$S/root.c" "$S/helper.c" "$R/pure-record/probe_record.c" -o "$T/bin/gcc.elf"
    gcc-14 -std=c11 -O1 -g0 -pipe -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -Dquote=compute "$S/root.c" "$S/helper.c" "$R/pure-record/probe_record.c" -o "$T/bin/ubsan.elf"
    python3 -B "$R/mixed-record/test_mixed_record.py" "$KIT" "$T/graph" "$T/bin"

本公开源码不含实际生成图/IR、receipt、Pin、authority、二进制和失败原件。

后续 [混合记录窄反向研究](MIXED-RECORD-REVERSE.zh-CN.md) 实际同一 signed int32 字段 literal 编辑、自然 C 和重新导入精确 canonical/IR/身份一致，新目标四路1296次全部通过；原 precise emitter 拒绝证据保留，仍非正式或任意C兼容。

另有[同宽 int32 字段 checked 加减乘独立候选](MIXED-RECORD-ARITHMETIC.zh-CN.md)，实测合法输入四路1296次及三种溢出负控，原宽度保护保持。尚未进入统一入口或支持任意 C promotion。

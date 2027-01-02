# 同宽 int32 字段的 checked 加减乘（独立研究）

真实原混合宽度入口对下面合法 C 的同宽字段运算拒绝 `no implicit C integer-to-bool/pointer conversion`。本候选精确绑定已经验证的 mixed child，只为 int 字段右值内同宽 `+`、`-`、`*` 使用现有 `int_binary` 的 `overflow: checked`；真实 GCC14/libclang19 正常前置、原 checker/独立 IR、字段 ABI、显式宽化和 borrow 规则不变。它不是一般 C 类型提升、窄化、任意指针/ABI、反向翻译或正式注册。

公开两个 C 译单元实际闭合，原 checker 成功（非业务接受）。标准 SHA `a846c173864efebc42920786683a9416ddc48f2aea612cc2c4a80251bcf2eed4`、独立 IR SHA `fa6be11dc0372ae471da4ceaef4916d2cb41d730b8f7a705a2f4ca966f91c4a1`。独立合法输入 324 个：实际 C/GCC、UBSan、Bind Source 和独立 IR 共1296次，结果逐项符合数学参考 `x<0 ? 7 : x<10 ? 13 : 17`（排除 x=0、1、2），包括 i64 两端和固定 seed726 随机输入。实际输入 SHA `667adda8bc970c91ed49eba24f6e5e2f8417697005ad16923c08596797e9668e`，输出 SHA `b66070ad7e1f9fd9046e44fd075136e03eff1fbe02d2b8fc7a647a274099d651`。

x=0/1/2 分别使 int32 上界加1、负数减2、1073741824乘2溢出。实际原 Bind Source/IR 六次 E_OVERFLOW，实际 UBSan 三次 rc1、无 stdout，逐项真实加减乘诊断。未运行普通 C 未定义行为负例。把实际 typed operand 改成 i64，原 checker 真实 E_TYPE `fixed integer operand width/signedness mismatch`。首次编译监控有文件消失竞态，旧产物未被认定、未执行，独立新编译及真实测试完成；不追认旧失败。

## 复建入口

```sh
export PYTHONDONTWRITEBYTECODE=1
R="$(realpath hosted-research)"
KIT="/actual/exact-kit"
T="$(mktemp -d /tmp/bind-i32-field.XXXXXX)"
S="$R/mixed-record/arithmetic/src"
python3 -B "$R/c_mixed_record_arithmetic.py" "$KIT" "$S/project.json" Mixed.Arithmetic 1 "$T/graph"
gcc-14 -std=c11 -O1 -pipe -Dquote=compute "$S/root.c" "$S/helper.c" "$R/pure-record/probe_record.c" -o "$T/gcc"
gcc-14 -std=c11 -O1 -pipe -Dquote=compute -fsanitize=undefined -fno-sanitize-recover=all "$S/root.c" "$S/helper.c" "$R/pure-record/probe_record.c" -o "$T/ubsan"
```

普通 GCC 只用于合法输入；溢出输入必须用已启用 UBSan 版本或已检查 Bind Source/IR。独立新目录，不覆盖历史产物。这里只公开原创源码与说明，实际测试原回执和生成图证据均保留但不公开。

[同宽 i32 字段算术单 literal 操作数反向](MIXED-I32-ARITHMETIC-REVERSE.zh-CN.md)：后续真实 base/new canonical 与自然 C 重新导入精确相同，24次合法实跑一致，6次 Source/IR overflow和3次UBSan溢出拒绝；实际错误宽度拒绝。仍只窄研究。

# 普通 C ABI 的直接 AMD64 机器码叶函数（独立研究源码）

这不是旧的 checked carrier ABI。普通 C 直接声明 `uint64_t bind_sysv_mix8(uint64_t a, uint64_t b, uint64_t c, uint64_t d, uint64_t e, uint64_t f, uint64_t g, uint64_t h);`，不传 out/fuel/status。Bind 原 checked IR 经直接机器编码得到 ELF64 ET_REL；不生成 C/汇编业务函数，不调用解释器作为机器码实现，不链接载体适配器。实际 GCC14.2 C caller 的 R_X86_64_PLT32 调用由普通链接器直接解析到导出符号。机器码正常使用 RDI/RSI/RDX/RCX/R8/R9 和栈第7/8参数，在 RAX 返回值。实际 leaf 保存恢复 RBP、96B 本地帧、无其他 callee-saved 寄存器改写，287B text、无未定义符号/内部或外部重定位、GNU-stack 非执行。

## 实际有限证据
- 自有 Bind 源 SHA256 `09d861f4ca1489fdf8da3133f68112935f2e25d0399239a27bbe8211ddc05a56`，原 V37 core 真 check/translate/independent check-ir，checked IR SHA256 `e998981e27a10799be24819b71c4f25bf1b7b775594e0d8672b3d38144eebb49`，22 条已检查指令。
- 自有164个不同预冻结输入（8位置边界、128确定性随机），普通 GCC C caller 164/164，独立 GCC UBSan C caller 164/164，和独立数学模型及 C 表达式完整相同，输出 SHA256 `687743bd4411bf7ebec57d94ea8f9c5fb1dff44764930b90d16ba58904292d26`，均无stderr。UBSan 只检查编译的 C caller/reference，不证明机器码自身受 UBSan 插桩。
- 机器码本身实际未通过解释器替代；原工具树全部9121文件内容/mode/size/identity保持一致，另有正常 CLI 目录 metadata 漂移已记录，严格目录 metadata 外层守卫 HOLD 与实际 ABI 结果分开，不声称严格 metadata PASS。
- `ordinary_leaf_emit.py` 的机器 lowering 函数和实际测试源码逐字节相同；公开入口的路径/CLI/独立核验编排为可复现参数化草案，本次没有重新运行这一公开包装器。无生成机器码、实际私有报告或发布权限。

## 如何复现（已有准确 V145 Linux x86-64 工具包的开发者）
需要原 V37 core 和下列原源码（发行包中固定 SHA），Python 3.13、GCC14、GNU binutils。不是完整源码冷启动安装工具，也不声称其他平台或编译器版本实测。先在空目录中，设置绝对路径变量 `KIT`、`EXAMPLE`（本目录）、`ADMISSION`（仓库 v24/bind-direct-u8-i32-research/freestanding_admission.py）、`CORE="$KIT/bind-v37-flow-fix/bind-core-flow-fix"`；校验实际 kit 和原源码。

```sh
python3 -I -S -B "$EXAMPLE/prepare.py"
sha256sum source.json
S=09d861f4ca1489fdf8da3133f68112935f2e25d0399239a27bbe8211ddc05a56
"$CORE" check source.json --expect-source-sha "$S" --revision 1 > check.json
"$CORE" translate source.json --expect-source-sha "$S" --revision 1 > translate.json
python3 -I -S -B -c 'import json,hashlib; a=json.load(open("translate.json")); assert a["ok"] is True; r=json.dumps(a["ir"],sort_keys=True,separators=(",",":"),ensure_ascii=False).encode(); assert hashlib.sha256(r).hexdigest()==a["checked_ir_sha256"]; open("checked-ir.json","xb").write(r)'
I=e998981e27a10799be24819b71c4f25bf1b7b775594e0d8672b3d38144eebb49
python3 -I -S -B "$EXAMPLE/ordinary_leaf_emit.py" --kit "$KIT" --admission "$ADMISSION" --ir checked-ir.json --expect-ir-sha "$I" --output-directory direct
readelf -aW direct/mix8.o
objdump -drwC direct/mix8.o
gcc -std=c11 -O2 -Wall -Wextra -Werror -fno-lto "$EXAMPLE/caller.c" direct/mix8.o -o normal
gcc -std=c11 -O2 -fsanitize=undefined -fno-sanitize-recover=all "$EXAMPLE/caller.c" direct/mix8.o -o ubsan
./normal < input.txt > normal.txt
UBSAN_OPTIONS=halt_on_error=1 ./ubsan < input.txt > ubsan.txt
cmp expected.txt normal.txt && cmp expected.txt ubsan.txt
```

## 明确边界与反向 ABI 下一步
只接受一个实际 checked schema5、闭合无副作用、直线、总定义 u64 leaf，8 个明确端口；仅 load/const/u64 wrap add/sub/mul/bitwise/end。没有 checked trap、燃料预算、循环、外部调用、窄/有符号 ABI、指针、浮点、结构体或任意签名的普遍兼容。现有 reviewed direct backend 禁 imports 且只有内部 PC32 call reloc，Bind→普通外部 C 未实现。合法下一步是独立的显式静态 external-symbol ABI 声明和权限边界（固定已审签名/符号/provider identity，no implicit host grant），先只允许无副作用 u64 C leaf，逐一检查六寄存器、栈 spill/alignment、callee-saved、返回值及 ELF undefined symbol/外部 R_X86_64_PLT32 重定位，独立普通 C 对照和实际 original Gate/check 另行审核。不能直接放宽旧 imports 或假装自由 FFI。

# 多函数定宽整数 LLVM 优化研究（Bind 0.1）

独立源码研究，**不是当前安装的通用 `bind compile -O` 能力**。这是一个自行编写的库存结算示例：批量数量、单价、优惠、非负金额和累计总额；五个函数，循环调用。原 Bind checker 真实产生 65 条 schema5 指令，4 个直接调用点（8 条稳定端口参数边），直接闭合调用 DAG。使用真实原 checker 的 Source / 独立 IR，绝不从答案生成 IR。底层语言规范、现有编译命令、业务权限不变。

## 已验证的有限实测

同一原图 153 个独立输入：143 成功、10 溢出（乘法4、减优惠3、数量增量2、总额1），真实 Source / 独立 IR 306 次；另有 48 次预算边界调用。原生 ABI 是 Bind 的有效对齐、不重叠 out/fuel 加规范整数位载体，返回 status/out/fuel，不包含原路径文本；Source / IR 保留完整原诊断。

原 LLVM 19.1.7 C API 的 O0/O1/O2/O3/Os 和 GCC 14 的等价自行编写 C，各 18,835 条原生状态/输出/燃料记录，总计 188,350 条全部一致。C 同样逐原操作计费、使用溢出检测和仅成功时写 out；不是不计费的 C 对照。LLVM 产生 O0 6 个机器函数（入口包装+5 内部），O1–Os 3 个；真实 ET_REL，无未解析符号，内部调用、精确 ELF 检查。没有整个应用/库通用原生、外部 C ABI 或任意项目兼容承诺。

| 优化级 | LLVM .text B | GCC .text B | LLVM 进程中位 ms | GCC 进程中位 ms |
|---|---:|---:|---:|---:|
| O0 | 4267 | 1542 | 104.862 | 214.382 |
| O1 | 1491 | 1048 | 36.800 | 116.798 |
| O2 | 1411 | 876 | 36.713 | 73.219 |
| O3 | 1414 | 1360 | 37.019 | 36.180 |
| Os | 1411 | 634 | 36.405 | 174.286 |

每档每后端5次交错轮换，同一原生调用器每进程执行100,000项×16=88,800,112条原语义计费；每次验证完整384B输出。用 Linux pidfd 就绪信号记录 spawn→退出就绪墙钟（含启动、调度、输出），不是 CPU 时间。最初带 Python 超时 wait 的量化时间没有拿来比较，本表是仅用相同既有 ELF 重测的结果。短样本并发主机；O2 此工作负载约2倍，但 O3 对照 C 略快、各档 C 代码体积也不等，**不能推论 Bind 普遍快于 C**。未测任意大型应用、源码编译耗时、其他 CPU/工具链。

## 源码复现（独立测试，不安装）

这些是源码；以下整套便携步骤是新整理的复现说明，不宣称在任意新机器上已完整跑通。使用持有的已验证原 V37 checker、现有精确公开 ABI 与已有 freestanding admission。外部系统 LLVM 19.1.7 动态库由现有驱动验证精确 SHA；LLVM 为 Apache-2.0 with LLVM exceptions，不分发第三方代码/库/二进制。自有源码沿用本仓库许可。参见 <https://llvm.org/docs/Passes.html> 和 <https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html>。

设 REPO 为本仓库源树，SRC 为本目录，KIT/CORE 为真正已验证安装根与原 checker。使用独立空 scratch，路径均为自己的绝对路径，不覆盖旧安装。Linux x86-64、Python3.13、GCC14、GNU binutils 和精确 LLVM19.1.7 是本次实测环境。若原版本/ABI/依赖不同，停止并独立审查，不关闭 pin。
```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
test "$(sha256sum "$CORE" | cut -d' ' -f1)" = 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
cp "$REPO/v24/bind-llvm-u64-cfg-research/freestanding_admission.py" .
cp "$REPO/v24/bind-llvm-u64-cfg-research/start.S" .
cp "$SRC/lower_call_dag.py" "$SRC/driver.c" "$SRC/equivalent.c" .
test "$(sha256sum freestanding_admission.py | cut -d' ' -f1)" = 31027413f3ea31142895457eddd780c9546bf49eba75794d63a7da7bf6c6500d
test "$(sha256sum start.S | cut -d' ' -f1)" = ae96ec1da52b4a556d001f0efc3d51235d3c74ff0e10ed68b949f03da9d8dbdf
python3.13 -I -S -B "$SRC/settlement_fixture.py" .
S=$(sha256sum source.json | cut -d' ' -f1)
test "$S" = 552eeb4e7b52a59427982dcc1e2f2003e25ad11d7f1ca76d1094337981951182
"$CORE" check source.json --expect-source-sha "$S" --revision 1 >check.json
"$CORE" translate source.json --expect-source-sha "$S" --revision 1 >translate.json
python3.13 -I -S -B -c 'import json; t=json.load(open("translate.json")); assert t["ok"]; open("checked.json","xb").write(json.dumps(t["ir"],sort_keys=True,separators=(",",":"),ensure_ascii=False).encode())'
I=$(sha256sum checked.json | cut -d' ' -f1)
test "$I" = cb39613297ecc2d1ec74b9b041c61f12041b6b82878c0432525185759208f62f
"$CORE" check-ir checked.json --expect-ir-sha "$I" --revision 1 >check-ir.json
python3.13 -I -S -B lower_call_dag.py "$KIT" "$I"
python3.13 -I -S -B "$SRC/native_inputs.py" .
FLAGS='-std=c11 -ffreestanding -fno-builtin -fno-pie -fno-pic -fno-stack-protector -mno-sse -mno-sse2 -mno-mmx -fno-asynchronous-unwind-tables -fno-unwind-tables -Wall -Wextra -Werror'
gcc-14 -c start.S -o start.o
gcc-14 $FLAGS -O2 -c driver.c -o matrix.o
gcc-14 $FLAGS -O2 -DBENCH -c driver.c -o bench.o
SYMBOL=bind_a75c433ab2ae1daf8b032d38
for L in O0 O1 O2 O3 Os; do
  mkdir "$L"
  cp input.ll "$L/input.ll"
  (cd "$L" && python3.13 -I -S -B "$SRC/llvm_build_one.py" "$L")
  python3.13 -I -S -B "$SRC/verify_elf.py" "$L/$L.o" "$SYMBOL"
  test -z "$(nm -u "$L/$L.o")"
  gcc-14 $FLAGS -"$L" -c equivalent.c -o "C-$L.o"
  test -z "$(nm -u "C-$L.o")"
  for N in LLVM C; do
    OBJ="$L/$L.o"; test "$N" = LLVM || OBJ="C-$L.o"
    for M in matrix bench; do
      ld -static -nostdlib -e _start -z noexecstack -o "$N-$L-$M.elf" start.o "$M.o" "$OBJ"
      test -z "$(nm -u "$N-$L-$M.elf")"
      readelf -hWl "$N-$L-$M.elf"
    done
    "./$N-$L-matrix.elf" >"$N-$L-matrix.raw"
    cmp expected.raw "$N-$L-matrix.raw"
  done
done
# Only after all ten verified, own freshly built test binaries.
# Specify fresh absent directory outside this scratch for repeated timing output.
python3.13 -I -S -B "$SRC/measure_pidfd.py" "$(pwd)" "$TIMING_OUT"
```

本目录 lowerer 仅可信已检查纯整数源的有限研究；输入 scope 包括无递归、闭合调用、有限类型/操作、原始计费，不是任意不可信 IR 的授权边界。真实正式普通多函数 `-O` 接入、机器栈逐对象证明、解析包跨模块 schema2、结构体/列表/动态调用/宿主/并发仍须按后续独立验收。这里没有 Gate/Store/真实用户批准、第三方二进制、生成对象或原始私有测试日志。

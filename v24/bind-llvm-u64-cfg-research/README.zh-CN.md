# Bind 0.1：LLVM 可选 u64 CFG 循环后端研究

独立源码研究，不是正式安装或 `bind compile -O` 功能，不改变语言规范、已检查图、稳定节点、业务规则、Gate、Store 或 Pin。与单字节直线研究不同，本例使用真实原 Bind checker 产生的 36-PC schema5 闭合纯标量 CFG：两 u64 参数、u64/bool 计算、一个根、赋值/读取/常量、无调用的跳转/条件和循环、定宽整数 wrap 与 checked。真实 tested fixture 使用滚动 checksum `acc = acc*33 +/- i`（奇偶分支）和 checked increment。其它运算/CFG 组合尚未完整验证，不能据此宣称任意 Bind 项目或 C 兼容。原生 ABI 要求有效对齐、不重叠的 out/fuel，原生实际只有 status/out/fuel，不提供原路径文本；原 source/IR 保留路径。

## 实际有限证据

- 真实 V37 check→translate→独立 check-ir，源 SHA256 `84fdd70fe2730aa0b839b41e5d8a7d768500e25ddc226379f38215ac71bd982f`，实际 checked IR `5e00c3f2d8c1727aa4400f1aa2e558a5637ff56ac4c176605af3d2db4d964ea6`。实际 11 输入 source+IR 共 22 次，包含最终 overflow、100000 迭代（2,350,012 原 ticks）。
- 本地 LLVM19.1.7 实际五档 `default<O0/O1/O2/O3/Os>`，独立 C/GCC14 同五档，各 120 次原生有限矩阵，总计 1200 次，全部独立 expected status/out/剩余 fuel 一致；错误不写出结果。LLVM O1 起 35 静态 volatile tick 位点来自 36 原静态位点的合并，已测试所有动态路径的实际 tick 总数与失败边界一致，不是删除受观测的预算。
- 同一测试 Caller 每个进程 16×100000 迭代，37,600,192 原 ticks；50 个实际完整进程，交替后端，级别随机顺序，每档每后端 5 次，校验独立 checksum（含总 ticks）。当前并发共享主机的短样本，只说明特定 workload，不是普遍速度保证。

| 优化等级 | LLVM `.text` B | GCC `.text` B | LLVM wall 中位 ms | GCC wall 中位 ms |
|---|---:|---:|---:|---:|
| O0 |1837|1502|40.08|29.01|
| O1 |723|1062|14.55|15.17|
| O2 |723|733|14.35|16.99|
| O3 |723|733|15.20|17.04|
| Os |723|666|14.13|15.94|

LLVM O1/O2/O3/Os 对此例实际产物机器对象相同，测量差异不表示优化等级提高。C Os 机器指令体积较小。外层测量包含进程启动，不是每条指令延迟或独立 CPU 周期。并发与样本小可能影响结果。

## 重现（已核验 V37 实际 kit、Linux AMD64）

将本目录源码放在独立空 scratch，不在旧安装中运行、不覆盖旧文件。设 KIT/CORE 为已持有且核验的实际安装根和原 V37 checker 绝对路径。独立系统 LLVM 19.1.7 C API (`/usr/lib/x86_64-linux-gnu/libLLVM.so.19.1`) 由 driver 精确 SHA 验证；若路径/版本不同必须先独立审查，不移除 pin。Python3.13、GCC14、GNU ld 只在研究中使用；C caller/compiler 不是 Bind 源编译器。LLVM 为 Apache-2.0 with LLVM exceptions，外部动态依赖不在本目录分发；自有代码使用本仓库原许可。不存在 LLVM 二进制或原始权威/私有数据。参考 <https://llvm.org/docs/Passes.html> 和 <https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html>。

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
test "$(sha256sum "$CORE" | cut -d' ' -f1)" = 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
S=$(sha256sum fixture.json | cut -d' ' -f1)
test "$S" = 84fdd70fe2730aa0b839b41e5d8a7d768500e25ddc226379f38215ac71bd982f
"$CORE" check fixture.json --expect-source-sha "$S" --revision 1 >check.json
"$CORE" translate fixture.json --expect-source-sha "$S" --revision 1 >translate.json
python3 -I -S -B -c 'import json; t=json.load(open("translate.json")); assert t["ok"]; open("checked.json","xb").write(json.dumps(t["ir"],sort_keys=True,separators=(",",":"),ensure_ascii=False).encode())'
I=$(sha256sum checked.json | cut -d' ' -f1)
test "$I" = 5e00c3f2d8c1727aa4400f1aa2e558a5637ff56ac4c176605af3d2db4d964ea6
"$CORE" check-ir checked.json --expect-ir-sha "$I" --revision 1 >check-ir.json
python3 -I -S -B -c 'import json,sys; t=json.load(open("check-ir.json")); assert t["ok"] and t["independent_transport_verified"] and t["checked_ir_sha256"]==t["checked_ir_raw_sha256"]==sys.argv[1]' "$I"
# 仅可信确切 checker/ABI/helper，lowerer 不是任意不可信输入的授权边界。
python3 -I -S -B lower_u64_cfg.py "$KIT" "$I"
python3 -I -S -B llvm_build.py
mkdir gcc
FLAGS='-ffreestanding -fno-stack-protector -fno-pie -mno-red-zone -mno-sse -mno-sse2 -mno-mmx -fno-asynchronous-unwind-tables -fno-unwind-tables'
gcc-14 -c -O2 $FLAGS caller.c -o caller.o
gcc-14 -c -O2 $FLAGS bench.c -o bench.o
gcc-14 -c -fno-pie start.S -o start.o
for L in O0 O1 O2 O3 Os; do
  gcc-14 -c -"$L" $FLAGS equivalent.c -o "gcc/$L.o"
  for D in . gcc; do
    ld -static -nostdlib -e _start -z noexecstack -o "$D/$L.elf" start.o caller.o "$D/$L.o"
    ld -static -nostdlib -e _start -z noexecstack -o "$D/$L.bench" start.o bench.o "$D/$L.o"
    "$D/$L.elf" >"$D/$L.raw"
    size -A "$D/$L.o"
  done
done
python3 -I -S -B verify_matrix.py
python3 -I -S -B bench_measure.py
```

`verify_matrix.py` 独立从数学规格重算 11 输入和 120 个 fuel/status/out 组合并检查所有结果；`bench_measure.py` 是独立计时/校验脚本，不重用历史数值作为新结果。另在足够预算下使用真实原 checker 的 `run` 与 `run-ir` 对 `expected.json` 每个 `(n, seed)` 的 u64 typed args 双路独立检查完整 value/status/path/ticks，勿把文件记录当成独立业务批准。

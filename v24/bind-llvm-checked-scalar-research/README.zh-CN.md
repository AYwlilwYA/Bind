# Bind 0.1：可选 LLVM 19 优化后端研究

这是独立的自有源码研究，不是正式安装、不新增语言规范或编辑器 profile，也未给现有 `bind compile` 增加 `-O` 参数。原 Bind checker、独立 Checked IR、源程序及业务约束不变。仅支持本研究中实际验证的一入口、一个 u8 参数及 u8 返回、无 imports/constraints/atomic/effects、直线 load/const_int/整数运算/end 的一小段 schema5 IR。源码中 sub/mul 与其它构形尚未实测，不宣称支持；不接受一般用户输入或不可信 IR。原生 ABI 是研究用 valid aligned disjoint out/fuel cells，不是一般外部 C ABI。原生 ABI 不返回文字错误路径，原 source/IR 保留原路径。

## 实际结果（有限域）

真实 LLVM 19.1.7 C API（系统共享库）解析、校验、运行五个 default pass pipeline，再校验并产生 Linux AMD64 ET_REL。原 u8 输入 0–255，每个 fuel 0–8；五档各 2304 次，共 11520 次原生调用，全部与独立算术预期、原 source/IR 的全部 256 输入结果、原自有 direct emitter 的同一有限域 status/out/fuel 一致。原 source/IR 在充足 fuel 时每路 252 成功、4 预期 E_OVERFLOW；原生测例包含精确 fuel 失败与不写输出的哨兵值。六个原 IR tick 的 volatile load/store 在五档 LLVM IR 中均实际保留。

| 后端机器代码 `.text`（字节） | O0 | O1 | O2 | O3 | Os |
|---|---:|---:|---:|---:|---:|
| LLVM 19.1.7 checked lowering |394|159|157|157|157|
| 等价 GCC14 C 参考 |393|211|148|148|147|

LLVM 的 O2/O3/Os 在这一小例中恰好相同。原自有 detached direct emitter baseline/O1 为 357/353 字节。以上不是墙钟性能对照，不证明普遍速度、优化完备、业务正确性、支持全部语言或一般 C 兼容。未更改正式工具/Store/Gate/Pin。

## 重现（独立 Linux x86_64 研究环境）

使用已持有并核验的 Bind 原 V37 checker，Python 3.13、系统 LLVM 19.1.7 C API、GCC14/汇编器及 GNU linker。`llvm_build.py` 依赖独立安装的 `/usr/lib/x86_64-linux-gnu/libLLVM.so.19.1` 的精确 SHA256，并读取固定 C API；若系统发行版本或路径不同，应先独立审查并重新验证，不要删除 pin。LLVM 本身为 Apache-2.0 with LLVM exceptions（见 <https://llvm.org/docs/DeveloperPolicy.html#new-llvm-project-license-framework>），本目录仅自有代码，遵循仓库原许可证；不复制或提供 LLVM 二进制或修改其许可。第三方组件须各自合法获取。本目录不包含可执行组件、安装包、权威或二进制产物。

在新建独立空目录中复制本目录源码，用已核验的真实 core 路径作 `CORE`，不要在已安装 kit 内运行、不覆盖旧产物。以下为重现流程，源码工具不提供多租户安全边界：

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
# 已持有真实 V37 core，并设 CORE 为绝对路径，精确身份不匹配时停止。
test "$(sha256sum "$CORE" | cut -d' ' -f1)" = 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
S=$(sha256sum fixture.json | cut -d' ' -f1)
test "$S" = 4ded12df65860b4e9d90eca0befe6965885dc959f66e4c57a302dc064f3d6386
"$CORE" check fixture.json --expect-source-sha "$S" --revision 1 >check.json
"$CORE" translate fixture.json --expect-source-sha "$S" --revision 1 >translate.json
python3 -I -S -B -c 'import json; t=json.load(open("translate.json")); assert t["ok"]; open("checked.json","xb").write(json.dumps(t["ir"],sort_keys=True,separators=(",",":"),ensure_ascii=False).encode())'
I=$(sha256sum checked.json | cut -d' ' -f1)
test "$I" = 5d4da67af917cd300193bf00a1d01e679809a2fee80bb24d3f5c630edd634472
"$CORE" check-ir checked.json --expect-ir-sha "$I" --revision 1 >check-ir.json
# 必须检查原 checker 成功及 IR 身份，不能只信文件中的 hash。
python3 -I -S -B -c 'import json,sys; t=json.load(open("check-ir.json")); assert t["ok"] and t["independent_transport_verified"] and t["checked_ir_sha256"]==t["checked_ir_raw_sha256"]==sys.argv[1]' "$I"
python3 -I -S -B lower.py checked.json "$I"
python3 -I -S -B llvm_build.py
# caller.c/start.S 是测试 harness，不是 Bind 生成代码。
gcc-14 -c -O0 -ffreestanding -fno-stack-protector -fno-pie -mno-red-zone -mno-sse -mno-sse2 -mno-mmx -fno-asynchronous-unwind-tables -fno-unwind-tables caller.c -o caller.o
gcc-14 -c -fno-pie start.S -o start.o
for L in O0 O1 O2 O3 Os; do
  ld -static -nostdlib -e _start -z noexecstack -o "$L.elf" start.o caller.o "$L.o"
  ./$L.elf >"$L.raw"
  size -A "$L.o"
done
python3 -I -S -B verify_matrix.py
```

独立 C 参考 `equivalent.c` 可用同一 GCC14 逐档 `-O0/-O1/-O2/-O3/-Os` 编译到独立新目录，用同一 `start.o`/`caller.o` 链接和运行。`verify_matrix.py` 对每一原始记录使用独立算术与资源约束校验，不只对比两个算法的输出。额外运行原 core 的 `run`、`run-ir` 使用相同独立输入检查 typed value/status/path/steps，不把本研究的机器结果当作业务批准。

参考：[LLVM passes](https://llvm.org/docs/Passes.html)；[GCC optimize options](https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html)。

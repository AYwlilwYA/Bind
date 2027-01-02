# Linux 0.12 下一条真实内核函数：sys_dup → dupfd

**完整内核未转换、未链接启动。** 本次沿已保留的真实 Linux 0.12 原树，选 `fs/fcntl.c` 的 `sys_dup` 和其 static `dupfd`。不把玩具内核或纯值列表冒充真实 Linux 进程和文件对象。

真实原 GCC14 对原文件（不修改原文件/头文件）以 GNU89、i386、freestanding、原 include、无 PIC/PIE、function/data sections、O0、SSA raw 生成对象，实际 rc0。新 SSA SHA `c30a65f422115831ba03457ac425bd98385246234364b5eb793781caf5b4e8d1`，新 i386 对象 SHA `1e833c9806537726fbc063acb58cb6120793b9da0b77209158272f4cd1ec2e13`；与此前实际保留版本逐字相同。原正式 `c-gcc14-reachable-ssa` 明确 `--source-dialect gnu89 --source-abi ilp32-signed-char --entry sys_dup`，实际 E_FOREIGN_DIALECT，无图、无转换完成、无批准。

真实 SSA 与目标布局所需能力：外部 `current`、32位 nullable 指针及同一 `file` 对象别名、定长 `filp[20]`、32位 `close_on_exec` 位读改写、16位 `f_count` 增量及 C 整型提升、真实循环边界。原机器码可核对 close_on_exec offset0x344、filp起0x348、f_count offset4且16位读写。现有有界纯 i32/u16 值、LP64 记录和局部借用成果不能替代这组真实全局状态与 i386 布局。

历史独立 `fcntl/open/file_table` 三 TU 的真实 i386 对象曾成功构建和闭合链接（ELF32 13716B），但宿主执行 errno8 `Exec format error`，没有运行该历史场景。本次环境亦未找到可用 qemu-i386 或 system-i386/system-x86_64。历史 mktime 单点替换的报告不等于重新验收了内核启动。

下一步应在明确合法的 i386 执行环境，先运行 C 真实闭包测试，再从原真实 SSA 和头布局提取全局/alias/index/位运算证明，按原编译配置对齐 Bind 的图及独立 IR 对照。首要原入口硬缺口 GNU89/ILP32。不能更换成 LP64 或模拟 `current` 为纯输入然后宣称真实内核已迁移。只公开本说明和证据边界，不复制发布上游代码、SSA、对象或原始执行回执。

## 已实际核验的只读语义清单

`inspect_linux_dupfd.py` 锁定原三源文件、SSA 与 ELF SHA，实际 readelf/objdump 与 GIMPLE 数据流交叉核对。实际 `sys_dup` 18字节→局部 `dupfd` 217字节、6次 current 读取/重定位、4次 filp 索引读与1次写、14个 CFG 块和稳定状态前提下的最多20次循环。mask RMW→pointer slot copy→同slot重读→16位计数RMW，退出为选中索引或 -9/-22/-24。错误输入 Open SSA 实际 SHA 拒绝。未证明 current 重读稳定或调度/中断/生命周期/alias 权限，不能称已转成 Bind。

复建时用真实同一原树 `SOURCE_ROOT` 与独立新临时目录：

```sh
T="$(mktemp -d)"
gcc-14 -std=gnu89 -m32 -ffreestanding -nostdinc -I"$SOURCE_ROOT/include" \
  -fno-pic -fno-pie -ffunction-sections -fdata-sections -O0 \
  -fdump-tree-ssa-raw="$T/fcntl.ssa" -c "$SOURCE_ROOT/fs/fcntl.c" -o "$T/fcntl.o"
python3 -B inspect_linux_dupfd.py "$SOURCE_ROOT" "$T/fcntl.ssa" "$T/fcntl.o"
```

脚本仅接受本次实际固定字节的 captures，不是任意 SSA 分析器、翻译器或完整内核验收。

后续[独立严格 GNU89/ILP32 纯值研究 CLI](../bind-v180-ilp32-value-research/ILP32-VALUE-CLI.zh-CN.md) 已真实验证原和反向 C 的 ELF32 relocatable 及新 Source/IR 执行；拒绝全局、指针和越界语义。因此它不是本真实 dupfd 的转换，仍需补上述外部全局与同对象 alias 等语义。

[外部借用对象与现有能力复用设计](FOREIGN-BORROW-DESIGN.zh-CN.md) 明确下一层 ABI、实际对象身份、可空借用及真实状态访问；尚无这组已验收组合，未新增语言底层。

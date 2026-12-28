# Bind Native v0 AOT 后端：真实直接编译，不包装解释器

## 从同一 Checked IR 到机器码

`bind compile` 和 `bind run` 先调用同一个 C++20 frontend，解析、静态检查、稳定身份解析、生成密集索引 IR。只有编译模式额外生成 C++ 源，使用本地 `g++ -std=c++20 -O2` 编成一个 ELF 可执行文件。没有 Python AST 解释、没有在 ELF 内构造可运行 bytecode blob，也没有解释器 dispatch 循环。

`src/aot.cpp` 根据已检查 IR 的控制边做操作数栈高度传播；每个可达 PC 生成为独立 C++ 基本块。Jump/JumpFalse 成为真实 `goto`/条件分支，已知函数调用成为直接生成的 C++ 函数调用。操作数槽是有限大小的原生局部容器，不是虚拟指令流。稳定端口经过静态检查后以 dense slot 表示，实参按源给定数组先完成求值，再按 edges 接到目标的参数槽。未选择分支不执行。静态不可达区域不生成运行代码，但全部指令仍检查支持范围，不能借死分支隐藏未支持的特性。

通用值的记录/集合/文本/单元等表示使用共用 `Value`（不可变容器快照）；整型加减乘除余和关系比较直接生成固定 `checked_binary` 调用，GCC 可内联其共同精确类型、宽整数、除零和溢出规则，不经过动态 primitive args vector/switch。其它内置纯原语调用与 VM 共用的、无解释循环的 `src/value_ops.cpp`。常量池在原生入口加载时构造，执行不重新解析源图；签名元数据只包含稳定函数/端口/局部身份、类型式/退出原因，`Program::Function::code` **始终为空**，由生成的 C++ 函数体负责执行。该元数据与静态 native function pointer table 共同支持闭包的间接机器码调用，无须找名字或执行字节码。

直接和间接调用都在原生 C++ 调用栈上，frame admission 与 VM 使用共同 `TypeSpec`、`TypeBindings`、`matches_type`，包括泛型实参推断的运行值检查、返回值检查。闭包对已有绑定的捕获使用同一 Heap binding handle（别名共享）；非本地捕获分配自己的 binding cell，闭包携带固定签名程序身份/target/捕获端口。调用闭包从生成的函数表取已知机器码目标而不重新解析或解释函数体。`alloc/read/write` 按同样 Heap 原语执行。闭包值不能冒充可重新导入的普通 JSON；独立 ELF 公共 JSON 边界遵守同一 transport 规则。

构建时 AOT 只链接生成 C++、`json.cpp`、`heap.cpp`、`value_ops.cpp`（标准 C++/系统动态运行库）；不链接 `vm.cpp`、`scheduler.cpp` 或 frontend lowerer。`-ffunction-sections -fdata-sections -Wl,--gc-sections` 清理未使用的辅助代码。用完全独立进程 `./artifact '{"port":value}' [budget]` 运行，输出一行 JSON。编译临时目录位于输出父目录，成功后检验 ELF magic、class、machine、endian、可执行权限与入口地址匹配当前宿主，再以新硬链接发布；已有文件拒绝覆盖。

## 现有边界（避免假称完整原生 VR）

- 支持同步 i64/bool/text/unit、list/record、bind/unbind、稳定端口、条件/循环/短路、静态函数与递归、泛型检查与擦除执行、闭包捕获与间接调用、本地堆数据格及多退出原因。
- 不支持 AOT 中 scheduler primitive / emit / wait / spawn / join / 跨共享格原子事务；收到这些 checked IR 指令或原语，`E_UNSUPPORTED` 且不产 ELF。不是回退到解释器。它们可由原生 VM/调度器运行的范围另行验证。
- AOT 使用本机调用栈，默认限制 256 frame（编译时可进一步减小）；VM 默认 65,536 显式 continuation frame。对照深递归时须显式设置相同 frame bound；不可宣称 10,001 层 VM 已等价变为 10,001 层 C++ 原生栈。每一 dispatch 的 budget tick 与 VM 同一 checked IR，错误源路径及已消费 steps 对照；Python AST 的计数不是同一资源度量。
- 本机同步 Heap 当前沿用最多 2,000,000 对象资源边界和共享值度量（2,000,000 value nodes / 64 MiB logical bytes / 192 value depth）；本机独立同步 artifact 终止释放其 Heap，不宣称长期并发 GC、暂停/恢复、热版本或远端幂等执行已 AOT 化。解释器/调度器有独立原型。
- artifact receipt 的 `timing_ns.load_args` 包括进程入口内部 signature/constant pool 初始化与 JSON 参数解析、dense 参数形成；`timing_ns.execute` 包括本机函数进入时类型检查及生成代码执行，输出序列化不计入。外部进程启动/加载动态库时间应独立使用墙钟观测；AOT 编译耗时不计入程序执行。
- frontend 有源图/IR逻辑规模界限，AOT 另限制操作数槽和 native frame；当前尚未为所有可能的超大合法源图建立独立生成代码大小、GCC 编译内存/时间的完整预算。真实大型软件还需要独立模块/增量编译；不宣称任意接近 frontend 上限的巨图都能安全或高效地一次性编译。

## 可重复验证

```sh
make
python -m unittest discover -s tests -p test_aot.py -v
./build/bind compile examples/aot_sync.json /tmp/bind-demo-new
/tmp/bind-demo-new '{"mode":3,"a":6,"b":4,"label":"😀é"}'
readelf -h /tmp/bind-demo-new
nm -C /tmp/bind-demo-new | grep bind_aot_fn_
objdump -d -C /tmp/bind-demo-new > /tmp/bind-demo-disassembly.txt
```

`examples/aot_sync.json` 同一张图分别通过 frozen Python reference、C++ lowered VM 和实际 ELF；测试覆盖真实复合值、UTF-8、泛型、闭包退出创建者后捕获修改、递归、重绑定、短路和错误。AOT/VM 比较值和精确 code/path/steps；Python 仅与本机两种路径比较业务值/实际错误代码（不同执行计数规则）。另外测试旧 frozen `legacy_closures.json` 不重写式复编、frame/step边界、外部类型错误、机器码符号/无VM、非法 scheduler 图拒绝及既有文件不覆盖。

已实际运行完整 AOT 测试组7项通过（79.478 s，包含三次真实 g++ artifact 构建）；同图16组输入的12组正常结果、4组真实陷阱三端一致，VM/AOT陷阱还匹配 source path 和 steps。旧 frozen `legacy_closures.json` 用最新路径编成独立 ELF，返回 `{before:16,after:26}`，139 steps、peak_frames 6。曾在并行构建中的早期 artifact 观察到继承版本闭包 SIGSEGV，该旧 artifact 不宣称通过；最新全新编译的独立 driver 和 CLI 回归中未再出现。最终发行冻结应统一重新构建并复测。

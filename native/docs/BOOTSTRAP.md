# 最小可重复自编译闭环

这不是完整 Bind 编译器自举，也不是本机 ELF 自编译。它是实际使用 Bind JSON 编写的单函数字节码 lowerer，足以编译**自己的精确源码**。允许的 mini source 子集是一个 main(source:any) 定义，常量、引用、局部绑定/解除、列表、有限共享原语、结构化 once/keep 与 end；不包括函数调用、闭包、异步、泛型定义、完整类型推导或独立的全语言静态检查。

## 复现

在项目根：

    make
    make bootstrap BOOTSTRAP_OUTPUT=build/proof-new

如果要实际 AOT 编译这个 Bind 编译器本身：

    make bootstrap BOOTSTRAP_OUTPUT=build/proof-aot-new BOOTSTRAP_FLAGS=--try-aot

输出目录必须不存在，避免覆盖旧实验。脚本只负责调用原生二进制、写入 JSON 运输输入/产物、计算 SHA256 和独立预期；Python 不负责 lower/execution。

## 路径

1. Stage 0：C++ frontend 对 examples/bootstrap_compiler.json 做验证和 lower；C++ native VM 执行该编译器程序，输入是该程序自身同一 JSON AST。
2. Bind 编译器使用真实 bind/循环、列表工作栈遍历 AST，生成数字 opcode（stack push/load/store/prim/pack/branch/return、局部槽）、显式控制标签和密集符号槽；没有输出源码或 C 字符串作为结果。
3. Stage 1 字节码由 build/bind-mini-run 独立 ELF 执行，再次接受同一 compiler JSON AST，产生 Stage 2 字节码。此执行器不调用 frontend lower 或主 VM，也没有把源码 AST 当作指令直接解释；与原生运行时共享精确 Value/primitive/JSON 边界。
4. 对比两份规范化字节码 SHA256，要求完全同字节。Stage 2 再编译外部 mini source 示例并实际运行；修改循环增量后，产物及输出必须随之改变。与同源码 stage0 VM 和独立算术预期交叉核对。
5. 可选：由 stage0 真实 AOT 编译 Bind 编译器自身为 standalone ELF，运行其编译同一源码并对比三份产物，仍属于 stage0 C++ 提供的机器码生成，不冒称 compiler 自身已有 ELF emit/linking 能力。

现阶段缺口：独立源码语法/资源诊断的全覆盖、定义间链接和泛型/闭包 lower、编译器本身的多模块解析与类型检查、目标机器 IR/ABI、原生对象及链接器、自生 stage2 可执行文件、运行时完整功能。mini 执行器只验证本方案所定义的数值字节码格式与运行时边界，不能替代全语言 checker。

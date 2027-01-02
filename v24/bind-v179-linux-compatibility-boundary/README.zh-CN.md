# Linux 内核能转成 Bind 吗？真实边界（V179）

**还不能把完整 Linux 内核转换为 Bind、完整链接并启动。** 这次不是再拿普通小型 C 例子推测，而是从 Linux 官方历史归档取出原始 Linux 0.12，按实际 32 位 GNU C 目标验证当前入口。

## 真正读到了什么

原始归档：[kernel.org Linux 0.12](https://www.kernel.org/pub/linux/kernel/Historic/old-versions/linux-0.12.tar.gz)，实际本次下载 SHA-256 为 `302436edd2542dbe4ae082a618c5908a0a4bcd26f0319c8409c8d5a92b3761ee`。117 个文件原始字节校验前后一致。这里不存放、不修改、不重新发布上游源码、汇编或原始 AST。

| 原文件 | 实际 GCC 14.2 检查 | 现有统一 Bind 转换 |
|---|---|---|
| kernel/mktime.c | 原始 GNU89/i386 单文件汇编生成成功；AST 12,098 B | E_FOREIGN_DIALECT |
| fs/select.c（278 行） | 原始 GNU89/i386 单文件汇编生成成功；AST 220,150 B，2,669 个 dump 节点（包含头文件内联内容） | E_FOREIGN_DIALECT |
| fs/bitmap.c（169 行） | AST 158,268 B 可产生，但现代 GCC 后端两处原 inline asm 约束拒绝，不能宣称编译完成 | E_FOREIGN_DIALECT |

本次 GCC 编译器调用使用 `-std=gnu89 -m32 -ffreestanding -nostdinc -I<original-source>/include -fdump-tree-original-raw=<new-file> -S`。这是编译器实验，不是完整历史内核构建过程；只生成独立汇编和 AST，没有执行内核。实际预定义宏显示指针、int、long 都为 4 字节，目标 i386、非 hosted。未忽略原警告或修改旧汇编约束。

现有统一 C→Bind 入口按真实声明 `--source-dialect gnu89 --source-abi ilp32-signed-char` 对三个文件立即拒绝：

> E_FOREIGN_DIALECT: automatic C selection requires explicit c11 and lp64-signed-char; ABI/dialect never inferred

最新多 TU 清单 helper 也真实拒绝此配置。没有生成 Bind 图，没有工作区或业务批准；并非把 32 位 long 错当成 64 位后悄悄转换。此前 kernel_mktime 的历史定制 i386 单点转换与替换执行仍是历史独立成果，不等于当前通用入口支持它。

## 为什么这不是一个“让 AST 多读几种语法”的小问题

真实 fs/select.c 的 GCC dump 包含 31 个 asm_expr、91 个 indirect_ref、84 个 component_ref、38 个 call_expr（计数包括头内联及各函数段）。AST 可解析只证明 C 编译器认识代码；Bind 还必须保留计算、地址、调用及效果语义。

通用下一阶段按先后应完成：

1. **编译输入和 ABI**：明确区分 GNU89/GNU11、ILP32/LP64、目标架构、整型提升、符号扩展、宏和构建配置，实际与原 GCC/Clang AST 和编译结果对照。不能通过删 flags 来假装原语义不变。
2. **内存和效果**：结构体布局、对象生命周期、指针/别名、volatile、位操作，以及准确标记外部函数和内联汇编副作用；不能把它们当普通纯函数或无操作。
3. **真实项目链接**：多目录头依赖/生成头、明确调用与符号、内核目标链接、架构专用部分。源/独立 IR/原 C 测试逐层证明，而不是凭一次 AST 成功推出内核可运行。

较新的 Linux 同样不是当前 helper 的普通 C11 相邻源文件配置：[Linux programming language](https://docs.kernel.org/6.6/process/programming-language.html) 说明 GNU11 扩展，[Kbuild Makefiles](https://docs.kernel.org/6.10/kbuild/makefiles.html) 说明配置和实际编译参数参与构建。对于来自构建数据库的未知命令，Bind 仍必须明确拒绝，不执行任意 shell 指令。

这个审查不增加任何语言 profile，不更改已发布原生后端、权限或正式工具集，也没有声称支持任意 GNU C。下一步以独立原创通用系统算法逐项扩大真实语义能力，不把上游 GPL 代码复制进 Bind。

[后续真实小闭包 sys_dup → dupfd](DUPFD-NEXT.zh-CN.md)：原 i386 文件重新实际编译逐字同旧证据；正式入口按正确 GNU89/ILP32 继续拒绝，完整内核启动未实现。

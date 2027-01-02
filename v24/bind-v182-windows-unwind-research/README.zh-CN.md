# Windows x64 栈展开：初次 COFF 缺口的有限结构修复

[上一轮真实跨目标对象](../bind-v181-cross-platform-boundary/README.zh-CN.md) 已能生成 Windows AMD64 COFF 和实验 PE32+ DLL，但其异常目录没有信息。由于非叶根函数实际调用子函数、保存非易失寄存器并修改 RSP，不能把最初对象当成合格 Windows 栈展开 ABI。

这次仍使用同一个真实 checked Bind IR 与原 LLVM lowering（SHA 13792794087677c6245031f98b3b7397e296e3a284796382f1c8fddfa7fc4e41），没有改业务程序、原语言语义、正式安装或目标 carrier。

## 由真实 LLVM 自动生成，而不是手写 unwind 表

LLVM 19.1.7 的官方 [LangRef](https://releases.llvm.org/19.1.0/docs/LangRef.html) 定义了 uwtable(async)，公共 C API 可以把它加到已有函数；其作用是要求产生与机器指令对应的 unwind 信息。参见微软 [x64 exception handling](https://learn.microsoft.com/en-us/cpp/build/exception-handling-x64)。

这次对原四个定义添加该属性，去除 LLVM 自己打印的属性声明及注释后，优化前的 LLVM 规范化 IR 与原版逐字相同。使用同一个固定 LLVM 共享库的真实 Windows x64 target-machine，实际生成 O0、O2 COFF；再经本机 GNU PE target linker 真实链接两份无入口、无 SDK/CRT 依赖的实验 DLL。没有人工拼接 .pdata 或 .xdata。

| 实际输出 | 真实机器结构证据 |
|---|---|
| O0 | 4 个有栈框的真实函数，4 条 RUNTIME_FUNCTION；栈分配 88/104/80/136 字节，unwind code 与实际 prologue 对应 |
| O2 | 真实非叶根函数，1 条 RUNTIME_FUNCTION；保存 RSI、RDI，再分配 40 字节。本轮 O2 .text 与此前无 unwind 对象逐字节相同。另一个保留的真正叶函数无栈变化、调用或非易失寄存器修改，不需要表。 |

## 独立结构审查

不是只判断段名存在。独立脚本从真实 COFF、链接后的 PE 原始字节解析重定位、RVA、函数范围与 UNWIND_INFO；验证 .xdata 版本、码序、实际 prologue 指令结束位置、分配大小及保存寄存器。GNU objdump 独立解码与链接机器字节逐个一致。实际有限控制流检查覆盖 556 个可达机器指令、13 个返回点和 4 个调用点，检查栈恢复、正常直接调用目标、调用时对齐和 shadow 空间；本样例直接栈写不覆盖已保存寄存器。

两优化级分别拒绝错误 unwind code 偏移、错误栈分配、缺失异常目录、非函数起始地址的表记录，共 8 个内存中变造对照；此外真实上一轮缺表 COFF 和 PE 也被拒绝。没有修改真实原产物，没有绕过任何检查。

**这是原有限对象的结构验证，不是 Windows 系统运行验证。** 尚未在 Windows 上执行普通调用者，没有调用真实 RtlVirtualUnwind，没有系统异常或异步展开实测，也没有任意复杂 unwind 编码、栈帧、SEH/C++ 异常、安全缓解措施、Windows SDK 或所有指针别名语义的通用证明。不能宣称生产 Windows ABI 或完整平台工具链成熟。下一步需在真实 Windows 合法测试环境补原 C 调用与 OS unwind 验证，再考虑纳入正式平台后端。

## 可复查的研究源码

- [emit_unwind.py](emit_unwind.py)：只认实际原 lowering 的精确 SHA 和固定 LLVM 19.1.7，在隔离目录用真实 LLVM API 发射表；不提供任意 IR 接入或正式授权。
- [audit_unwind.py](audit_unwind.py)：有限的独立结构检查器，只接受本次已证函数形态与 unwind 编码。不是通用机器验证器或 Windows unwinder。

需先按上一轮真实原 C→Bind→checked IR→原 lowering 得到精确 input.ll，在新空实验目录复制发射脚本与该原输入，分别执行 python3 -B emit_unwind.py O0 和 O2；再用 GNU ld 的 i386pep emulation 在各自产出目录链接无入口实验 DLL。独立检查器复制到另一新目录，接受生成目录与上一轮真正无 unwind 的对象目录两个显式参数。不要自造假输入 SHA、复制旧权限或把它当作普通 bind compile 的已安装目标选项。

本目录不公开原 IR、对象、DLL、原始诊断、私有证据或已安装工具，只提供原创有限研究代码和能力边界。

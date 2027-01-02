# Windows / ARM Linux / Android：真实目标对象与现状边界

Bind 目前还不是通用 Windows、Android 开发工具链。本次从一个普通、原创、闭合的三函数 [结算程序](examples/settlement.c) 出发，测试目标机器码到底能走多远，而不是只改变文件标签。

## 从 C 到真实目标机器码

1. 使用以前实际验证的 C 兼容入口把 C 转成 Bind（源语言明确是 C11 LP64，不猜 ABI），再用原 identity map 精确反向 C。普通业务代码没有平台 API、指针或外部效果。
2. 对实际原 transport 取得原 core 的独立 checked IR（schema1），23 条原指令与原 lowering witness 逐一相符。沿用未修改的已有 LLVM lowering，没有创建假工作区、业务批准或新的 language profile。这是已有源检查下的研究产物，不是正式 Bind compile 新目标选项。
3. 使用本机已有的固定 LLVM 19.1.7 target-machine、显式目标 triple 和真实数据布局执行 O2，优化前后都由 LLVM verify；调用原目标机器码生成器，另检查真实 ELF/COFF machine 字段，并解码输出的每一条 .text 指令。

| 真实目标 | 生成结果 | 执行或链接状态 |
|---|---|---|
| Linux x86-64 | ELF64，EM_X86_64，1080 B，174 条解码指令 | 同一对象实际 Linux x64 链接执行 |
| Windows x86-64 GNU | AMD64 COFF 0x8664，921 B，172 条解码指令 | 实际 GNU PE 链接成无入口的实验 DLL，未运行 |
| Linux AArch64 | ELF64，EM_AARCH64，1192 B，143 条解码指令 | 对象生成成功，未交叉链接/运行 |
| Android AArch64 API21 | ELF64，EM_AARCH64，1192 B，143 条解码指令 | 对象生成成功，未 NDK 链接/运行 |

Android 与 Linux AArch64 的本例目标对象逐字节相同，因为这是无系统调用的纯计算；LLVM IR 的目标声明不同。**相同对象不能证明 Android API 兼容或真实 APK/NDK 构建已经支持。** 官方 [Android NDK ABI 规范](https://developer.android.com/ndk/guides/abis) 还有平台专用约定，例如 AArch64 的 x18 保留。本次该对象未使用 x18，但未完成通用后端保留寄存器或 NDK 运行验证。

Windows 实验 DLL 实际是 PE32+、AMD64、无入口、唯一导出根函数，不链接任何 Windows SDK/CRT 进口依赖。**它没有 Windows x64 非叶函数所需的已验证 unwind 信息：该 PE 的异常目录为空，代码修改栈，因此不能作为常规生产 Windows ABI 来承诺。** 仍需正常 Windows C 调用者、真实调用约定/栈与 unwind 审查及运行验证；没有在 Windows 上执行它。 参见微软官方 [x64 exception handling](https://learn.microsoft.com/en-us/cpp/build/exception-handling-x64)。

Linux x86-64 同一研究对象确实对 24 个定义域内输入通过 C 原始执行、C 反向执行、Bind 源执行、独立 checked IR 和原生机器函数的值对照；原生燃料与 Bind 步数也一致。额外四项溢出/预算控制匹配错误状态并保持结果缓冲未修改，未执行原 C 未定义行为。这是 Linux x64 单个任务的实际运行，不是异架构运行。

## 为什么 C 源本身也不能直接换个目标

在两个此前验证过的三 TU 反向 C 项目（保护分支计费、固定数组库存）上，本次使用真实 libclang19 对四个目标分别解析六个编译单元，共 24 次目标语义检查。原文件字节未改。

- Linux x86-64、Linux AArch64、Android AArch64 的 long 是 8 字节，库存样例 struct Bin 是 80 字节。
- Windows x86-64 是 LLP64，long 只有 4 字节，该结构真实变成 40 字节；不能把原 LP64 C 代码、来源 map 和数据布局当作 Windows 上等价。
- 四目标指针宽度均为 64 位，但这并不意味着所有 C 类型和调用 ABI 相同。

上述是实际目标 AST 和布局结果，不是 C 目标编译器产生的 Windows/Android 多文件对象。环境没有可用 clang CLI、LLD、ARM 交叉链接器或 Android SDK/NDK，实际使用的是既有 LLVM/libclang 共享库。没有安装新工具。

## 如何复查当前有限实验

先在适用、已验证的 C 转换工具中使用现有入口（不是普通公开本机学习版的额外权限）：

```sh
BIND=/path/to/exact-reviewed-c-adapter/bind
"$BIND" translate-language --from c --to bind --standard bind-0.1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --entry settlement --source /path/to/settlement.c \
  --target-package App.PlatformSettlement --target-version 1 \
  --output imported.json
```

按 [C 自动选择说明](../bind-v177-c-auto-selection/README.zh-CN.md) 使用原 map 和明确 ABI 反向。程序 C 参数顺序与反向命名投影可能不同，必须使用检查过的参数身份映射，不能猜顺序。

[research_emit.py](research_emit.py) 是本次隔离实验的实际发射脚本，**只接收原 checked lowering 的精确 input.ll SHA-256** 13792794087677c6245031f98b3b7397e296e3a284796382f1c8fddfa7fc4e41 和固定 libLLVM 19.1.7。它不提供任意 IR 输入、正式工程编译、权限或平台 SDK。需由原工具真实生成且重新核验对应 IR；本目录不发布对象、DLL 或私有程序证据，更不能用自造相同字段代替原检查。首次双 return 版本由原 lowering 明确拒绝不可达指令；本次使用的是另一个实际原始源码中单一返回的分支形式，未放宽原 lowering。

因此当前能确认的是：一个有真实原始图和原 checked IR 的程序，可以经现有 LLVM target machine 产生这几种真正的对象。跨目标工程入口、通用语言数据 ABI、正式 Windows unwind、AArch64/Android 真实链接运行和 SDK 接入仍是独立下一阶段，不是已经成熟的平台支持。

**后续实测：** [Windows 栈展开结构修复](../bind-v182-windows-unwind-research/README.zh-CN.md)已在同一实验 IR 上由 LLVM 自动生成 .pdata/.xdata，并独立核对 O0/O2 实际机器栈帧；仍没有 Windows 系统实际运行或系统展开器验证。上文初版的缺陷是当时真实结果。

# 32 位 C 值语义：独立研究原型（非正式转换入口）

上一轮对真实 Linux 0.12 的检查表明，GNU89 / i386 不能直接套用现有 C11 / LP64 路线。新的严格通用值语义实验不使用旧 Linux 的源码，也不改变现有公开或正式的 C adapter。

这次使用原创 [quota.c](examples/quota.c)，13 个普通纯函数，内容是块数计算、额度、位掩码、序号、整数提升、移位和检查型整数运算。输入/输出是 32 位整数，函数之间没有内核指针、地址或外部效果。

## 原型做了什么

原 Bind 固定宽度适配器的整数提升规则已可描述 ILP32；但其入口和反向工具原先固定 LP64。这里仅研究原 C AST→typed Bind→反向 C 的有限 32 位值映射：

- int / long / pointer 的真实 i386 大小为 4 字节，long long 为 8 字节。原 C 和反向均以 GCC 14.2 的实际 `-m32 -std=gnu89 -ffreestanding` 编译为 ELF32，而不是拿 64 位编译结果替代。
- 原 `c_integer_promotion` 的整数 rank、通常算术转换和 typed IR 原语复用；不新增语言底层规则。研究 map 明确标记 ILP32，不与现有 LP64 map 混用。
- [bridge-ilp32-research.patch](bridge-ilp32-research.patch) 记录原型的最小内部配置差异，基于原固定宽度 bridge 的 SHA-256 `ad2e6ef9ccef71a519dd43cedcb33da322a736c2bfb176e5b5e8f69e66751f17`。这不是可单独安装的通用 adapter；原方案的入口仍拒绝 ILP32。
- [bind_checked_width.h](examples/bind_checked_width.h) 是该样例用到的窄反向 helper：不用目标不支持的 `__int128`，明确检查溢出/除零/移位次数，带 i386 类型大小与符号行为断言。它不是原 LP64 helper 的通用替代，绝不能覆盖已有安装的该文件。
- [freestanding/limits.h](examples/freestanding/limits.h) 是本实验明确的三项编译器常量测试夹具（非 libc 或完整标准头），原因是执行环境缺 i386 libc 开发头。这个实验使用 GCC 自身的 freestanding stdint/stdbool，而非假称已有完整 i386 用户态库。

原型外层独立审查限制所有实际图数值类型为 i32/u32，拒绝 signed left shift、64 位图、指针以及未实现的反向 helper。它没有公开生产入口，不能转换任意 GNU C。

## 本次实际证据

- 原 C AST→13 定义 Bind graph →原正式核心检查（无外部效果）→独立 schema4 checked IR。
- 反向自然 C 后按同一研究 ABI 和原 map 精确重新导入，图和身份 map 完全一致。
- 107 个定义域内输入，原 Bind 源执行、独立 checked IR 执行合计 214 次，全部与独立数学预期相同。
- 6 个不合法边界各在源、IR 拒绝，共 12 次：有符号正/负加法溢出、最小整数除 -1、除零、无符号左移和有符号右移次数达到 32。没有执行原 C 的未定义行为。
- 独立 guard 实际拒绝4个类别：signed left shift、64 位、指针、反向 helper 未实现。
- 原 C 与反向 C 均真实编译、链接成 i386 ELF32 静态可执行文件；但本机对两个 ELF32 的实际启动均返回 errno 8（Exec format error）。**i386 C 原/反向运行对照没有通过，也没有借 x86-64 结果冒充。** 这是当前剩余的验证阻塞，不能把这次原型称为 i386 运行成功。

这只是通用32位值语义研究，不支持任意宏、指针/别名、内存布局、外部 ABI 或内联汇编。原 Linux 内核完整转换、链接和启动未完成。下一步应在能真实运行 i386 的合法测试环境补完整三路运行对照，再评估把目标事实验证、窄 reverse helper 和独立 admission 接入已有正式转换器，不直接开放 ABI 枚举。

[独立窄 GNU89/ILP32 纯值 CLI](ILP32-VALUE-CLI.zh-CN.md) 后续严格复建与真实核验：原与反向 C 的 ELF32 对象及新12条 Source/IR 实际通过，未原生执行或正式注册。

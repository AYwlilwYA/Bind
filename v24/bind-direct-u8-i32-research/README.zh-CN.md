# 直接 AMD64 固定宽度整数对象（研究扩展）

Bind 语言标准仍为 0.1。这两个自有源码文件是原有 V93 无运行时标量对象研究的独立补充，保留现有正式工具与托管原生执行不变。它们不安装新的 CLI 命令、不替换核心，也不迁移任何业务工程。

## 实际已验证

一份独立自编的普通 Bind 图具有两个函数、七个有稳定 ID 的参数（u8、i32、u32、i64、u64、bool、u8）、反序命名调用边、真实条件局部变量重绑定和汇合，以及 select 和整数转换。原 V37 实际检查、翻译、独立 checked IR 验证之后，此扩展真正生成 Linux AMD64 ET_REL 对象。实际机器对象具有两个已定义的函数、1 个内部 PC32 调用重定位、无未定义符号、无可执行栈，实际代码 1,914 字节，静态内部栈上界 336 字节。不是翻译成 C 后执行，也没有共享整数内核或解释器回退。独立测试调用者由 GCC 编译，仅用于验证输入/输出与记录；测试入口汇编使用 Linux write/exit 系统调用，生成的 Bind 函数本身不需要宿主运行时、libc 或系统调用。

| 实际测试 | 数量 | 结果 |
|---|---:|---|
| 真/假分支完整调用 | 2 | 原 source、独立 IR 与直接机器对象的完整结果分别 29、26；消耗 fuel 31、30 与原实际步骤精确一致；source/IR 峰值 2 帧 |
| 不规范 i32 高字、u8 高位及布尔载体 | 3 | 实际 status=3；输出哨兵和 fuel 未改变 |
| 初始 fuel 为 0、1、8 | 3 | 实际 status=2；输出哨兵未改变，剩余 fuel 为 0 |

后六项是同一个生成对象的实际直接调用保护测试，不是六个 Bind 业务测试或六个 checked IR 执行。没有新 Store、Gate、业务批准或发布权威。此前真实 Linux 上的 BCD 研究中，8 项原生验证使用的是另外的原托管整数内核；此处直接机器对象仅为自有合成程序，不宣称已有直接 BCD 原生执行证据。

## 七个整数操作的直接原生边界（后续实际）

在另一份自有普通 Bind 图中，七个独立小函数经一个按显式数字标签选择的入口调用。真实原 check/translate/check-ir 全部通过；新生成的 AMD64 ET_REL 对象有 8 个函数、96 条 checked 指令、7 个内部 PC32 调用重定位、4,896 字节实际机器代码，静态内部栈上界 192 字节，无未定义符号或可执行栈。用独立无 libc 测试调用者链接，一次实际 ELF 调用共核对 14 条独立预先规定的源输入、状态及完整输出载体。

| 实际边界 | 成功 | 拒绝 |
|---|---:|---:|
| u8 checked 加法 | 1 | 1 溢出 |
| i32 checked 除法 / 求余 | 2 | 1 溢出、1 除零 |
| u8 移位 | 1 | 2 越界 |
| i32→u8 checked / wrap | 2 | 1 溢出 |
| i32 checked 加法 | 1 | 1 溢出 |

7 个成功值依输入顺序为 255、-3、0、2、255、255、0。7 个拒绝均没有改写输出哨兵；每例初始 fuel 15,000,000，实际消耗分别为 13、10、14、14、17、21、25、22、22、24、27、31、34、37，合计 311。该表最初记录实际直接原生调用结果。随后同一份自有图和同一批 14 项预冻结输入又完成原 source 与独立 checked IR 的实际运行对照，共 28 次原执行。三路径的 7 项成功值和 7 项失败类别一致（4 个 E_OVERFLOW、1 个 E_DIV_ZERO、2 个 E_BOUNDS 对应直接原生状态码），每例原 source/IR 步数均与直接原生实际 fuel 消耗一致，单路径合计 311。成功例原 source/IR 峰值均为 2 帧；失败例原回执不提供峰值，不推定其数值。失败例原 source/IR 的诊断码和路径一致，直接原生另外以状态码和未改写的输出哨兵验证失败，不把哨兵当作原回执的返回值。此前混合调用的 2 个成功结果也各有完整三路径运行对照。aggregate/ 中是自有图、独立事前输入/预期与独立测试调用者；同一 examples/start.S 可复用。未覆盖所有数学组合、任意外部 C ABI 或整个 Linux。TEST-PLAN.json 仍是更广泛的独立事前数学控制计划，其中未逐项验证的条件不应称为已通过。


## 源码用途与 ABI 边界

需要已有并独立核验的精确原工具包和九项源码依赖，原有 V37 核心身份由脚本固定验证。仅输出新文件到工具包外的空目录。生成器只接受原 core 已独立验证的 canonical schema5 checked IR，纯整数/布尔、单 value 退出、无 import/constraint/atomic/generic/effect、无递归，受原 CFG、栈、fuel 和稳定 PortID 约束。

原实验内部载体 ABI：SysV AMD64 下 `uint32_t status(uint64_t* out, uint32_t* fuel, uint64_t carriers...)`，按 manifest 的稳定 PortID 顺序。u8/i32/u32/Bool 必须用规范零扩展载体；i32 的负数在低32位保留二补码，不能传有符号扩展的高字。out/fuel 必须是存活、对齐、可写且不重叠的独立内存单元，调用者负责其有效性。失败时不写出值，但 fuel 可消耗。状态码：0 成功、1 溢出、2 fuel 耗尽、3 参数载体异常、4 除零、5 移位超界。不是直接将任意 C 函数签名转换为可调用 ABI，也不代表支持内核 kbuild、链接或启动。

examples/ 包含实际使用的自有 mixed-source.json、预冻结 MIXED-CASES.json 以及独立的 caller.c/start.S。aggregate/ 可按同样方式独立形成 checked IR 和机器对象、使用自己的 caller.c 与共享 examples/start.S；其 CASES.json 仍是事前输入和预期文件，不是已执行回执。重现时先通过 exact 原 V37 check、translate 和独立 check-ir，保留真实 translate 返回的 canonical ir（UTF-8 JSON，无额外换行，键排序、紧凑 separators、ensure_ascii:false）；用其真实 SHA-256 调用本目录 freestanding_emit.py 的 --kit、--ir、--expect-ir-sha、--output、--manifest。不要手工改 IR 或替换校验。原实际 test caller 的 entry.h 由新 manifest 的 entry 对应 symbols[entry].symbol 生成，不能猜符号或使用历史权威。GCC/assembler/linker 只编译测试调用者而非生成 Bind 程序；测试采用 -ffreestanding、-fno-stack-protector、-fno-pie、-mno-red-zone、-mno-sse、-mno-sse2、-mno-mmx 与静态无 libc 链接，生成物有独立 ELF/符号/重定位审计。在新的工具环境重新执行前，应验证原工具与实际机器对象身份。本文源文件是研究复用材料，不是新的独立安装包或跨平台性能保证。

原 MITNC 许可与 Bind 0.1 标准不变。仅发布自有源码和自有合成输入计划，不提供私有运行记录、第三方原 C/派生图、目标文件、ELF、批准或 Store。

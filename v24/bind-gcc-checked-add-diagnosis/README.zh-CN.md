# 为什么此例 Bind 优化对象比 GCC 大 117 字节？

同一[有保护的 C/GCC 对照](../bind-gcc-checked-constant-research/README.zh-CN.md)，
重新用原确切 C 源和原 GCC 参数 -std=c11 -O2 -fPIC -Wall -Wextra -Werror -c
生成对象；与原实际计时 C 对象 SHA256 d28c1f61… **逐字同**。
Bind 读取此前通过独立新审核的真实 O2 对象，不运行旧被拒对象。
原 LLVM O2 IR 也保持不变。

实际逐条解码的静态字节分区（所有字节无重叠）：

| 部分 | Bind | GCC | Bind-GCC |
|---|---:|---:|---:|
| 空/对齐/重叠载体检查（0x00至0x43） | 68 | 68 | 0 |
| 31组逐步燃料 load/check/branch/decrement/store | 466 | 433 | +33 |
| 其余算术、分支、返回、状态及对齐填充 | 139 | 55 | +84 |
| 合计 | 673 | 556 | +117 |

两者均只有一个实际函数、零直接 call；不是调用开销或 Bind
多做了燃料检查。31组全部保留，其中 Bind 有14组使用延伸寄存器
r9d（各一字节 REX），load/store/test 各多14B；GCC 的三字节
sub立即数每组比短寄存器 dec 大1B，部分抵消差距（Bind dec总76B，
GCC sub总93B），Bind 的25个长条件跳转比 GCC 的23个多8B；
两端燃料字节差最终33B。机器指令总数207对189，仍是静态计数，
并非动态硬件计数。

最大的可见差异是原 checked signed-i64 add 下沉：原逻辑将两个
值符号扩展到 i128，以宽结果边界判断溢出。实际优化后仍保留
i128 add、shl 和宽区间比较，机器出现 sar、adc、sbb、两个
64位大立即数、SHLD 等；GCC 对等 __builtin_add_overflow 三次
实际生成 add/jo：

- GCC pc0xd8 与0xdd：第一次 x+y；
- GCC pc0x1af 与0x1b4：重复和乘2；
- GCC pc0x1eb 与0x1f1：末尾+5。

Bind 首次宽整数路径 pc0xce开始，第二次pc0x1fd/0x20a开始，
末尾 pc0x254开始。GCC 的其余55B还包括11B对齐填充；84B差不
全是纯算术，状态路由也不同。因此只能确认具体代码尺寸差异，
不能精确把本轮约10.4%耗时差分摊给某条指令。

## 有证据支持的下一候选（未修改、未验收）

LLVM IR 已有标准 signed-add overflow intrinsic
llvm.sadd.with.overflow.i64，语义为精确低64位值与有符号溢出布尔。
对原受限的 i64 checked add，可研究用它替代手写 i128 扩展与区间检查，
保留原在每个真实IR操作之前的燃料扣除、同一错误路径、同一最终写out
时机和原独立 IR/ABI/ELF/机器审核。原 add/sub/mul/除法范围不能
混同扩展，其他类型/操作仍不动。现有 decoder 虽然结构上识别 jo/jno，
但原事实分析只依赖 ZF 对分支收窄，不能假装完整具备 OF 符号证明；
若候选出现新的机器语义/路径，必须用真实原审核和独立语义负控验证，
失败就拒绝，不能弱化检查。

实际可优先做独立原卡的窄 checked-add 候选，全值域数学等价及
原错误、燃料、边界记录一致，然后再新构建机器并测量真实配对。
不许合并31个volatile燃料步骤、删溢出/空指针/对齐/重叠检查、
跳 Gate、改变别名或写出策略。未声称候选已经优化成功。

count-machine.py 用固定SHA两对象核对所有真实指令连续地址、
准确识别每组 fuel load/test/je/decrement/store，并给出完整其余机器
操作。要复建 C 对象，从相应公开研究目录的 constant.c：

    gcc -std=c11 -O2 -fPIC -Wall -Wextra -Werror -c constant.c -o c-O2.o
    python3 -B count-machine.py --bind <实际已新审核的O2.o> --gcc c-O2.o

后续[窄 checked-add intrinsic 实际候选](../bind-llvm-checked-add-intrinsic-research/README.zh-CN.md)：全值域局部数学等价反例 UNSAT、原完整审核保持、新独立对象517B、146+5真实验证通过。上文是优化前真实诊断，不代表正式工具已切换。

# 一个相同有燃料/溢出保护的程序：Bind LLVM vs C GCC

用[公开常量计算图](../bind-llvm-constant-optimization-research/source.json)，
不是普通无边界检查的 C 与受保护 Bind 的不公平对照。两边使用相同
64位有符号 checked 加减、同一 AMD64 调用 ABI，31个正常路径 IR
步各自消耗1个燃料，可能在第10/24/29步溢出，失败不写输出，
空/错位/重叠载体也拒绝。原创 `constant.c` 按原实际 checked IR
逐指令在 C 加入独立 volatile 燃料 load/check/store，
`__builtin_add_overflow/sub_overflow` 避免 C signed UB；
允许 GCC 正常消去纯重复计算，但不省略可观察燃料步骤。

## 真实结果

Linux x86_64 云环境（报告 CPU Intel Xeon Platinum 8573C），
LLVM 19.1.7 / GCC Debian 14.2.0-19，GCC `-std=c11 -fPIC -O0/-O2`。
同一个 C harness 经同一函数指针 ABI 调用4个独立动态库，
先通过同146条独立数学 oracle 每档（24正常、21溢出、101预算），
并验证每档5个安全可表示的坏载体输入。实际总记录为
584条（4×146）和20条坏载体，全部一致；还实际逐个比对4096个
固定混合输入的状态/燃料/输出。每个测量为524288次调用，8轮交替，
每档中位数及全样本区间如下；未固定 CPU、这是一次本机短基准。

| 编译档 | 对象 .text B | 执行中位 ms | 全样本范围 ms |
|---|---:|---:|---:|
| Bind O0 | 2392 | 16.897 | 16.080–27.758 |
| GCC O0 | 2372 | 14.667 | 14.236–21.885 |
| Bind O2 | 673 | 5.126 | 5.030–5.536 |
| GCC O2 | 556 | 4.644 | 4.354–7.727 |

本例 GCC O2 对比 Bind O2 中位快约9.4%（Bind耗时高约10.4%），
GCC O0 也较快；Bind 两档中位耗时比约3.30，GCC约3.16。
两种同档对照均只有1/8轮 Bind 更快。不是全语言速度排名，不测
编译时长、普通未保护 C、其他类型或硬件。不把原 O2 拒绝的对象
当合格；使用已经重新生成并完整独立审核成功的新 O2 实体对象，
原独立524 O0 已实际准入对象保持只读。

## 复现

按[原 O0 小例](../bind-llvm-constant-optimization-research/README.zh-CN.md)
和[严格新 SHLD 审核](../bind-llvm-shld-audit-research/README.zh-CN.md)
先重新实际产生原 O0 及新已审计 O2。必须使用新 `fresh-audit/O2.o`
和真实该层 `NEW-AUDIT.json`，不能用原 rejected diagnostic 文件。
本脚本精确核对之前公开复验所对应机器对象、原 O0 清单、新实际
审计 SHA 和独立机器证明内容，再链接；如使用其他新审核源码、
机器对象或审计记录，需重新对应这组精确固定复验条件。

```sh
python3 -B verify.py \
  --bind-o0 <实际已接受O0.o> \
  --bind-o2 <实际 fresh-audit/O2.o> \
  --audit <实际新 NEW-AUDIT.json> \
  --output <新的外部result.json>
```

`constant.c` 是独立 C 实现；`bench.c` 是四档共用的 C 计时工具；
`verify.py` 先验证全部正确性和边界，通过才跑计时。输出保存每档
对象 SHA、长度、完整原始计时样本及中位数，临时构建物按本轮
生命周期释放，不改变任何真实原工具、已接受项目或对象。

[精确机器代码差距诊断](../bind-gcc-checked-add-diagnosis/README.zh-CN.md) 与[真实 checked-add 候选](../bind-llvm-checked-add-intrinsic-research/README.zh-CN.md)；旧基准保持不变。

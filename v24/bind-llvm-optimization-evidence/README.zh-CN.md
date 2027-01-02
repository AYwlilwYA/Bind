# Bind 现在真正做了哪些编译优化？

先说明边界：已实际合法物化的统一524源码工具支持受限 detached
LLVM O0/O1/O2/O3/Os。它不是525正规注册，也不是整个语言/任意大项目
都能编原生。下面不是照 LLVM 的功能表列愿望，而是核对真实对象、
机器栈证明、已存在的优化前后LLVM IR和原独立IR获得的结论。

| 优化 | 实际情况 |
|---|---|
| 函数内联 | 已证出现。真实524库存结算O0有6个机器函数、5处调用，O2剩3个函数、2处调用；不是所有调用都内联。 |
| 局部变量提升、减少栈临时值 | 已证出现。真实524这个程序机器栈上界612→104 B，原signed DAG实际前后IR另直接展示11处alloca→0。不是删除业务状态。 |
| 分支优化/控制流合并 | 已证基本块合并。原signed DAG前后IR无条件跳转22→2，动态业务分支仍存在。真实524结算机器条件跳转78→81，说明不能笼统说O2一定减少每类跳转。 |
| 常量传播、比较简化 | 原实际signed DAG中把栈中的常量0及原有比较链化为直接 `x < 1`，是真实传播/简化。未单独证明所有纯常量表达式的折叠。 |
| 公共子表达式消除（CSE） | 原实际signed DAG两条互斥路径共享一个fuel读取/比较，多余静态控制代码减少；仍有分别位于两个分支的相同扩展运算。没有通用CSE命中率或任意重复算式消除的实际测试。 |
| 恒真/恒假业务分支剪除、循环展开/向量化、跨模块LTO/PGO | 尚无本编译入口的独立实际证明，不将LLVM理论能力算作Bind已经验证的能力。 |

## 两类证据不要混淆

**当前真实524普通 detached 编译**，同一公开五函数结算源，原独立
checked IR SHA cb39613297ecc2d1ec74b9b041c61f12041b6b82878c0432525185759208f62f。
同一真实输入LLVM的SHA为
7dac17a3bfa937c0dc37fe841e6d215badebe0a4c072ced1f814a902f0ef5d22。
O0/O2真实对象，原机器指令数量950→464、.text 4267→1411 B，
机器栈612→104 B；五档实际 645 个小原生测试（结果、溢出、燃料、
坏载体及canary）完全相同。这里是具体输入下的机器码结构，不是
运行速度百分比。O2机器条件跳转更多但整体指令明显减少。

**原真实signed DAG优化前后诊断**（另一个真实V159样例，不是将
它谎称为上面的524同一个工程）：LLVM19.1.7的O2优化前后文本SHA
分别是82a51fd8e715e8d4e11e0d709af3adfaddc3f236f5fe1cc0206a7d8ac9776372
与4e5f8916d81a2f0773d49ef46a2ed1d5351eef4272a29bb817600fe440577112。
真实对象SHA bc6f2549860f7c6424f60ac2b8b468a4ead907ce03c9d7e12fcbf9b3fa3ce122
与原正常已验O2机器对象完全同字节，原最终manifest记录的build也
精确相同。原实际IR中3个定义/2次调用变为1个定义/0次调用；
11处alloca全部消失，原常量0加载、比较和布尔转换化为直接比较。
原宽整数的两个上下界比较与or化为一个带偏置的无符号比较，仍
保持 checked overflow 语义。原真实动态条件仍决定加或减。原
O2正常实测1750条及3个非法载体控制通过；这是原历史有限工程结果。
原优化前/后文本真实存在，但没有逐pass执行日志，不能根据这些
结果断言具体是哪一个命名pass独立完成修改。

## 用普通工具自己看

原公开例子及可验证步骤见仓库
[五档入口验证](../bind-llvm-unified-five-levels/README.zh-CN.md) 与
[结算图复现](../bind-llvm-checked-call-dag-research/README.zh-CN.md)。
使用已实际核验的统一524源工具、原真实Core attestation及公开
示例生成的 `source.json`，在独立新输出目录：
```sh
"$CLI" project source-local compile --source "$SRC" --attestation "$ATT" \
  --attestation-sha256 "$ATT_SHA" -O 0 --target x86_64 -o "$WORK/O0.o"
"$CLI" project source-local compile --source "$SRC" --attestation "$ATT" \
  --attestation-sha256 "$ATT_SHA" -O 2 --target x86_64 -o "$WORK/O2.o"
objdump -dw --section=.text "$WORK/O0.o"
objdump -dw --section=.text "$WORK/O2.o"
```
检查各自manifest的真实对象SHA、原独立checked IR、Machine Stack
Proof及优化前/后LLVM验证标记。普通 detached 命令仅输出对象和
manifest，不保证保存临时LLVM文本或逐pass日志。不能为了优化
关掉原fuel、溢出、类型、Host/ABI或独立规则门禁。

后续应优先补普通可审计的优化报告和同负载长期验证，而不是用
理论pass列表代替实测。原正规525 setup保护HOLD与本说明无关；
未做新注册或增加源码身份。

后续真实常量、重复表达式与恒定分支例子见[当前机器审核缺口](../bind-llvm-constant-optimization-research/README.zh-CN.md)：实际 optimizer 已生成具体优化，但原 O2 最终机器审核拒绝 SHLD，未执行，不计为 O2 成功。

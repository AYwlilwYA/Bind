# 统一524独立源码入口：实际 LLVM 五档对象验证

这不是525正式注册、对任意Bind图的原生能力证明或运行速度比较。
在已经合法物化并核验的统一524独立source-only CLI上，使用原真实
Core attestation，普通 detached `project source-local compile` 路径，
对公开自有五函数库存结算图补齐O1/O3/Os（O0/O2曾实际编译）。
每档经原真实checker、独立IR、LLVM19.1.7优化前后验证，机器对象
无未解析符号、不可执行栈、机器栈proof对象SHA一致。

新生成O1、O3、Os分别约3.34、3.03、2.31秒；仅为此次操作观察，
不是统计编译或运行性能结论。实际五档重新链接成共享对象并调用同
一原 checked scalar carrier ABI，包括独立18数学输入、四类有界
i32溢出、燃料临界与三种不规范高位载体。每档129次=24正常、
30溢出、72燃料拒绝、3无效输入；实际status/fuel/out以及邻接canary
全部与原作者独立数学/逐操作计费模型精确相同，共645次。没有传入
无效指针，也未重新运行原全75k矩阵。

| LLVM | .text B | 对象 B | 机器函数 | 机器栈上界 B |
|---|---:|---:|---:|---:|
| O0 | 4267 | 5536 | 6 | 612 |
| O1 | 1491 | 2104 | 3 | 120 |
| O2 | 1411 | 2024 | 3 | 104 |
| O3 | 1414 | 2024 | 3 | 104 |
| Os | 1411 | 2024 | 3 | 104 |

本例O2/Os对象完全同字节，机器栈上界只指该有限检查后端所证明的
机器栈深度/直接控制/明确rsp访问，非任意机器内存安全。

## 可复现步骤

参考固定公共Git commit
bc576a11c613faec933791a6a7e6b69174959c8a的
`v24/bind-llvm-checked-call-dag-research/settlement_fixture.py`
原公开自有示例生成 `source.json`，准确SHA
`552eeb4e7b52a59427982dcc1e2f2003e25ad11d7f1ca76d1094337981951182`。
再用已经验证的独立统一524 CLI（SHA
`1bb5cb40b4d868d08f922841f5b29b10e33b1f4bcb09110fd5ba44f19932d023`，
请按原统一524公开构造/验真说明）及原真正的本地Core attestation。
先分别执行普通原命令，输出新的O0/O2对象，不覆盖现有文件：

```sh
"$CLI" project source-local compile --source "$SRC" --attestation "$ATT" \
  --attestation-sha256 "$ATT_SHA" -O 0 --target x86_64 -o "$WORK/O0.o"
"$CLI" project source-local compile --source "$SRC" --attestation "$ATT" \
  --attestation-sha256 "$ATT_SHA" -O 2 --target x86_64 -o "$WORK/O2.o"
python3 -B verify-five-levels.py --cli "$CLI" --source "$SRC" \
  --attestation "$ATT" --attestation-sha256 "$ATT_SHA" \
  --output "$NEW_EMPTY_TEST_DIR" --existing-o0 "$WORK/O0.o" \
  --existing-o2 "$WORK/O2.o"
```

所有路径使用自己的绝对普通路径；需原正常工具允许、适当磁盘空间、
Linux x86-64、GCC、原LLVM19.1.7依赖。脚本不创建学习descriptor、
授权、接受图或默认安装，仅独立新验证产物。用户可自设实际预算。
本次实际五档结果行的独立期望/原生完整输出SHA均为
`3798aecc798608e2a58bce8154323527d497340fab62c538a7fb9034180c8cb3`。

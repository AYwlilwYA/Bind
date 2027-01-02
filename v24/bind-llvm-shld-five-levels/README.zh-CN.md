# 同一常量优化图：五档在实际机器上的结果

原公开统一524普通 CLI 对此例的 O2 拒绝保持原样；本研究独立
使用精确的新 SHLD 三组件审计，不注册或替换默认编译器。原 O0
成功、新独立 O2 成功，现在另真实构建了 O1/O3/Os 各一个新物理对象。

| 档位 | .text 字节 | 实际执行结果 | 优化后机器指令/最大栈 |
|---|---:|---:|---:|
| O0（原实际路径） | 2392 | 146/146 | 原最大栈412B |
| O1（本研究） | 681 | 146/146 | 216 / 8B |
| O2（新独立审计） | 673 | 146/146 | 207 / 8B |
| O3（本研究） | 673 | 146/146 | 207 / 8B |
| Os（本研究） | 673 | 146/146 | 207 / 8B |

五档各24正常、21溢出、101燃料不足；730条独立原生记录与数学
oracle一致（每档146），每档的status、剩余fuel、out和canary一致，
完整记录 SHA256 为
1dc99ec4b4af412d0b334960a752315a9efa5373cc01267e608103dc4757e37b。
O1没有SHLD；O3/Os在独立新真实对象中与新审计O2机器对象逐字同
（同哈希但生成时独立物理文件），每档新执行前实际新审计验证
SHLD pc522之后的ADD pc527覆盖全部算术flags。没有运行原被拒对象。
不主张任意Bind程序五档均支持，也没有测量全程序运行速度。

## 复现

从公开 [统一524的源码重建](../bind-unified-source-524-research/)、合法
已有的实际原Core本地构建与attestation、[同一小图](../bind-llvm-constant-optimization-research/source.json)、
[精确新SHLD审计三件](../bind-llvm-shld-audit-research/) 入手。
在独立不存在的外部目录运行：

```sh
python3 -B verify-more-levels.py \
  --root <实际统一524独立源码根> \
  --source <公开source.json> \
  --attestation <实际原Core的attestation.json> \
  --attestation-sha256 <已核验原Core构建的真实SHA256> \
  --audit-dir <按公开新补丁产生的独立三件源码目录> \
  --work <新的外部工作目录> --levels O1 O3 Os
```

脚本重新执行原 Core check/translate/independent check-ir，实际固定
LLVM19的原lower+verify before/after+ELF及新完整机器/栈审计，
通过后才链接执行每档。拒绝保留为 HOLD，不运行该对象。可选
`--compact-reference` 仅用于已有原实际完整同图资格/下沉输入的
研究场景：重新执行并比较实际输出，且所有档均成功、四中间输入与
保留原件逐字一致才释放本轮临时重复；区别或失败则保留。
源码根、原Core、原被拒对象和已接受项目均不改。首次独立harness
误查translate中不存在的effect_mask字段的失败也保留；随后按原
普通路径仅在check确认这三个纯运行属性，独立check-ir完整重验。

[与 C/GCC 的同保护协议实际对比](../bind-gcc-checked-constant-research/README.zh-CN.md)：同一小图四档各146个正确性记录及5坏载体，另4096混合输入；8轮计时中位 Bind O2 5.126ms、GCC O2 4.644ms。仅此例，并未超过 GCC。

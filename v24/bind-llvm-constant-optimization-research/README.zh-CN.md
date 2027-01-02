# 常量折叠、重复表达式和恒定分支：实际后端缺口

不是做更多优化档位，而是用已有真实 unified524 源码工具检查具体高级优化。新独立 `source.json` 是纯 i64 图，包含常数 `2+3`、重复 `x+y`、恒真 `1<2` 条件。原真正的 checked IR 接纳它。

- 原普通 O0 编译通过：机器 `.text` 2392 B、机器栈上界 412 B。146 次真实链接后的原生测试（24 正常、21 溢出、101 预算拒绝）及 60 次实际 Source/独立 IR 全部与独立数学、计费及 canary 模型匹配。
- 原普通 O2 真实返回 `E_TARGET_UNSUPPORTED`，没有发布 O2 对象。不是把优化器生成对象等同于通过 Bind 后端审核。
- 对同一实际 checked IR，以原 lowering 和 LLVM O2 生成仅供诊断的前后 IR；两份都通过原 LLVM 验证，真实 ELF 检查通过，但原机器审核仍拒。实际优化后 `2+3` 化为 5；重复 `x+y` 化为一次宽整数计算再左移；恒真条件的另一业务分支消失。函数 3→1、alloca 13→0、无条件跳转 34→1、条件跳转 44→35，必要 fuel 逻辑仍在。
- 对诊断产物的 207 条实际机器指令逐件调用原机器 decoder，只有一条失败：偏移 0x20a、`49 0f a4 c8 01`，register-only `shld $0x1,%rcx,%r8`，原诊断为 unsupported 0f opcode。不能直接放过未知机器指令；需要真实完整的解码、操作数、数据流、标志位以及机器栈检查后才可发布新优化对象。

原 O2 被拒的机器码**没有执行**。这给优化目标指出具体缺口，而不是全语言 O2 已通过，也不是通用 CSE/分支优化已经成熟。

## 重现

使用真实已核验的 unified524 独立源码 CLI 和对应真实 Core 构建证明；选独立新目录：

```sh
SRC="$(pwd -P)/source.json"
"$CLI" project source-local compile --source "$SRC" --attestation "$ATT" \
  --attestation-sha256 "$ATT_SHA" -O 0 --target x86_64 -o "$WORK/O0.o"
"$CLI" project source-local compile --source "$SRC" --attestation "$ATT" \
  --attestation-sha256 "$ATT_SHA" -O 2 --target x86_64 -o "$WORK/O2.o"
```

当前第二条会真实拒绝。只对第一条实际 admitted O0 对象运行 `verify-o0.py`。使用实际原 Core `translate` 与 `check-ir` 得到并核对原 canonical IR（精确 SHA `6f28e8cc7ac674b6a4fc7bf82f827258804c162e2513c10a10e7b389df682265`）：

```sh
python3 -B verify-o0.py --core "$CORE" --source "$SRC" --ir "$IR" \
  --object "$WORK/O0.o" --output "$WORK/o0-verify.json"
```

脚本固定实际 admitted O0 对象 SHA，读取原 manifest 及机器栈证明，绝不加载被拒的 O2 诊断对象。新工具/新对象需要重新独立核验，不伪造原摘要。

**后继独立新审计候选真实通过：** [严格 SHLD64 imm1 审核](../bind-llvm-shld-audit-research/README.zh-CN.md) 完整新三组件审核、实际 flags 覆盖证明后重新生成新物理对象并运行 146 次均一致。旧被拒对象从未加载；不是原普通工具默认升级。

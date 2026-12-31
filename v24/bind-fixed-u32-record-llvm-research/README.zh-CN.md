# Fixed-U32 record LLVM O2 research (detached)

这是 Bind 0.1 原始 checked schema5 的一个有界、纯值记录后端研究，不是当前已安装的 `bind compile -O2` 新能力。只接受静态验证过的固定 U32 记录、有限闭合调用和已明确支持的操作；不是通用记录、C ABI、任意指针、并发或宿主权限。

## 可复用源码

- `lower.py`：由实际原始独立 check-ir 收据和精确 canonical checked IR 产生 LLVM IR 及逐指令映射，显式 fuel 检查、记录字段布局、成功后完整输出。它不调用 LLVM、不构建对象、不运行机器代码。
- `typed_cfg.py`：固定、独立类型栈/CFG 辅助验证，不能替代真正原核心。

使用前需先通过自己真实的原始 Bind 工具生成 canonical schema5 `checked.json` 及真正独立 check-ir 的 `check-ir.json` 收据；后者必须对应同一 raw SHA、入口、类型及 revision 1。把这两个文件放进新建、可信本机的独立工作目录，运行：

```sh
python3 -I -S -B /path/to/lower.py /absolute/path/to/typed_cfg.py EXACT_CHECKED_IR_SHA256
```

这一步只生成新文件 `input.ll`、`lower-proof.json`，已有输出拒绝覆盖。不要把 self-asserted JSON 当成可信原始 checker 收据；这里只是离线源代码工具，实际原核心验证、LLVM19 的 O2 构建以及对象/链接/ABI 核验必须另行完成。未提供机器对象、实际私有工件或完整可直接运行的原生回归包。

## 实际有界证据

在一个两函数固定记录研究图上，先获得真实原始 source/独立 IR 的 160 组完整预算执行对应；随后真实 LLVM O2 对象（.text 5,577 B）经分阶段静态指令、栈/输出范围与局部 fuel 协议检查。实际已验证的 Linux AMD64 freestanding 测试程序运行 1,446 条记录：800 个成功、640 个预算不足、6 个无效载体/地址控制。完整输出、错误状态、剩余 fuel 和调用者哨兵匹配独立冻结预期。新增预算组是原生执行对预期，不是新增 1,446 组原始 source/IR 执行。正常有效对象须满足调用者已分配、有效、对齐且相关区域与激活存储分离等前提；六项控制不代表任意恶意指针安全。没有计时、跨平台或完整机器语义证明宣称，也不代表正式目录安装。保留此前拒绝和分阶段结论，不把它们算作通过。

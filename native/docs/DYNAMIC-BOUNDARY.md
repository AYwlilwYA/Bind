# 动态 any 边界：两条有意收紧的 VR 兼容差异

冻结 Python VR 的静态检查并不证明 `any` 携带的真实值具有某个具体类型。
我们用相同 JSON 图、相同稳定端口、同一实际调用（而非另写模拟器）构造三组
可复现测试，发现原先两套运行时都会把某些已知不兼容值送过具体类型边界。

`experiments/dynamic_boundary_probe.py` 构造并分别调用冻结 Python
`runtime.cli` 与原生 `build/bind`。完整原始回执保存于
`experiments/dynamic_boundary_before.json` 和
`experiments/dynamic_boundary_after.json`。

## 反例 1：同名端口不代表同类型的闭包

- 实际函数 `actual(x:text)->text`。
- `closure(actual, captures=[])` 经 `erase(v:any)->any` 传递；静态上
  consume 无法知道具体值。
- `consume(f:closure{x:i64}->i64)->bool` 直接返回 true，不调用 f，以
  区分“已过调用边界”与“实际 Invoke 时才发现类型错误”。
- 原来两个运行时只检查未捕获参数 ID 集合（都是 x），可选目标 ID；
  因而错误闭包也返回 true。
- 新原生运行时检查真实目标定义中剩余端口、类型与返回值；多出口按实际
  reason/value 包装，捕获值参与泛型推导，未绑定 rank-1 参数可以与具体
  期望签名匹配。同形但不兼容的已知类型返回 E_TYPE。

## 反例 2：泛型 T 的首个值来自 Ref

`require_same<T>(a:T,b:T)->bool` 返回 true。a 是经 erase 的 alloc(5)
引用，b 经 erase 的 text。此前运行时直接从 Ref 推出 any，于是不同类型
也被视为同一 T。新原生运行时对 cell 推断其内容类型；递归 cell 使用有界
opaque ref 标记，其他 Ref 至少保留种类，不再自动归为 any。

## 实测回执

| 同一图 | Python 冻结版 | 原生修复前 | 原生修复后 |
|---|---|---|---|
| 匹配 i64→i64 闭包 | 返回 true | 返回 true | 返回 true |
| 不匹配 text→text 闭包，经 any | 返回 true | 返回 true | E_TYPE |
| 泛型 T 的 cell 引用后接 text，经 any | 返回 true | 返回 true | E_TYPE |

三图在两套静态门仍通过，因为调用实参刻意穿过 any，错误由运行边界确认，
没有让静态门假装知道动态值。新原生公共 CLI 回归
`tests/test_frontend.py` 实际 14/14（1.059s），另测：
仅参数错、仅返回错、稳定闭包目标已知不一致、捕获泛型 i64 成功/捕获 text
错误、未捕获泛型适配 i64 成功、同类型 cell 成功/异类型 cell 内容错误。

这不是声称完整的高级类型或全程序证明。显式/动态 any 仍是未知边界；
直接擦除的 callable Ref 至少保留引用种类但并不凭自身推断完整高阶签名，
更深的嵌套多态采用保守限制。冻结 Python 文件不改。两条收紧结果不能
混在“所有输入完全差分一致”的陈述中，必须列为已知的有意安全差异。

额外独立 AOT 对照：同一个由 bool 参数选择好/坏闭包的图只编译一次，
生成实际 276,184 字节 ELF（build_native 约 19.43s）。传 accept=true，
bytecode VM 与 ELF 均返回 true；accept=false，两者均返回 E_TYPE。
`experiments/dynamic_boundary_aot.json` 含完整图、编译/文件类型回执与
两种后端四次执行。冻结 Python 与新两后端的差异被刻意保留；新两后端
没有在这个动态安全边界产生分歧。

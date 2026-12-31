# 固定宽度直线 SSA / 位向量证明：可复用源码组件

本目录仍是 Bind 0.1 的外围研究，不是新语言模式、通用 C 前端、正式安装或已授权编译入口。这里公开自有、与具体原程序无关的纯函数，完整私有捕获资格检查及实际原程序导入驱动不公开；不会将其省略后假称能够接受任意实际 C 来源。已有 bool/i64/φ 的独立样例和路径保持不变。

## 公开能做什么

- `fixed_width_cfg_contract.verify(raw, expected_raw_sha256=..., expected_origin=...)`：独立闭合 u8/i32/u32 类型、声明、SSA 定义与使用、唯一完整直线路径、实际整数操作和区间检查。原 signed add/sub/mul 必须证明可表示，unsigned 按位宽模运算；拒绝动态或越界 shift、未定义值、混合宽度、原类型不确定、分支/循环/φ、内存、调用及未知指令。原输入及来源 raw hash 是调用者明确选择的身份，不认证真实编译器或授予业务权限。
- `fixed_width_gcc_linear.sections/derive_function`：从有明确外部 ABI 及源文件证据的受信窄 GCC SSA 文本，检查词法、原有块格式、实际声明宽度与线性结构。该纯解析组件不做完整 capture 身份/AST 资格审核；单凭传入的 origin 或手写 ABI 不能宣称真实 C 已接纳。
- `fixed_width_equivalence.compare(function, source, verified_cfg)`：另行构造受限有类型 source AST 与 SSA 表达式，原始字节范围确定整数，保留源类型与转换；证明全返回位表达式的规范项一致。低位在满足原 signed 区间与有效 shift 前提下可传播到 add/sub/mul/and/or/左移；右移必须从原完整宽度提取对应位，只有证明为零扩展的上位才能去除。未知拒绝；非 SMT、非随意有限测试。前置要求真实独立的 AST 位置、类型、来源与纯表达式入场审核，调用者不能把此组件当作那个审核。
- `fixed_width_linear_lower.lower_synthetic`：仅对明确 own synthetic origin 生成尚未原 checker 接纳的 detached package/wire 草案，使用原固定宽度 Bind 0.1 cast/int/bit/shift 原语。这个公开抽取版连内部 emitter 也明确拒绝 compiler_capture origin；真实来源的完整、已审 admission 和整合不在这里。没有“把 origin 改成 synthetic 就证明真实 C”的快捷方式。

从本文件所在目录执行自己的纯结构测试：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B test_fixed_width.py
```

无原工具包或编译器调用。这份抽取版实际通过6组自有合成结构/证明检查和20项明确拒绝；包括“不能把右移输入先随意截断”、signed overflow 未证明、动态 shift、错误宽度、缺声明、未知操作、来源不符，以及公开 emitter 两个路径拒绝 compiler origin。不是实际 C 或 Bind 运行验证。

未来可复用真实 upstream 接口需独立捕获并锁定原 compiler/cc1/AST/SSA、原源码/头文件和实际 ABI，完整真实位置/纯度/受限类型/语法，真正独立审核后进行 source/SSA 位向量等价证明，再由实际 SSA 形成图；还需原工具 checker、translate、check-ir 和独立运行对照。不得以公开纯组件绕过这些实际边界。

## 私有已独立验证的实际范围（不是本公开抽取版重新执行）

在同一原始 Linux v6.12 中两个有界纯固定整数 BCD 辅助函数上，使用真实 GCC14 SSA 和官方 libclang19 AST（包括真实来源位置和属性）证明 source 与 SSA 返回位表达式一致；实际创建新隔离 Bind 图，原 V37 对两份新图的 check/translate/check-ir 共6次实际通过。以既有独立冻结并由原生 C 实际验证的378项输入为准，Bind 源码和独立 IR 各执行378次（756次真实调用），经独立复核全部完整类型化值一致：

| 真实范围 | 样例 | 每项 source / 独立 IR 实际步数 |
|---|---:|---:|
| u8→u32 原始全部字节解码（含非十进制 nibble） | 256 | 27 |
| u32→u8 十进制0–99编码 | 100 | 35 |
| u32→u8 有明确定义返回行为的有限非十进制边界，不表示合法 BCD | 22 | 35 |

峰值均1帧，效果0、无宿主授权/端点；原15M步/120帧限制。没有实际 Bind 原生目标、整个 kbuild、整 Linux 内核链接/启动、一般指针/内存/循环/调用或跨平台 ABI 证明。原生 C 参考不是原生 Bind。实际私有来源的失败及后续严格文件身份护栏均独立保留；不发布第三方原源码、原始 AST/SSA、派生程序图、位置/捕获原始元数据、私有证据、二进制、业务批准或权威。该公开抽取只包含自有通用规则及自己的合成测试，没有原函数实现或特定算法专用分支。

## 后续有限原生复验（仍为私有真实来源研究）

上文“没有实际 Bind 原生目标”是原378项源码/独立IR双路验证时的范围。
后续使用现存原 V37 原生共享编译路径，对两个独立选择的固定宽度入口分别实际
生成机器对象并链接成 Linux AMD64 PIE ELF；独立原始 checked IR、实际机器对象/
链接与 ELF 均经过原有身份核验。没有生成 C、没有更换原核心、没有解释器回退。
原生运行仅复用这两份已生成 ELF，未为每例重新编译。

本轮8项实际代表性原生复验均经独立复核通过：

| 已定义范围 | 原生实际例数 | 每例步数 | 峰值调用帧 | 原生 regions |
|---|---:|---:|---:|---:|
| u8→u32 原始字节解码 | 3 | 27 | 1 | 1 |
| u32→u8 编码（含有定义的有限非十进制边界） | 5 | 35 | 1 | 1 |

这8项的完整类型化值、步数及峰值帧与此前实际 C 参考、Bind 源码及独立 IR
逐例一致，每项实际以 native-required 运行；合计256步、8个实际原生 regions，
峰值仍为1帧；无宿主授权/端点、效果0。原安装和
原 C 证据、原生 ELF 身份在相应运行前后一致。预检失败/历史 HOLD 保留，
不能把原失败改称通过。仍只有8/378原生验证，其余370项仅有此前C/源码/独立IR
证据；不把有限步数当作跨语言速度基准。

实际整数原生执行使用既有共享托管整数内核
`shared_checked_integer_kernel_v1` 与精确 checked IR 的准备位点。
`direct_scalar_alu=false`、`external_abi_width=false` 是原构建回执明确记录的
边界：真实原生激活并不等于直接标量 ALU 指令选择或外部 C ABI 可调用函数，也
不是独立无运行时对象、内核 kbuild、链接、Linux 启动或跨平台 ABI 证明。
不发布 GPL 原源码/派生程序图、原始捕获证据、原生对象或 ELF、权限或批准；
公开抽取组件的合成来源限制不变。

# 多前驱路径与 and/or 短路的有限根反推

这是独立只读推导实验，不是通用 SAT、全程序符号执行、语言新增原语或业务审批。前一个单路径根反推实验在同一目标存在多个结构前驱时停为 UNKNOWN。这次只枚举实际 Checked IR 的最多 4/8 条控制路径，分别缩窄独立 i64 区间与 Bool 域，直接产生见证，不枚举具体根输入。遇循环/复杂运算/不支持类型或超出路径预算仍为 UNKNOWN。限于同一个纯根函数，不替代其他已有直接调用反推。

## 公开独立合成例

source-v2.json 是新写的原 Bind bundle source，未创建或修改任何 Store。用同一个实际受信任本机 Core 进行 source check、translate 和独立 check-ir。例子的独立目标：

    如果 (stock >= 0 且 account >= 1) 或 override：
        返回 101
    否则：
        返回 202

原 IR 将 and/or 各自降低为真正的条件跳转、双 not、短路常量与合流，不使用另一个源码求值器。实际 checked schema5 中：

- PC3 是 and 的短路选择，false 时跳过 account 比较；
- PC12 是 or 的短路选择（实际条件为前半表达式的 not），false 时跳过 override；
- PC18 是最终条件，两种返回分别沿真实 checked 边。

为了在原引擎生成 schema5，本合成源在 false 末尾使用原有 sum/match 表达，真实返回 202。第一份单纯标量合成源实际被原编译器降为 schema1，保守 solver 拒绝它；未伪造 schema5。实际最终 checked-ir 单独验证通过。

## 使用原工具

在自己的新实验目录中，使用真实已审核本机 Core，复用该源或者另外独立创作符合范围的图。以下 SHA 必须从实际文件计算：

    CORE check /absolute/source-v2.json --expect-source-sha SOURCE_SHA --revision 1
    CORE translate /absolute/source-v2.json --expect-source-sha SOURCE_SHA --revision 1

从真实 translate 回执中提取 ir 并以原 canonical JSON 写为新文件，核实摘要与原回执相同；再运行：

    CORE check-ir /absolute/ir.json --expect-ir-sha IR_SHA --revision 1

这里 revision 只是 Core 调用标签，不是 Store Pin。保存真实 check-ir 原始回执，使用明确独立目标文件，例如随附 true.goal 或 false.goal（完整根类型域与目标 checked source path）。然后：

    python3 -B path-invert.py \
      --ir /absolute/ir.json --ir-sha256 IR_SHA \
      --receipt /absolute/check-ir.stdout --receipt-sha256 RECEIPT_SHA \
      --goal /absolute/true.goal --goal-sha256 GOAL_SHA

输出每条结构路径的原 checked PC、实际候选分支方向、缩窄后的独立输入域、待运行见证，不接触 Store 或规则。只有实际独立 Source 与 IR 执行、完整事件生命周期及独立目标都匹配，才称此见证实际 MATCH。无可行候选仍只说明该有限模型/域未产生见证，不宣称整个程序路径永远不可达。

## 真实验收

独立 stock/account 域 [-1000,1000]，override Bool 任意，8,008,002 个根输入组合。对于同一目标 PC18，原实际 checked CFG 有4条结构前驱路径：

- 目标 true：3条得到见证，1条常量/约束不相容。
- 目标 false：2条得到见证，2条常量/约束不相容。
- 五个真实见证共10次 Source/独立 IR 执行，原完整生命周期、checked PC/方向/后继、独立结果均 MATCH（3个101，2个202）；具体候选输入枚举数0。

实际负例均保留：

- stock<0、override=false 限定域对 true 目标没有可行路径，UNKNOWN。
- complex-source.json 是原 Core 真通过 checked IR 但含 add 的条件，solver 不支持，UNKNOWN。
- cap-source.json 具有更多实际短路结构，显式 max_control_paths=4 时超预算，UNKNOWN。
- schema1 初始源实际拒绝，未静默放宽到另一种 IR 版本。

无可行域及复杂/超预算负例没有执行根输入。不存在旧图、用户程序、Store 写入或业务规则变动；未批准任何程序提交，也不主张所有输入均已证明。这里只验证3条true+2条false见证，不是针对全部可能整数求值的测试穷举。

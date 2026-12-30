# 原十四目标：真实自然循环 C 双向值转换

[原 V138/V139 及 GCC12.2 实际进展](GOAL-PROGRESS-V138-V139.zh-CN.md)、[原十四项目标状态](GOAL-MAP-V130.zh-CN.md)保留。原 LANGUAGE-GOALS v1.0、冻结 Bind 0.1 不改。

G11/G12：V140 由真正原已检查 Bind 图生成 C，修改实际 checked u8 add→sub，GCC14 真实 AST/SSA/CFG 与官方 libclang19 新导入闭合自然循环。40实际块、42边、一个自然回边及真实 scalar phi 和聚合 memory carry；两个边界 guard、严格 get→检查算术→put→checked i64增量及完整返回真实证明。真实 C、Bind source/独立IR 各298例与独立事前预期完整值/异常一致，40项真实变化，未改后缀完整。每变体146原批+3预定原单，16个静态组件突变拒绝与每变体2传输控制分别实证。新精确依赖子集复现真实编译器和每变体七项原 checked artifacts，不重复声称298实际运行。限定初始化按值列表 n≤16385，极限列表仅 count0/1/2，单自然循环，没有任意指针、原始 ABI、完整 V137 回转、原生实现或 Linux 内核移植承诺。

V140 是独立公开自有源码，不是 V136 普通已验收物理工具内的新功能。原目标缺口沿用之前实际地图；不按源码版本数或测试数量推定成熟度，未分发私有实证、审批、生成图/IR或二进制。

[真实自然循环 C 回转](../bind-v140-aggregate-loop-c-roundtrip/README.zh-CN.md)。

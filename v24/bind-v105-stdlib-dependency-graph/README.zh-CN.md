# 普通依赖图规划（纯值）
Bind.Graph.Dependency@1 无依赖，无宿主、文件、网络或构建执行。普通项目有时要依据自己明确写出的模块关系判断构建顺序、哪几个任务受变化影响。传入唯一有符号整数 node IDs 以及 edges[{before,after}]（before 必须先于 after），不靠名称或猜测推断依赖，也不改变 Bind 自身包锁/构建器/图编辑 authority。

- plan(nodes,edges) → Result<{order:list<i64>,layers:list<list<i64>>},Error>。每一层为当时全部可以执行的节点，同层按调用者原 nodes 声明顺序，不按数值大小或哈希排序；不同层先后满足依赖，order 是逐层连接的具体一个顺序。环时拒绝，blocked 是未能完成的所有节点（含被环间接阻塞的后继），不是精确环成员或所有可能环。
- affected(nodes,edges,changed) → Result<list<i64>,Error>。显式 changed 及所有传递后继，去重且按原 nodes 顺序；即使有环也能有界闭包，绝不代表循环图可构建。changed 中重复或未知明确拒绝，不静默猜测。
- verify_order(nodes,edges,order) → Result<unit,Error>。严格验证是全部、恰好一次节点的排列，且每条边 before 在 after 之前。允许其它真正合法次序，不要求与 plan 固定输出相同。

最多64 nodes、256 edges、64 changed；重复节点/边、未知边端点、非法顺序、超出边界 typed Error{kind,index,value,other,blocked}。index 是相应输入从0开始的序号；边错误 value/other 为端点，长度错误 value=实际、other=允许或期望，cycle blocked 是明确数据。Int64 ID 可含负值及最大最小值，不对 ID 算术，不拼接真实路径。原运行预算仍适用，不保证任意输入都在特定时间内完成。没有缓存命中即批准、执行构建或自动跳过业务验证。

Example.ModuleRebuildPlan@1 是实际纯数据合成业务，将明确模块关系转换为完整 order/layers + changed 及后继组成的 rebuild 顺序和 unaffected_count，重新检查完整拟定 order。示例输入 nodes [40,10,30,20,50,60] 及五条显式边，模块20变化，返回全体顺序[10,60,30,20,40,50]、重建[20,40,50]；另一模块60无依赖，不受20影响。无文件读取、真正编译/构建、自动授予任何权限；这是一个计划数据示例，不意味着 Bind 官方构建器已使用它。

独立 Python graphlib.TopologicalSorter 和 set 闭包参考在 oracle/，仅产生独立预期，不参与 Bind 执行。实际 source VM / 独立 checked IR 共48例结果与步数一致（15 plan、13 affected、10 verify_order、10 应用），真实64节点256边接纳、65节点/257边拒绝、64层链、64项 changed/+1、负 IDs 和 i64 极值、实际40节点合成模块图、环/前置违规/重复未知。原 Gate、native、新目录正式集成另做；当前只主张源/IR实际证据。

显式 package-lock/check/run 已实际使用独立 lock。应用依赖唯一精确本库；目录扩展正式复验后，可按 project library find dependency、inspect Bind.Graph.Dependency@1 --export plan、普通 detached prepare/run 使用。没有自动下载、执行模块、选择最新或原权威迁移。

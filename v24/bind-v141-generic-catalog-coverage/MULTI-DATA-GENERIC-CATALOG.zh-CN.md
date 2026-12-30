# 具体多入口工程：有限全根分支预测与代表输入自动选择
在现有精确原独立批准、已接受的 concrete-data 项目上：
    bind standard-multi-data-generic-catalog --workspace WORKSPACE --pin PIN --output NEW_DIR
不手填任何输入、节点、期望值或泛型类型。可选 --max-case-count 3..18（默认9）、--max-static-steps 1..20000、--trace-limit 1..16384。原局部前缀和单个案列的命令不变。
对每根独立原 checked transport 和原Gate receipt 使用独立 checker 泛型正证，复用已验证具体模型，不修改程序。先对有界原批准有限目录预测整根控制/调用、结果，原独立完整期望结果tag只作选例约束而不是批准路径。控制结果 identity = root + DefID + NodeID + checked PC + branch/match种类 + outcome。每根固定原第一批准 seed；对包含 seed、覆盖所有原 independently expected result tags 的子集（每根至多12例）穷尽求每个数量的最大预测控制覆盖、记录全预测覆盖的最少数量。跨根预算分配最大化 root-distinct 预测控制结果，同覆盖取最少例，再按case ID deterministic tie，记录每个 per-root 数量的同分并列和跨根最优数量分配并列。此选择只在明确有限输入目录，不是任意输入可达性或全域最优。
现实际三根33原案例完整静态预测均能产生结果，共197个root-distinct预测控制结果；固定seed和独立tag的全预测覆盖最少6/5/7共18例（这18的方案只是静态）。预算9选择3/3/3，事前冻结33预测及9个详细预测，再运行实际原source+独立IR，逐个实际完整调用/branch/match/return事件、稳定身份、步数、独立原完整结果均匹配。实际覆盖62/67、62/66、59/64，共183/197；相对真实每根seed新增29/39/38，共106。其余14个已预测控制结果未实际验证，57个静态列出的结果未预测，全部仍UNKNOWN；24个原输入未重新运行。不能当原全33业务Gate重新执行，也不能当独立预期控制路径已批准。
预算3不能满足每根seed和独立tag，返回 UNKNOWN_OR_CONFLICT、selection=null，实际零执行；静态步数1全部未知、零执行；trace1预算6实际6最终结果MATCH，但控制全部UNKNOWN。已预测泛型激活和具体List slice只是静态模型，运行时具体泛型/切片操作数未被trace直接观察。没有新审批、候选修改或提交。

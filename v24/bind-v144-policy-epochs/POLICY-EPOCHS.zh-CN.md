# 同一工程中的独立规则版本
此候选工具只针对已经通过原独立规则门禁、明确授权的普通纯 graph-move 工程。不是新语言标准或新 profile。只支持第一次从原初始 revision1 引入 epoch，以及之后明确的新 epoch；未核验一般普通 run/edit/Studio 走 epoch locator，所以普通入口不会接受它。以前的 Store/config 不自动迁移。
1. 先以 bind project rules 核验旧原 Pin 与新独立规则，审核实际义务差异。独立审批人必须明确接受新规则完整内容；工具不推测、也不从候选结果反向批准。后续 epoch 的比较上下文可以由原精确规则生成，后续公共 review 路由需要另外实际复验。
2. 给出原当前 Pin、原稳定节点 leaf 或 typed structural batch 请求、独立新规则、已审查原始与规范摘要，指定新的不存在的 locator 目录（不是新 Store）。
3. bind project policy-epoch-transition --previous-workspace OLD --previous-pin PIN --policy NEW-RULES --approved-spec-sha256 CANONICAL_POLICY_SHA --policy-raw-sha256 RAW_POLICY_SHA --request EDIT --request-raw-sha256 RAW_EDIT_SHA --expected-transition-sha256 REVIEWED_COMPARISON_SHA --directory NEW-LOCATOR
4. 工具重算原图编辑、类型/身份/端口及原完整新业务 Gate；同一原 StoreID、原全部数字 NodeID/PortID 保留，旧快照在 history，旧 approved 单行原字节保留。只有新 epoch 及新 head 成功写入同一数据库事务才是接受。旧 locator 之后安全拒绝；不是旧政策修改/授权继承。新的 epoch-locator.json 明确新规则和 chain pin。
5. bind project policy-epoch-read --locator NEW-LOCATOR/epoch-locator.json --pin PIN，使用明确 old/new Pin 查询原存储 Gate、历史 source/registry/IR 摘要。省略 --pin 是显式核验当前 Pin 恢复路径（例如数据库原子提交完成、Pin 文件尚未发布时）。此读操作没有运行、普通编辑或自动批准权。旧 config/Pin/规则文件不覆盖。SQLite 事务与文件系统发布不是同一原子事务；失败的预先 locator 在未提交 DB 上应拒绝。
隔离的独立合成工程已经实际通过 r1→r2→r3 每版三个业务案例；历史两个版本和当前完整 Pin 验证通过。五种真实 SQLite 故障注入均回滚，随后重新提交 Gate3 成功；实际竞争旧规则提交先通过原 Gate/CAS，旧 Pin 的新规则版本提交 E_STALE 拒绝。当前仅明确规则版本提交与只读查询，普通 epoch 内运行、编辑和 Studio 未接通。
审查加强：当前范围没有普通 epoch 内提交，所以每个 revision 必须有且只有一个 epoch，历史连续 1..head-1，当前完整 ProgramPin 及本机 DB dev/inode 固定在独立 locator；复制数据库至同字节新 inode 也不隐式接受。每次新 locator 还独立固定原始 policy SHA、规范 SHA、chain SHA 和 adapter SHA，历史仅保存规范政策内容及当时原始 SHA，不承诺重建旧文件换行/格式。旧 read-only locator 不允许 transition。显式新的规则支持后续 epoch，而不使旧普通编辑器绕过权限。

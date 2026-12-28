# 后续接入实际稳定端口事务（尚未集成）

当前本地积木编辑器的 signature 简版是实际 SQLite 源编辑事务：
native checker、已知静态调用边删除同步、明示失配、有限独立业务合同和
同 head CAS。它不自动给所有新必需参数推导实参，不猜动态闭包捕获。
不冒称已经接入另一组的 native StablePortEditor。

另一个独立已验证的稳定端口组件在 stable-port-probe 源树实现
`include/port_editor.hpp`：

- `parse_port_edit(Json)` / `encode_port_edit`
- `StablePortEditor.references(pin, def)`
- `StablePortEditor.preview(pin, request)`
- `StablePortEditor.commit(store, expected_revision, preview_token, request)`

真实 preview/query JSON 字段：`store_id`、`base_revision`、
`base_content_hash`、`definition_id`、`operation`、`old/new_ports`、
`affected_sites`（逐site_id/owner_def/path/kind/target/node_hash/eval_order/
port_bindings/new_eval_order/new_port_bindings/status）、`unresolved`、
`potential_dynamic_invokes`、`candidate_definition_edits`、
`static_check`、`validator_status`、`ready_for_commit`、`preview_token`。
Site ID 绑定具体受保护 store identity、revision、实际 DefID/route/节点指纹；
不能宣称跨任意编辑稳定。真实 PortID 独立，不从展示名/位置推断。

后续 UI 应把目前签名面板改为实际 native preview 的差异表：每个明确
引用点和稳定 port、旧/新值、原实参求值顺序、未解析绑定、动态调用警告。
新增 port 可以由用户选择显式默认 literal 或逐调用点表达式；null
默认与缺值区分。用户确认明确 candidate 以后，将同一个 request、
expected_revision 和 preview_token 交给实际 commit；preview 不等于
业务验收，真正 commit 重新编译/验证/校验 CAS，失败保留旧 HEAD。
展示顺序/中文显示名仍为侧表，绝不改变 semantic graph/hash。
语义 PortID 重命名必须有明确迁移，不用文本替换。

最终集成只能有一个程序权威存储：目前的 SQLite editor 与独立 native
VersionStore 探针不可同时当作活跃源副本。需选定/迁移到统一权威，
source commit receipt + 明确对象迁移关系与 anchor/便签 metadata
在同一发布边界更新；没有明确旧新身份凭据就 orphan，不能把旧位置
便签自动贴给新端口。Native protected compiler/validator identity 与
注释 metadata revision 独立。此文档只是接入约定，现有小编辑器尚未
调用上述 native StablePortEditor 组件。

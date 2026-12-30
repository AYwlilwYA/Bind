# 原子批量编辑：选节点、写新值，不必手填旧 SHA
仅支持原本明确以 `--atomic-leaf-batch` 创建并成功接受的 Bind 0.1
普通锁库工程；旧工程不迁移，历史版本不作为当前编辑草案。选2–8个不同、
本工程拥有的 i64 字面量 NodeID 和每个明确的新整数。

例如在四叶练习的第一版向 P95 优先的内部排列变更：

```sh
bind query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request '{"relation":"standard-atomic-leaf-batch-draft","edits":[
    {"node_id":"N8111","value":9500},{"node_id":"N8112","value":5000},
    {"node_id":"N8067","value":1},{"node_id":"N8070","value":0}]}'
```

返回 selected_leaves 显示每个真实旧值、节点、归属、路径和类型。
request 是原 `standard_replace_leaves_v1` 规范请求，可直接另存；
preview 是原 Project 真正的静态预览，包含原 token、检查身份和完整
稳定 registry/lock/engine/policy 指纹。没有自动猜值、没有执行 Gate、
没有提交或授予权限。检查全部差异后，明确决定提交才能将 request 和
preview.preview_token 交给原 commit 入口；原25项独立 Gate 仍必须执行，
CAS 会拒绝过期版本。

其他工程的 NodeID 不通用，请使用当前工程的图查询选节点。
不能输入旧值/旧 SHA 覆盖实际身份，也不能夹带隐藏 commit、其他权限或
用其他工程的 Pin；重复节点、锁库节点、错误类型或 i64 越界皆拒绝。

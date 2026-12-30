# 修改独立业务规定时，不覆盖旧项目
在此前已接受的有类型图工程，先使用只读 `bind project rules --policy 新规则 --previous-workspace 旧配置 --previous-pin 旧Pin` 比较旧义务和新草案。改变期待值必须由独立业务负责人确认，比较本身不是批准。
本操作仅限已核验的初始普通 graph-move 纯图项目及原 typed-structural-batch detached 草案。使用真实原草案、原 Pin、草案原始哈希、独立新规则的 canonical 与原始哈希、比较上下文哈希；显式指定不存在的新目录。所有旧配置/规则/Pin/Store/history 不改。
```
bind project policy-branch --previous-workspace OLD/workspace.json --previous-pin OLD/pin.json --draft EDIT.json --draft-sha256 REVIEWED_DRAFT_RAW_SHA --policy NEW-RULES.json --approved-spec-sha256 INDEPENDENT_APPROVED_CANONICAL_SHA --policy-raw-sha256 INDEPENDENT_APPROVED_RAW_SHA --expected-transition-sha256 REVIEWED_COMPARISON_SHA --directory NEW
```
工具重新执行原 detached planner 与 independent checked IR，不信任用户提供的候选图/registry。然后使用原 Project 新建流程和完整新独立 Gate（不只是已有 Gate），核验实际新 StoreID、revision 1、无 parent、精确原数值身份及新节点，生成新配置/Pin/独立新规则文件。数字 ID 只在新 Store 命名空间保留，旧权威和旧历史不继承。若无法核验则拒绝，不分发旧批准。业务门禁失败没有 workspace/Pin，新目录可能留失败数据库作为证据。并非旧 Store 的业务规则更新，也不是任意 profile/host/历史迁移工具。

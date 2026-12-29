# V32 新普通 bundle 的稳定操作/Block ID：独立、显式 profile

将 V29 stable NodeID 路径变换用于原 bundle Project。依然只有原 bundle 是语义权威，ID registry 作为派生身份元数据同一快照原子发布；不是第二可编辑图或数据库。原 compiler/linker、独立 IR loader、既有 policy gates、SQLite CAS 不变。明确拥有的包才允许改，依赖包全部字节锁定。独立 synthetic 测试目标非用户实际业务批准。

## 运行方法
    ./reproduce.sh /path/to/Bind-V27-independent /tmp/new-v32

仅新工作区（原 V27 树只读，复制很少的源文件并使用原冻结工具链）。集成时把 src 两文件放到精确历史 V26 公共 CLI 同目录，对公共 bind 应用独立 PATCH-bind.diff；与其他 CLI hunk 冲突时合并而非覆盖旧/新功能。明确新增 profile，旧工作区不迁移。

新普通用户自有 bundle：

    bind init --source app.bundle.json --policy approved.json --approved-spec-sha256 <exact SHA> --workspace NEW.json --database NEW.sqlite --edit-profile bundle-node-edit-v1 --editable-package stock@1
    bind query --workspace NEW.json --pin pin.json --request '{"relation":"node-list","definition_id":"stock@1::Enough","max_bytes":4096}'
    bind query --workspace NEW.json --pin pin.json --request '{"relation":"node","node_id":"N294","max_bytes":4096}'

每个包查询返回 package/version/module/definition、确切当前包hash和可编辑状态。操作节点 ID、BlockID 只在 StoreID lineage 内有效，所有查询按具体 ProgramPin，历史需 --historical。跨包 call 节点显示稳定目标 DefID 和原 ordered PortIDs。node-list 分页限制整个 canonical JSON 与换行预算，读取单节点可 expand=false。修改请求 insert_before|insert_after|delete_node 用明确直接包含 BlockID、NodeID、旧节点 SHA；replace_node 用 NodeID、旧节点 SHA、语义值。随后原 bind preview 和 commit --preview-token，全部 gate 通过才 CAS。preview 只返回新分配/退役 ID 和 registry hash，不返回整个 registry。

## 真实原库存业务
- 原 stock/orders/workflow 三包12定义；原历史自举 compiler IR 原始 linker 和实际 independent IR checker；6个既有独立 local synthetic obligation 全过。初始439个 NodeID/BlockID。stock@1 单独标记自有；orders/workflow 全部锁定原版本和内容字节。真实库存 gate 包括原500条请求及跨包事件用例。
- stock@1::Enough 原 N294 comparator、N295 end、B296 block。局部插入 bind 后 N294 指向 body/1/value，旧内容摘要不变，旧pin历史仍定位 body/0/value。跨包 orders Reserve→stock.Check 的 N229 与其有序端口完全不变。旧 source/历史和批准行原样保存。
- 同名 Find 在 stock/ledger 和 orders/index 有完全不同的 ID 集与编辑权限，无法猜测同名迁移。尝试改 stock.Check 调用 orders 私有 Find 即便参数类型/连接都写明，仍经真实 old linker E_LINK。其他包自身的直接编辑 E_READONLY。
- 错 BlockID、错误旧 SHA、陈旧 ProgramPin 拒绝；ge→gt 违反旧独立业务目标 E_VALIDATOR，错返回类型 E_COMPILE；删除后相同内容重新插入分配新身份而旧 ID E_ID_RETIRED。两真实并发提交仅一个 CAS 胜出，另一个 E_STALE。最终5个接受版本、4个历史版本，所有6门旧独立业务测试通过。公开 run 通过 --root workflow@1::Step --entry workflow@1::Step 从实际旧 gate 重生成精确 checked IR，并用实际执行引擎返回预期库存87、held3。
- 篡改 locator 中 editable_packages E_STORE；旧 disposable relationship authority 仍原样读取运行，不支持新节点查询，且旧 profile to new profile 的隐式迁移拒绝。没有对任何第三方依赖或用户现有项目做编辑。

## 边界
原历史 gate 只支持既有精确语义操作/类型、无未知动态调用、无新增 host capability。本 profile 不允许跨模块移动、签名/导出改变、添加定义、任意重排或将旧 workspace 迁移为新 profile。旧 bundle-semantic-v1 保持原有独立能力；今后要通过显式结构变换证明 ID 的签名/模块迁移才可合并两个能力，不能凭内容相等猜。
Registry 为可核验元数据；每次验证仍读取完整已存 bundle 并重走语义结构，暂未证明内部亚线性或大型项目存储优化，V29原16,384 ID生命周期界限不放宽。范围当前三包真实业务，不声称大型完整语言能力已经成熟。

## Public source-preview note

The integrated public CLI includes this original implementation; historical component patch/receipt and exact runtime paths described above refer to the matching verified installed kit, not another mutable program or standalone source-preview bundle. See [V29 actual test entry points](../v29-tests/README.md) for small synthetic regression scripts. No historical caches, keys, large run logs, private program evidence, or compiled runtime objects are redistributed.

# V33 跨包增加参数 + 稳定调用与参数节点身份

从已实际重放冻结的 V32 独立新 profile，原 V32 源文件字节不动。继续用既有一个 bundle Project / 原独立 approved policy / 原 compiler IR、linker、独立IR loader/CAS。新增显式 bundle-node-signature-v1 组合原 V29/V32 的 NodeID 变换和原 bundle-semantic editor 的 add_port 直接调用迁移。无第二可编辑源码/权威，不从同内容猜重构、无包权限扩大、无静默迁移。原 V32 仍可初始化/查询/运行。

## 使用和复验
    ./reproduce.sh /path/to/Bind-V28-independent /tmp/new-v33-repro

新目录。历史 V26 public CLI SHA 195ae8ec…，从 base-v32/PATCH 精确重放得到 V32 public CLI SHA 4668e00b… 再应用 V33 PATCH。集成时 V32已在目标树就只应用 V33 91行增量 hunk 和 src 新文件，其他 CLI hunk按语义合并，不能覆盖已有功能。旧 gate、历史组件全部核验SHA。

新工作区：
    bind init --source app.bundle.json --policy approved.json --approved-spec-sha256 <exact SHA> --workspace NEW.json --database NEW.sqlite --edit-profile bundle-node-signature-v1 --editable-package stock@1 --editable-package orders@1
    bind query --workspace NEW.json --pin pin.json --request '{"relation":"signature-anchor","call_node_id":"N90","max_bytes":4096}'

signature-anchor 也可直接指定唯一 qualified definition_id；从实际调用节点定位真实函数和 exact definition SHA，无按名字猜目标。随后用 preview 请求：
    {"op":"add_port","definition_id":"stock@1::Move","expected_definition_sha":"<query exact SHA>","port":"memo","type":"i64","default_literal":7}

预览返回每个真实 direct_call_migration、原调用NodeID、原 argument value NodeID、显式新 PortID、新 argument value NodeID、原/新求值顺序及摘要，且不返回完整 registry。commit 需精确 ProgramPin 和 preview_token。原有参数按各次调用的实际有序边保留；新参数显式追加到调用求值序列末尾，并不假称显示顺序/布局/求值是同一种规则。新 PortID 限定定义身份，新增表达式 NodeID 可通过原 node query/replace_node 编辑。现有包导出接口变化标记 workspace_only_release_review，没有发布或自动升级第三方库。

## 实际证据
三包、12个定义的既有真实库存业务（原6个独立 synthetic 义务，包括500请求，不是用户实际批准）。
- 初始439节点，stock.Move 真实被跨包两次调用：orders.Finish N90 旧顺序 items/sku/available_delta/sold_delta/held_delta；orders.Reserve N241 顺序 sku/items/sold_delta/held_delta/available_delta。实际原 semantic editor 迁移两个不同有序序列，新 memo:i64=7 严格追加最后一边，实际新 N440/N441，旧439身份及局部位置和原实参内容均不变。
- 明确自有 stock@1、orders@1；workflow@1整个内容/版本锁全程未改变。orders.Apply的两真实 workflow.Batch/Step调用者锁定，编辑明确 E_READONLY（不修改、不给依赖补丁）。stock.Find独立已批准观察接口改变，预览 requires_reapproval，token null，尝试提交拒绝。旧政策没有改。
- 陈旧定义摘要 E_STALE，重复 port E_PORT，陈旧 ProgramPin E_STALE，不合法的 i64 默认字符串真实 compiler E_COMPILE。错误均未发布。
- 第二种 V32 稳定编辑在 orders.Reserve 调用前局部插入语句，原调用 N241 和新 N441 路径移动但ID和摘要不变。两次并发不同新增参数只有一真实 CAS 胜出，另一 E_STALE。
- 新增 memo 的实际参数值可直接通过其稳定 NodeID 由7改9；另一个调用点仍为7。Stock.Move 真实体插入 bind memoSeen=ref memo，新增端口可直接在函数体引用，旧语句同ID移动，门均通过。最终447 live节点、6接受版本、5原样历史、每版12定义/6业务义务通过；最终公开 Step运行返回原预期 available87 held3。
- V32旧profile仍真实创建、读取原节点，signature-anchor E_SCOPE；试图以 --from-workspace 自动迁移到 V33 E_INPUT，无DB写入。

## 重要范围
只允许显式新增参数/常量默认值，且目标及所有真正静态调用者均在明确自有包范围。真实编辑器的事件重放独立核对所有原 location/kind，逐次验证实际 call/旧参数序列/原与新节点SHA、候选与结构证明完整相同；旧节点无退役，只有每个新值表达式分配新ID。嵌套同目标调用按事件顺序证明；本轮未以真实嵌套同目标额外用例验证，不宣称全种类覆盖。动态/closure/spawn 等未解析引用沿原 gate 拒绝。现有新 profile 不允许删除/重命名/retype端口、移动模块、添加数据/定义或自动迁移旧 workspace；原 V32 lifecycle 16,384 ID上限不变。全源/registry/旧业务 gate 仍运行，没有大型性能突破，也不是发布许可。

## Public source-preview note

The integrated public CLI includes this original implementation; historical component patch/receipt and exact runtime paths described above refer to the matching verified installed kit, not another mutable program or standalone source-preview bundle. See [V29 actual test entry points](../v29-tests/README.md) for small synthetic regression scripts. No historical caches, keys, large run logs, private program evidence, or compiled runtime objects are redistributed.

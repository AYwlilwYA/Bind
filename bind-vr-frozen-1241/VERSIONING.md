# Bind VR 结构版本与热修改

## 稳定身份和唯一 bind

定义 ID 代表该共享结构，不是内容 hash、路径或显示名；参数端口 ID 由图的定义固定。运行时的数据格 handle 属于单独的 heap 身份空间。在 `VersionStore` 中，一个初始不可变共享 base 图与一棵由路径索引的 local overlay 共同决定版本。每个新版本拥有不可变 resolved graph 和 overlay manifest，未变结构共享同一不可变子对象，修改只复制经过的祖先路径。数组保持显式局部执行顺序，路径索引只可访问已存在索引；要改长度/顺序须明确替换整个区域。

统一编辑操作 `store.bind(path,value,expected_version=…)`：目标存在就替换局部 subtree；不存在就创建本地路径；value 为 null 表示清除该路径及其子路径的 local overrides，透视最近的父级局部替换，或透视初始原定义；不把 null 作为结构数据写入，不破坏 base。绑定一个完整 subtree 替换该层及旧子覆盖。比如先把 `add/body` 绑定为新数组，再局部改 `add/body/0/value`，清除后者应回到该父级新数组中的值；清除前者才回到原共享定义。没有有效 local override 的 null 是 no-op。要表达 unit 使用明确的常量表达式（如 `{"op":"const","value":null}`），而不是把 unbind 当 unit。

`expected_version` CAS 在单锁下检查，validate 整候选结构，再提交一次单调版本 ID。不允许部分发布或验证器偷偷改候选。兼容性检查保守识别共享定义参数槽类型/返回/泛型/结束原因/布局字段变化、entry/共享类型布局变更；删除无公开承诺的私有定义仍必须通过整图 dangling-reference 检查。有破坏性变化需明确可信 migration admission；不自动改旧版的数据格。数据转换应由已选版本下显式迁移逻辑从旧值构造新值，经独立检查启动新根。现原型提供拒绝/显式迁移批准接口，尚未实现活跃实例原地布局迁移，不能把批准回调冒充数据转化正确性。

## 固定根、子调用、闭包和旧版回收

`store.pin()` 启动根时取最新可用 revision；子 context 通过 parent lease.child() 固定同一 revision，不通过 current 避开父版本；每次调用均从该 lease 获取定义。Heap closure 另持独立 lease，因此父 context 关闭后闭包仍执行创建时定义。新的独立根才默认使用新 head。长期持久任务保存准确不可变版本快照，在进程内仍需执行时持有 lease，重启按快照恢复，业务未知对账与内存活跃状态分开。

版本根 = 当前 head + 未关闭 lease（活跃上下文、已返回闭包、长任务/宿主保留点）。`store.collect()` 明确删除没有根的旧版本记录，不依赖 Python GC。历史 parent 仅作不可变审计 ID，不强挂载全部历史祖先。每个当前版本直接拥有其结构树；初始原定义仍由 store 持有，因为 null unbind 需要它，这与把所有 obsolete 版本留着不同。要 rollback 先保留目标 lease 或持久快照；`rollback(old,expected_version)` 用目标内容产生新 revision，旧根不被重写。若目标已回收而无备份，明确失败。

传输 `export()` 包含 store_id、version、parent、原 base、local overrides、resolved graph、content_hash、完整 transport_hash。content hash 标识 resolved 内容，不冒充定义 ID，transport hash 固定整个绑定权威，避免篡改 base 后当前结果一致而未来 unbind 改变。restore 重新解析覆盖并核对两个摘要，恢复仅那个版本，而非谎称整个版本服务历史已恢复。摘要检测不一致/意外漂移，不是抵御能任意改内容并重新算摘要的攻击者的签名。

## 验收和限制

`tests/test_heap_versioning.py` 组件实验已通过：父子 lease、闭包版本寿命、精确层级 null、同 path CAS竞争两线程只有一胜、冻结视图不能修改权威、兼容失败保留原头、显式批准后回滚产生新版本、旧版清理、完整 transport base 篡改拦截、validator 动输入拒绝。旧版保持时可查询 unchanged-subtree identity 证明共享。

真实统一引擎验收：`tests/test_engine_heap_versions.py` 先提交5,000旧根并实际调度5,000步，再在仍活跃时通过 bind 改共享 helper 中 x+1 为 x+2，提交5,000新根。实际执行包括晚创建的子 Context 共20,000激活，旧组每个输出1/v1、新组2/v2，总和15,000；一次运行3.663s，结束后释放结果、heap回收20,000格/live0、旧版1回收仅head2。另验证旧闭包在创建者退出与热改后仍保持旧版，新闭包执行新定义；旧版在闭包撤根前不回收、撤根后回收。这里不以合成计算或只检查结果总和代替逐任务版本/值断言。

当前局部改动使用持久 map/tuple 路径复制；解除 overlay 重建 affected content 后复用等价旧子树，整候选静态验证，未实现多进程版本 CAS/磁盘持久版本 DAG、已部署任意布局的自动迁移或热变更运行时自身代码。对接口安全的显式兼容检查不是全局业务证明。

布局迁移的实际组合实验（无新迁移 opcode）：旧 main 接受 record{x:i64} 返回 x；普通 checked Bind 结构 upgrade 从旧值构造 record{x:i64,y:i64}，取实际 x 并新增已指定 y=2。改变 main 接口的静态有效候选默认被 compatibility 拒绝；显式接受迁移后，新根使用刚才实际执行 adapter 得到的新值并返回5，已提交的旧根仍运行旧版返回3，原旧值保持{x:3}。这证明的是显式新根数据迁移路径，不是并发修改老实例布局，也不是自动发现任意数据迁移算法。

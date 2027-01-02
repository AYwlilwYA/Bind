# 用 Bind 维护真实编译器：先查调用关系，不改全文件

以公开 Mother 编译器图的 118 个定义为例。这里不是另建小图：直接使用原 [大型 Mother 真实维护实验](LARGE-MOTHER-WORKFLOW.zh-CN.md) 中实际已接受 r2 的 **原 current-flow 工程**。这次只读导航，没有新的编辑、门禁证明、审批或提交。

如果你需要调整编译器前端的 `check(source)`，先查谁调用它、参数怎么连接，再确定影响范围。以下命令从仓库根执行，CTX 必须是自己旧工程的实际工具与当前 Pin。如果尚无 context，用原学习根、原 locator 与真实已确认 Pin 创建：

```sh
./bindlang --locator "$LOC" --pin "$PIN" context --repo "$REPO" --learning "$LEARNING" > "$CTX"
./bindlang --context "$CTX" tool-info
./bindlang --context "$CTX" graph --max-bytes 8192 refs 'Bind.Compiler.Front@1::check'
./bindlang --context "$CTX" graph --max-bytes 8192 ports 'Bind.Compiler.Front@1::check'
# NODE 从上面的实际 refs 取；示例工程中的 N19755 不适用于其他工程：
./bindlang --context "$CTX" graph --max-bytes 8192 node "$NODE"
./bindlang --context "$CTX" graph --max-bytes 8192 refs 'Bind.Compiler.Front@1::check.with_budget'
./bindlang --context "$CTX" graph --max-bytes 8192 affected --definition-id 'Bind.Compiler.Front@1::check'
```

实际查询得到：

|定位|实际稳定身份 / 参数绑定|这对维护意味着什么|
|---|---|---|
|前端 `check`|source / port:39，类型 any|参数通过 PortID 连线，不靠显示名；但 any 不是强静态结构保证。|
|前端 `lower` 调用 check|N11048，N11047 → port:39|必须同时审查此调用点。|
|顶层 `compile` 调用 check|N19755，N19754 → port:39|真实跨包调用；进一步查 N19755，确认其值为 `check(graph)`，指纹与 refs 返回一致。|
|check 调用 `check.with_budget`|N3528，N3526 → port:188 (source)，N3527 → port:189 (work)，求值顺序 0、1|check 不是叶函数；更改其输入/预算契约还需要审查下游，不应全图盲替换。|

四次 refs/ports/node 查询皆在 8192 字节预算内返回真实 r2；原数据库、WAL、SHM、独立规则、locator、两个 Pin 的字节 SHA 全保持。当前旧工具对本 own-graph 的 `affected` 真正拒绝：E_SCOPE，bounded original own-graph queries only。因此这里只确认了实际直接调用关系，**尚没有完整自动反向闭包**，不能据此认为所有间接调用都覆盖。

实际根命令墙钟约 27.8 秒（refs）、27.3 秒（ports）、23.8 秒（node）、25.6 秒（下游 refs）；affected 拒绝仍约 20 秒。这里只是一次共享主机实测：返回数据小，不等于查询成本小。此前 [索引候选的独立新工程对照](LARGE-MOTHER-WORKFLOW.zh-CN.md) 证明有加速方向，但原引擎和候选的 Pin 不互换，不能在此旧工程冒用候选。

**下一步的实用缺口：** 在正规 own-graph 工具中统一有界反向索引、真实传递影响及局部身份重查，让这类维护既能找到所有受影响定义，又无需为每个小查询重构全图；继续收紧实际输入类型和独立业务约束。先在真实新工程验证正确性、查询成本、CAS与旧身份拒绝，再用于长期大型软件维护。一次只读导航不等于大型软件长期维护已完成。

## 实际实现的下一处优化

当前旧根代理每个 `graph` 查询只启动一次真正的 `project source-local query` 并传实际 Pin，返回体小但原 workspace 查询路径前后各做 head 验证，另有原 historical anchor 的 head。own-graph 原验证、多次 direct wire/registry/inverse 及全表扫描仍发生。原历史同118定义 profile 中，一次查询的24.223秒自身统计里4次 wire 累计19.307秒、3次 head 累计18.983秒（相互嵌套，不相加）；另一个实际独立候选 Mother profile 查询逻辑自身累计0.104秒，完整验证仍占主要部分。上述是历史或独立候选的实测 profile，不把全部当前旧根27秒精确归因。

已有独立索引候选在两个分别真实接受的118定义工程对照：query 四对中位16.445→10.165秒、preview 三对42.917→21.708秒、commit一对100.788→36.360秒，原 Gate/IR/哈希与逆转换检查保持。还没接入本次实际旧图；候选和旧引擎 Pin 不互换。下一阶段可先尝试同一真实只读、完整认证快照内的少量有界多查询，末尾仍复核原 head、引擎、DB/Pin。不能省去身份或授权验证来换速度。原 `affected` 的 own-graph relation 目前不允许，未来需从实际 `local_graph_origin` 及稳定身份核对全拥有范围，而不是伪装应用库锁。尚未实现新批量或新传递索引。

[一次认证查询多个局部图对象的源码候选](../bind-graph-navigation-batch-research/README.zh-CN.md) 已有纯fixture 2正14负，原实际旧工具 E_SCOPE，未物化/注册/大图实跑；不报告提速。它不是本图的当前可用命令。

[Own-graph 反向影响分析最小语义设计](../bind-own-affected-design/OWN-AFFECTED-DESIGN.zh-CN.md)：仅三份精确源设计与语法检查，尚无完整身份闭包、新引擎或真实查询验证。新 engine 必须正规建立独立新工程；不可使用此处旧 Mother Pin。

[同一527件源码候选已在内存收敛导航批组及own影响设计](../bind-unified-source-527-navigation-research/README.zh-CN.md)；尚未形成正规新工具，不使用本旧Mother的Pin试用。

# Wave2：Bind 自身的语义检查器（独立草稿验收）

结论：第一波固定点来源不变。在另一份纯 Bind 程序中，已经实现逐步扩大
的检查规则，而不是给 C++ 增加一个“理解 Bind 程序”的特殊原语。此文件
记录源检查器层的实际结果；完整第二代 lowerer/loader/codegen 贯通、固定点
和独立业务验收属于单独的发布门槛。

## 保留的单一权威接口

`check(source:any) -> any`。失败为 `{ok:false,code,path,error}`；成功为
`{ok:true,effects:{[DefID]:{effect_mask,requires_atomic}}}`。标准入口的资源
预算固定，测试内部入口仅可降低；源程序不能给自身提高预算。稳定 DefID
和 PortID 检查发生在 Bind 内；参数顺序不影响连接，实参有序边保留求值
顺序。下游应接收同一源在受控 pipeline 中实际产生的成功回执，而不是
用户提供的可伪造 `effects` 对象。真正的 IR loader 还会独立校验。

## 分阶段实际证据

独立 drafts 依次由小到大，后一步继承前一步。writer 只组装 compiler
本身的图，不读取待编译业务程序以执行任何检查规则。

| 草稿 | 新增规则 | 独立定向对照 |
|---|---|---:|
| `checker_exits.json` | 多出口、显式 reason、返回包装及路径覆盖 | 9/9 |
| `checker_resource_exits.json` | 单类型与累计派生资源限制，构造前预检 | 7/7 |
| `checker_generics.json` | rank-1 直接泛型同一化、符号参数、代换前资源预测 | 13/13 |
| `checker_sync.json` | cell、闭包、部分泛型捕获、invoke、效果传递 | 11/11 |
| `checker_async.json` | emit/wait/spawn/join、原子事务、共享状态、外部能力 | 34/34 |

上述数字是各阶段独立运行验收，不是全语言覆盖率、也不是全项目累计单测
数量。第一波原 checker 的 70 项验证另有回执，不计入此表。最后 `checker_async`
49 个定义，SHA256 `5201472e5e8c73ac094a9b100808aad2c9a1b9bc23bf51758db18d65789d3f09`。
最终实际接受九份真实冻结 VR / native graph，共 112 个定义；再检查自身
49 个定义，共 161 个定义的 `effect_mask` 和 `requires_atomic` 与独立 C++
Stage0 translate 逐字段相等。检查自身真实 11,371,649 次 dispatch，需明确
使用100M编译步骤预算，不能说默认10M预算可完成；大类型测试也确实记录
12,702,357次 dispatch。小型图回执见原始证据，不以提高预算掩盖逻辑资源
拒绝。

### 资源与效果是同一架构中的独立约束

- 单类型16,384逻辑节点、1MiB逻辑字节、深度160；泛型代换和增长的
  record 在生成超限结构前预测，累计 type_work 2M节点/64MiB 字节。
  环境复制、控制分支复检、结果推导每次都消耗同一个 remaining work。
  共享底层值不使递归逻辑结构的重复出现逃预算。独立小预算试验证明
  普通小图允许而大量定义链累积拒绝。该计量不是业务运行时资源额度。
- 对普通调用/known invoke/spawn 使用稳定目标的直接边，从每个定义的
  本地效果出发，利用反向依赖的单调工作队列传播 effects；effect 位不因
  函数有环而无限增长。`requires_atomic` 对未保护的共享写向调用者传递，
  spawn/entry不得带未满足事务要求。atomic禁止直接及经同步helper间接的
  非事务效果、嵌套atomic或直接end；不允许将host调用标为纯。动态invoke
  保留动态效果，实际目标/参数/能力仍由运行时检查。
- Import声明只是精确的固定 package/version/operation/ABI/port/types
  约定，不是授予能力；同一provider的冲突签名拒绝。当前ABI支持 unit、
  i64、bool、bytes的list<i64>、平铺i64/bool C布局record和名义opaque
  resource；没有任意pointer/symbol、嵌套C结构或未实现text ABI。允许等待
  `@callback/<ID>`，禁止源emit伪造callback-origin事件，授权/TTL/typed
  ingress仍归可信运行时；静态等待值采用已约定的动态包装。

### 边界

这些是源检查器及效果元数据的实测；检查器存在 `any` 动态兼容，以及与
Stage0 在部分多重畸形输入中可能不同的首个诊断优先级。这不是证明每个
任意源程序/资源权限/外部副作用或业务需求的完整正确性，也未单独证明
所有特性经过Wave2自举AOT。包锁/授权、runtime generic witness、动态
闭包实际签名、资源句柄的活性和业务合同由后续已有独立关卡负责。语言
内 nested atomic 按冻结V1.1拒绝，不冒称支持（SDK savepoint另有实现）。

## 回放

根目录 `stage2-tests/checker_seed_driver.cpp` 为独立 harness。其 C++ seed
只翻译 compiler graph，不翻译/预验待检查源；源作为普通 JSON Value
送给真实 Bind `check`。Stage0独立 translate 只作后验比较。重现最后定向
34项：`python3 stage2-tests/checker_wave2_async_cases.py`。它要求已有由
harness构建的 `stage2-evidence/checker-temp/checker-seed-runner` 和Stage0
`build/bind`。原始记录：

- `stage2-evidence/checker-exits-draft-cases.jsonl`
- `stage2-evidence/resource-meter-{walk,project}.log`
- `stage2-evidence/checker-resource-exits-cases.jsonl`
- `stage2-evidence/checker-generics-cases.jsonl`
- `stage2-evidence/checker-sync-cases.jsonl`
- `stage2-evidence/checker-async-cases.jsonl`
- `stage2-evidence/checker-async-draft-final-actual.log`
- `stage2-evidence/checker-async-effect-final.json`

第一波冻结 `compiler/checker.json` SHA256 `9294d08455a0955f1607ef7a52f5b212598acff2a66ab7f81dbf7c78cbe4d724`，
`compiler/master.json` SHA256 `fdcab78eac2bc1ef257b2d2923d2ede83e357df7747ad2190e0ae5d73423255d`；
上述试验结束后二者仍相同。

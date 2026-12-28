# Bind VR 语义规范（统一运行时原型）

本规范定义本轮新图编码和验证边界，字段与 runtime/checker.py、runtime/engine.py 协调。bind 是唯一结构编辑操作；op 表示通用计算与激活。字段遗漏、未知字段、未知原语、引用或端口缺失必须拒绝，不靠业务名补足。

## 1. Graph、Definition、Port、值

    Graph      = {schema:1, entry:DefID, defs:{DefID:Definition}}
    Definition = {params:{PortID:Type}, returns:Type, body:[Activation...],
                  exits?:[Reason...], type_params?:[TypeParamID...]}
    Type       = i64 | bool | text | unit | any | group | task | context
               | TypeParamID | {list:Type} | {record:{FieldID:Type}}
               | {cell:Type} | CallableSignature

DefID/PortID/FieldID 为非空字符串，作用域内唯一。exits 缺省 ["value"]，非空且无重复。TypeParamID 在定义内声明，不重名或覆盖基础类型。any 是动态边界，不能从它宣称静态类型安全；已知具体类型约束必须相容。local 类型自动推导，不额外声明每个 local type。

JSON literal 有明确类型：整数严格 signed64、bool 不当整数、text 有效 Unicode、null 为 unit，数组为动态值序列，对象为记录。非JSON对象、NaN、浮点语言 literal、循环JSON容器、非文本键拒绝。运行时 Heap Ref/Closure 不是裸 JSON 地址。共享容器按逻辑出现次数计规模；先限额和循环检查，再遍历/Hash，超限不是业务普通失败。

## 2. 唯一 Bind：两种明确目标域

### 2.1 结构版本

VersionStore.bind(path,value,expected_version,migration?)：路径指定结构目标；值非 null 创建/替换本地覆盖，裸 null 仅解除本地覆盖，恢复可见父覆盖/原始定义。解析完整候选后检查，成功生成新不可变版本；失败保留 head。兼容性有明确接口/布局比较，不兼容需显式迁移，不转移在跑实例。

### 2.2 Context 格

ActivationBind = {op:"bind", target:LocalID, value:Expr | null}

先算右侧再修改左侧。缺失创建新局部格，存在则改原格，使捕获此格的闭包仍可见变化。null 解除当前局部名及其根，并非删除仍被捕获的格。函数参数是该实例初始局部绑定，解绑定后该姓名不再解析，不能访问其他实例的输入。定义覆盖层的继承查找另有明确语义。实际 unit 使用 {"op":"const","value":null}。

checker 进行确定绑定分析：ref 前局部必须存在；已知局部格不无声换成不相容类型；显式解绑再创建生成新格；分支合流仅保留可达分支均存在的绑定，循环 reentry 也检查。动态类型边界由运行时补充检查。

## 3. Expressions

| Op | 精确字段（均含 op） | 规则 |
|---|---|---|
| const | value | JSON literal 推导类型；字面内长得像 ref/call 的字段不是执行节点。 |
| ref | id | 当前 Context 局部格的值；不凭显示名查其他实例。 |
| record | fields:{FieldID:Expr} | 按稳定字段键排序求值构造记录。 |
| list | items:[Expr...] | 数组顺序求值，动态长度。 |
| prim | name,args:[Expr...] | 通用 primitive catalog；显式顺序，and/or短路。 |
| call | target:DefID,args:[Edge...] | 固定当前版本定义，按边序求值，再按 PortID 绑定。 |
| closure | target:DefID,captures:[Edge...] | 可只捕获参数子集；ref 捕获实际局部格，其他表达式新捕获格；固定定义与版本。 |
| invoke | value:Expr,args:[Edge...] | callable 明确的目标；精确连接剩余端口。 |

Edge = {port:PortID,value:Expr} 是**唯一权威有序输入连接表示**。检查后的 call/spawn 需满足：
    
    set(input_edge.port) == set(target.params.keys)
    每个port仅出现一次
    Type(expr) 与相应参数的实例化Type相容

closure captures 允许子集；invoke 精确覆盖未捕获端口，禁止重绑捕获槽。动态 any callable 在运行时校验端口，不把未知当作缺线已证明正确。argument map 的键顺序和展示顺序都不参与求值顺序。没有人工维护的第三份参数表、名字重载解析或函数副本。

类型参数由对应实际类型单向推断；重复变量一致；无法推断的参数拒绝。捕获可确定部分类型，invoke 推断剩余类型口。代换为 capture-free 的一次性替换，不把相同名字的两个作用域 T 混为一谈；先估算逻辑类型展开节点/字节/深度，不先复制指数结构。运行采用动态值与已检查接口，未声称完整高阶泛型、任意存在类型或名义 ABI。

### Primitive catalog

实际签名使用 runtime.checker.BUILTIN_PRIMITIVES。add/sub/mul/div/mod、比较、严格类型相等、布尔、select、len/get/append/remove/concat、is_list/is_record、alloc/read/write、cell_read/cell_write、group_new/close/cancel、context_id、now。int_add/less 是旧实验兼容别名，不是新业务机制。div/mod 使用向零截断的整数商及对应余数。

get 索引列表或读取记录字段；负下标或缺字段 trap。len 接受 list/record/text；append/remove 返回新列表；concat 连接 text。map/filter/reduce 由动态列表、keep、call/closure 组合。

alloc(value) 返回 Heap cell Ref；read/write 访问这种格，write 返回 bool。cell_read(key)/cell_write(key,value) 是 CellStore 管理的共享格，与 Heap Ref 的生命周期不同；共享 write 只在 atomic region 中允许。

可信宿主提供明确签名和执行函数，而非任意 JSON 名称自动授权执行。check(graph, primitives=...) 的额外签名例：

    {"host_operation":{"arity":2,"params":["text","any"],"returns":"any","effect":"external"}}

不得覆盖核心原语。宿主必须诚实标效果，不能把真实不可回滚动作假标 pure 绕过事务。业务图没有执行任意宿主代码的权限。

## 4. Activations 与结束原因

| Op | 字段（均含 op） | 规则 |
|---|---|---|
| bind | target,value | 局部格绑定/解除。 |
| activate | mode,cond,body,else? | once 条件一次；keep 反复检查 cond、执行 body，false 时执行 else 并结束。cond 为 bool。 |
| end | value,reason?,target? | 仅结束当前 Activation，target 缺省 current；拒绝定义名/任意亲属当结束实例。reason 须属于当前 exits。 |
| emit | event,value,target? | Active 产生事件，target 缺省当前context，不允许 atomic 内执行不可回滚事件。 |
| wait | event,target,timeout? | 等匹配 inbox 或超时，恢复后 bind {status:"event"/"timeout",value:...}；timeout 非负虚拟毫秒，禁止 atomic 内等待。 |
| spawn | group,target,args,bind? | Active 向开组登记目标定义任务；连接全部端口，可绑定task ID；组容量受限。 |
| join | group,target | 组停止登记且所有登记任务终态才完成；按登记顺序绑定终态记录列表。 |
| atomic | body | CellStore 原子读改写。禁止 nested atomic、当前 frame end、wait/emit/spawn/join、外部/时间/heap 非可重放操作、closure allocation/invoke。直接同步 DefID helper 可在本事务执行并返回自己的 frame。 |

顺序来自 region body 数组、表达式明确输入序列及事件调度，不来自对象键。end 只提交一次终态，未声明结束原因拒绝。checker 保守检查所有有限语法路径 end 覆盖；不保证无限循环/递归终止，由预算/取消处理。

当前虚拟 Engine queue 按 (due_time,priority,sequence) 排序；默认 cancel rank=0，外部 post rank=5，wait timeout rank=10，允许宿主/图显式事件优先级；durable 协议另接受图给出的优先级。不能把支付特定时序写死成运行时业务规则。wait 使用 generation，旧 timeout 不得结束新轮等待；事件按实例身份路由。

## 5. Context、持有及版本

Context 有唯一实例ID、根ID、父实例、目标DefID、固定版本租约、局部格根、执行续点、等待与取消状态。普通子调用继承父版本；closure invocation 使用其固定版本。新根运行固定当前已发布版本。定义/实例不复制；运行时不跟随临时最新图。

定义只读，版本库复用。局部格及闭包按显式 Heap root 可达持有。frame 结束释放自身根；捕获格不会随原 frame 消亡。组任务/等待/根结果仍有实际持有根，用户释放结果后可回收。generation 防止旧引用错误复用。内存资源释放不同于外部业务确认。

Active 可授权发动作；Expired 禁止新动作，仅按已批准事件/清理路径处理迟到确认；Closed 不再执行原调用。TTL 终止释放本地资源，Unknown 外部操作仍保留最小身份与对账证据。持久恢复绑定原版本、操作键及参数身份，禁止已完成副作用重放。当前持久恢复边界是 durable journal 事件及状态，不保证任意 Python 栈/heap 内存镜像恢复。

## 6. 自动推导与不可声称的证明

runtime.checker.check(graph, primitives=None) 无副作用，失败抛 CheckError(code,message,path)。analyze 在相同 gate 派生各定义传递 effect/读/写集合、spawn 目标及 requires_atomic。精确字面 cell key 记录该 key，动态 key 标 *；运行时事务记录实际集合。spawn 子任务单独检查，不假装父同步事务中的局部访问。递归通过有限定义效果集合的固定点求解，不展开递归身体。直接共享 write 若缺本地 atomic，标记需要外层事务的 helper；根入口和独立 spawn 不可缺失边界。动态 invoke 无法保证原子重放安全，VR 暂全部拒绝 atomic 内 closure invoke。外部、时间、heap 写及等待不可在重试事务执行。

此 checker 不证明任意动态类型、全部调度、死锁自由、完备业务结果或宿主安全。独立场景应观察值/状态/事件/错误/版本归属。V2 flat graph 与本轮统一 IR 的迁移是另一个兼容工作：已有等价场景 VR 图及统一 VM 证据，不声称任意旧图及全部原始变异都能自动无损翻译。原 V2 文件保持只读，实际重现范围逐项报告。

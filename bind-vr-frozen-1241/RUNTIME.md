# Bind VR：统一运行时（执行能力，不是业务模板）

## 唯一执行核心

`runtime/engine.py` 的 `Engine` 使用同一个 checked JSON 解释路径执行所有结构。`runtime/checker.py` 先检查结构、参数端口和基本类型/effect；`runtime/versioning.py` 提供不可变定义版本和稳定定义 ID；`runtime/heap.py` 提供真实逻辑对象表及 mark/sweep；`runtime/concurrency.py` 提供共享数据格的原子事务和真实线程组。旧 V2 两个专用解释器不在执行路径中。旧 flat dotted JSON 使用显式重绑定迁移例，不宣称可任意原样导入。

### JSON 执行视图

顶层 `{schema:1,entry:DefID,defs:{DefID:{params:{PortID:Type},returns:Type,exits?:[ReasonID],type_params?:[TypeParam],body:[Activation...]}}}`。参数 ID 是身份。调用 `args` 是**一组有序边** `[{port:ParamID,value:Expr}]`：每个目标端口正好绑定一次，列表顺序仅决定求值顺序，不按参数声明/JSON map 排列猜测身份。闭包 `captures` 为部分端口边，剩余端口由 `invoke` 提供。

表达式：`const/ref/record/list/prim/call/closure/invoke`。record 按字段 ID 排序，list 和参数边按显式顺序。除 checked 原始运算和注入的通用 host primitive 外无 Python eval/exec或具体业务规则。`prim` catalog 由 checker 定义；外部 primitive 必须同时提供签名与实现。整数精确 i64，溢出、除零、越界报错；and/or 短路。动态 `any` 不代表静态类型已证明。

激活形态：

- `bind {target,value}`：当前运行上下文中创建或改写本地格，裸 JSON null 解除绑定（`const(null)` 才绑定 unit）。现存本地格更新维持格身份，其他捕获者可观察它。结构定义只由 VersionStore.bind 修改；运行时 bind 不偷偷编辑共享定义。
- `activate {mode:once|keep,cond,body,else?}`：once 检测一次；keep 在 body 结束后重新检测条件，false 走 else 并结束。条件、body、事件等待均是图内绑定。
- `end {reason?,value,target?:current}`：必须走该定义的已声明结束端口，默认 `value`。没有隐式成功返回。多退出定义的调用返回 `{reason,value}`，调用者可以据此激活。根结果附真实 status/reason/value；失败与取消不伪造成成功出口。
- `emit {event,value,target?}`、`wait {event,target,timeout?}`：目标是上下文身份，缺省发送至自身。wait 只消费该上下文相符的事件，接到 `{status:'event',value}` 或 `{status:'timeout',value:null}`；无回执不会被推断为业务失败。
- `spawn {group,target,args,bind?}`、`join {group,target}`：动态注册子任务、汇合真实终态。`group_new(limit,max_pending)` 限同时活动和等待积压；达到边界明确 E_BACKPRESSURE。`group_close` 封闭外部生产者；已登记运行中 worker/调用链仍可派生任务直到终态，join 仅在已封闭且所有已登记任务终态时完成。按注册顺序返回结果，不取最先结束者冒名。`group_cancel` 只取消对应组内任务。
- `atomic {body}`：共享 CellStore 事务区域，具体读写集合由执行动态记录，同一 checked VM 同步执行内部结构和普通直接调用，冲突重试。禁止跨等待、真实 IO、heap 变更、动态闭包捕获写入和群组激活。嵌套 atomic 和在区域内直接 end 暂拒，helper 正常 end 可返回。词法参数只作为尝试前快照，不宣称任意可变 heap 捕获是共享 CellStore 事务的一部分。成功提交后才安装尝试内局部绑定变化，每个提交实际记录 reads/writes 版本与 attempts；取消若发生在已提交之后不能撤销历史提交。

## 上下文与事件调度

每个根、普通调用、闭包调用、动态注册任务具有独立 Context ID。子调用继承父链版本；调用闭包使用它自己持有的版本租约。已注册未 admission 的任务也持有版本。根启动默认 pin 当前版，热修改不重解释旧帧。内部 expression/activation driver 用显式 generator 栈，调用产生独立上下文、父等待子返回，递归深度不依赖 Python 调用栈。取消按迭代 postorder 关闭整条子树而不碰独立根。

调度器虚拟整数时钟、按 (time,priority,insertion) 排外部事件，每次事件后把 ready 微激活按队列推进到下一个等待/完成。因此同刻已授权成功与取消的先后由明确 priority 决定，不是字典遍历顺序。虚拟时钟不模拟 CPU 时间；持续无等待计算由 instruction budget 截断。`run(max_steps=N,until=T)` 可真实暂停继续，未结束的根不能当完成结果。`Engine.post`, `Engine.cancel_at`, `Engine.expire(ctx,ttl)` 是通用外部事件接口。Expired 上下文及其后代不得开始新业务动作（普通 helper 调用不能绕过祖先状态）；仅明确 `allow_expired` 的事件可继续路由，TTL 到期关闭。到达已关闭上下文或未经授权过期上下文的消息仅记录 late evidence，不执行业务；长期对账属于持久宿主。

**真实并行和模拟调度区分**：同一 Engine 的虚拟队列不称为多线程；真实 TaskGroup 可以并行启动相同 JSON Engine 的独立根，各自持有运行堆、共享 CellStore/VersionStore，采用 per-cell 乐观事务和短提交锁。当前不允许将普通可变 heap cell 作为多线程读改写的一致性替代。共享 CellStore 中应放值而非其他 Engine 的外部 heap Ref；在所有参与执行静止的 GC 安全点读取共享根值。跨 Engine 同堆并行回收屏障尚未证明。

## 逻辑值、闭包、回收

堆中 definition version、capture/binding cell、data cell、closure、host resource 区分 kind，handle 带 heap ID 和不复用的对象 ID，非可运算地址。`closure` 捕获 `ref` 对应的实际本地格；普通计算表达式的捕获保存独立格。闭包离开创建其的 Context 后仍靠实际引用活着，不靠保留整帧。公共 `Heap.get`、外部 host 参数和 Engine 结果必须 detached；内部 `_view` 为 runtime-only copy-on-write 快照与预计算 Ref 边，读长度/索引不复制整个值且不重复遍历引用；语言表达式不修改借来的容器，构造/append/remove 产生新值，heap.write 原子换快照。旧读视图不会被更新原地污染。

活动局部格和表达式在挂起期间的捕获 Ref、待注册参数、未消费事件、group row、外部持有结果均是根。每条根完成/取消释放格和版本 lease；只保存根结果和组所需子结果，不无期限保全所有中间调用的 payload。明确 `release_result(id)` 或用户持有的 heap root token 决定外部引用寿命；不能以 Python host 变量存在判断逻辑生死。`collect()` 在静止安全点 mark/sweep，随后回收未 pin 的结构版本及运行时 definition cache。事件历史的 handle 输出是检视符号，不是可导入的新 authority。当前是 stop-the-world，尚未实现增量/并发 GC、生产级堆布局或本地机器码。

## 通用边界

运行指令预算默认 10,000,000。逻辑可观察值上限 2,000,000 tree nodes、64 MiB 估算 UTF-8+结构开销、192 层；Ref 是句柄叶节点。重复共享的普通 JSON 子树按逻辑出现次数计数，raw Python cyclic container 拒绝，真正语言循环以 Ref 边表示。外部输入、结果和 host 参数先预估再 detached；concat 在拼接前检查 UTF-8 总量，append 检查逻辑结构增长。该上限和动态任务积压容量不是精确 RSS/CPU/OS 时延限制。`E_RESOURCE/E_BUDGET/E_BACKPRESSURE` 是明确不完成；不能当业务成功。

持久宿主通过真实事件入口重启 checked graph，并原子保存显式业务状态、事件身份和 outbox/receipt。Python generator continuation 没有被序列化，也不称重放了隐藏调用栈。外部能力通过注册的 host 接口，实际服务幂等由宿主协议/独立模拟服务证据验证；Engine 自身不做网络、支付、真实退款或远程取消承诺。

## 入口与验收

```python
from runtime.engine import Engine
engine = Engine(graph_or_VersionStore, cells=shared_cells)
root = engine.submit('DefinitionID', {'port': value})
engine.run(max_steps=100)
# 此时可继续执行或显式取消，而非事后 trace 回放。
engine.run()
result = engine.result(root)
engine.release_result(root)
engine.collect()
```

`Engine.call(target,args)` 为便利的运行至该根返回接口（单 value 端口直接返回 payload，多出口返回带 reason 的对象）。结束结果仍留有 `engine.last_context` 可核对与释放。CLI/迁移/持久化/真实线程验收采用同一 engine，见各组件测试与最终 RESULT/BENCHMARK。

本组运行时专门测试 13 项：非对称稳定 ID、显式结束、once/keep、priority 同刻反转、TTL、授权迟到事件、未知 host 类型/异常、动态群组 seal 后 worker 派生、部分失败/取消/backpressure、跨格原子事务及 rollback、深递归取消、资源扩张负例、Expired 祖先禁止通过 helper 发起新动作。旧 V2 闭包迁移实际得 16→26、隔离 106、被保留链 310、10001 层递归 50005020；不靠 Python GC 证明生存。COW 接入前后启用同一绑定图，不更改业务规则。完整压力数字由独立执行记录更新。

同一动态绑定图实际执行0/1/100/10000/100000元素。资源门最终版100000无等待：2,000,018 dispatch、峰活动1、35.091秒、maxRSS208936 KiB、回收100006格、live0；100000等待任务：2,200,018 dispatch、峰活动8、积压99992、虚拟12500、44.639秒、maxRSS299860 KiB、回收200006格、live0。均逐结果与2×输入索引核对；虚拟等待型压力不称为OS并行。资源门前相应等待型35.634秒、295400 KiB，输出一致。最后祖先过期检查单独13/13专项回归，不改变以上纯任务图逻辑；封版全量复跑另见RESULT。

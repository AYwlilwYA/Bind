# Bind VR：统一设计决策

## 核心答案

Bind VR 不把文字函数的位置参数、手工引用计数或业务专用指令重新塞回语言。**结构由 Bind 描述并修改；Context 负责一次运行的身份、状态、归属和生命周期；Activation 消费事件并执行结构指定的计算。** 三个概念各有不可替代的职责，不是三份互相重复的程序源。

“唯一结构编辑操作是 bind”不等于“机器只有一条指令”。加法、值构造、原子提交、事件等待和受控外部请求是通用计算/运行机制，不是编辑结构的第二套命令。把它们隐藏到 pay、scan、recurse 等特殊业务解释器中反而违背原则。

## 1. 一份可检查的结构源

实际统一可执行图采用 JSON 对象：schema:1、entry:DefID、defs: {DefID: Definition}。定义拥有稳定参数端口、结果类型、可选结束原因与类型参数、局部有序激活区域。定义只保存一次。调用只保存目标 DefID 及自己拥有的有序 {port,value} 边。**端口 ID 决定输入连给谁；边数组的顺序决定求值顺序。** 字典键顺序不决定执行，参数字典展示重排不重绑旧值。

    {
      "schema": 1,
      "entry": "main",
      "defs": {
        "main": {"params":{},"returns":"i64","body":[
          {"op":"end","value":{"op":"call","target":"add","args":[
            {"port":"b","value":{"op":"const","value":2}},
            {"port":"a","value":{"op":"const","value":7}}
          ]}}
        ]},
        "add": {"params":{"a":"i64","b":"i64"},"returns":"i64","body":[
          {"op":"end","value":{"op":"prim","name":"add","args":[{"op":"ref","id":"a"},{"op":"ref","id":"b"}]}}
        ]}
      }
    }

结果是9。a仍连接7，b仍连接2，虽然先求b的值。增加 a1 后，编辑器投影出所有调用缺少的输入槽；未连全的候选不能通过已检查图 gate。不能猜默认值或按新位置重绑旧值。用户明确给出新值和需要确定的执行次序后再提交。V0.5位置参数迁移工具仍是旧版本兼容工具，不是VR原生端口形态。

### 唯一结构修改

VersionStore.bind(path,value,expected_version) 是结构版本编辑唯一入口。目标可创建/替换；裸 null 删除本地覆盖，透视最近继承的父级/原始定义。共享源不被覆盖物偷偷改写。解析完整候选、检查、预期版本比较及接口兼容后才能发布。需表示实际空值时用 {"op":"const","value":null}，它不同于解除。局部运行变量同样使用 bind，在 Context 数据格中操作，而不是修改定义。

显示名称、局部类型信息、调用图、读写集合和流程时间线都由图/运行证据推导，不要求AI另维护一份代码地图。runtime.checker.analyze 是已经存在的派生分析入口。

## 2. 少数可组合的数据和计算

- 基础值：精确 i64/bool/text/unit。溢出、除零、索引错误明确 trap；any 是动态类型边界而非静态证明。
- 数据组成：动态 list、record。普通值按值语义；构造记录字段按稳定键排序求值，数组按顺序。无需独立 map/filter/fold 专用引擎：普通 list 操作与 keep 激活组成遍历、转换、聚合。
- 类型端口：例如 Box.make<T>(value:T)→cell<T>，Box.get<T>(cell:cell<T>)→T，复用原定义。checker 由实际端口推断 T。不可推断的类型参数拒绝；原型运行态采用动态值与已检查接口，未声称完整高阶类型系统和原生具化编译。
- 调用/闭包：闭包含固定版本、固定定义及捕获数据格引用；普通调用不复制定义。捕获 ref 持有实际原格，非 ref 捕获表达式产生独立格。调用者只连接自己的剩余输入。
- 结束原因：定义声明有限 exits，end 仅结束当前实例，reason 必须声明。单一 value 调用返回值，多原因返回含 reason/value 记录，由普通条件激活路由，无需每种业务错误都造新异常指令。

Activation 含 once/keep 条件区域、end、事件 emit/wait、任务组 spawn/join、共享原子区域 atomic。它们是统一执行器的控制/效果机制，非额外的结构编辑权威。

## 3. Context：身份、捕获、内存及版本

定义ID与运行实例ID分离。调用、动态任务产生新 Context，各有局部格、父调用关系、返回位置、事件队列及固定版本。局部 bind 创建/修改同名格；裸 null 解除当前局部根，捕获仍可独立存活。函数参数是当前实例初始局部绑定，解除后不访问其他调用的同名输入。定义覆盖层才有继承透视。

内存采用显式 Heap/Ref 根追踪。根包括活跃上下文数据格、闭包持有、临时值、任务等待对象、用户持有结果；沿实际数据持有关系标记。调用边不是永久数据持有边。旧版由活跃上下文、闭包及持久任务实际固定，最后根消失后才收集不可达数据/版本。目标是语言级回收机制，不能拿 Python 自带 GC 的行为作证明；参阅 MEMORY.md。

新根固定最新已检查版本；子调用继承执行链固定版本；已存在的跨版本闭包保有自己明确固定的定义版本。各调用都有明确来源，不能混读最新图。热编辑产生新不可变版本，旧实例继续旧图；接口布局变化保守拒绝，直到有显式迁移。原型采取 COW/版本租约，闭包持有与版本回收相关。

## 4. 动态集合、事务与并发

一个定义可以依据实际集合动态产生 N 个任务，不复制静态图。组登记/关闭必须明确，join 唯一完成条件是**停止新登记，并且所有已登记任务达到终态**。待运行容量、并发限额、取消、失败、结果汇合属于通用激活。虚拟事件调度与真正 OS 线程池分别验证；前者不能冒称物理并行。

共享一致性不依赖全程序串行。CellStore 事务的读写集合自动记录，锁/CAS 仅保护相关格及提交。共享加一必须把读、改、写作为完整事务，而非只锁写入。可重放计算允许重试；wait/emit/spawn/join、外部IO和非可回滚 heap 操作不可在事务内执行。直接同步 DefID helper 可在原事务执行，但 VR 暂禁止 closure invoke/alloc 在 atomic 内，以免别名捕获的格在事务回滚前已被修改。局部尝试结果在提交后安装；共享业务状态使用 CellStore，不能用局部变量绕过原子边界。

checker 从同步调用图推导传递效果及可静态识别的共享格读写集合：固定 literal key 精确报告，动态 key 为 *。运行时记录实际 key 集。未知动态 invoke 无法证明安全时拒绝进入事务。并发协议与量测参阅 CONCURRENCY.md；不能把静态 read/write 汇总当全部调度已经证明。

## 5. 过期不等于失败，回收不等于业务确认

Context 的 Active/Expired/Closed 与业务外部操作 Unknown/Committed/NotCommitted 分离。

- Active 可按授权发起动作。Expired 禁止新动作；经过身份校验且明确允许的迟到成功可以路由到有效父级或对账。旧轮失败不得干扰新轮；Closed 不再完成原前台操作。
- TTL 到期回收不需要的本地资源。未知外部结果的必要业务键、参数/Hash、版本及证据继续由持久 journal 保存；不能仅凭超时补偿一个可能已提交的操作。
- 外部副作用经独立能力/服务协议，请求身份及幂等键明确。SQLite 可原子提交本地状态、事件和持久 intent，不能回滚远程支付。模拟去重关闭的负对照须实际显示重复副作用风险。
- DurableRuntime 是持久化宿主协议，每次处理事件调用同一个 Engine 的图定义，保存输入状态、intent/version 和恢复信息；不是任意 Python 栈及 heap 地址的跨进程序列化。业务重试、延迟、接受原因皆由JSON图指定；请求、回执、生命周期、调度及 journal 才是通用机制。

## 6. 与原始 V2 的实际关系

原始 V2 文件保留于 legacy-v2-original/extracted。其结构是平面 target → bind value/ref 表，使用 life/exits/expires/domains、start/end、when/phase、runtime.priority；支付/扫描和闭包由两个旧解释器执行。VR 不调用旧解释器执行新图，不按业务名称选择解释分支。

| V2结构 | VR表达 |
|---|---|
| dotted target、结构定义 ref | DefID 和 PortID，局部 Ref 稳定格键；不靠字典遍历顺序 |
| start alternatives、when、keep | 通用 activate、事件 wait/emit、动态 spawn |
| end reason、多结束域 | exits，end current，结果 reason/value 路由 |
| 数据格及未激活节点引用 | Heap Ref、closure/invoke |
| expired/closed、TTL、priority | Context 生命周期、通用事件/优先级及 durable operation identity |
| bind 删除/覆写 | VersionStore 覆盖解析、局部 null bind |

**本轮制作原 V2 闭包/递归、扫描与支付的 VR 图表达，由同一 Engine 执行。不等于实现了任意旧平面事件图的无损自动迁移器。** 原 V2 测试原样通过只证明旧实现基线；新图上的预期和变异测试才是统一引擎证据，不混计。原 V2 的普通/错误、同刻裁决、迟到回执、资源清理、错线变异须逐项标明重现或欠缺。不能把旧业务专用检查器冒称通用静态验证。

## 7. 验收及边界

各项实际结果由 RESULT.md 和 BENCHMARK.md 记录，设计文字不预宣通过。本组已验证稳定端口正负例、局部解绑、闭包捕获/剩余端口、泛型推断、缺线、结束目标/原因、atomic 传递效果、逻辑图/泛型资源边界、200次随机字典键顺序分析；实际 CLI 检查 legacy_combined 成功，legacy_closures 的统一 VM 返回 before=16/after=26。

checker 不证明任意程序终止/无死锁、全部业务含义、全部并发交错及任意宿主安全。真正独立原生编译后端、任意旧图自动迁移、跨进程任意 continuation 持久化，均不在此原型已实现结论内。

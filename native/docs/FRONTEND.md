# 第零阶段原生前端（C++20）

## 唯一执行入口

JSON 是可编辑的 Bind 图；不是字节码。CLI 的 check/translate/run/compile
全部先经过同一个 C++20 `parse` 与 `lower`。无论解释还是编译，后端只能
消费翻译后的 `Program`：定义、稳定端口、局部槽均为密集整数索引，操作、
跳转目标、常量、已验证的参数连线、源路径均已确定。解释器不能在执行中
查询原始 JSON 的 operation/definition 字段；编译器也不另建一套源语义。

- `include/ir.hpp`：唯一共享结构。 `Program.functions` 以 stable DefID 排序；
  `Function.ports` 以 stable PortID 排序，参数是最前面的局部槽。
- `src/json.cpp`：不依赖第三方的 JSON transport、UTF-8/代理对验证、严格
  整数，无重复键、尾随数据、非法 Unicode；仅支持 VR 可执行的 null/bool/i64/
  text/list/record。浮点与超 i64 整数明确拒绝。JSON map 有规范键顺序。
- `src/frontend.cpp`：验证签名、类型、稳定端口、作用域、结束原因/目标、
  有限路径结束、局部绑定类型、循环重新进入时确定绑定、rank-1 泛型推导、
  类型化 cell/record/list、closure 剩余端口。控制流与类型检查同一次遍历；
  loop reentry 仅复检而不重复发出字节码。
- `describe(Program)`：直接描述实际翻译产物，不是由源文本猜测的展示图。

## 稳定连接与求值顺序

`call(target, [{port:right,value:2},{port:left,value:7}])` 的边数组就是
求值顺序，翻译为 Const 2、Const 7、Call(edges=[1,0])。参数定义 map 展示
顺序任意，左右值不会交换；缺失、重复、未知端口拒绝。记录字段以键排序
求值；list/primitive/call/capture 按数组顺序（and/or 除外）。

`and/or` 翻译为明确的条件跳转，短路分支没有执行右侧 trap。动态布尔值
在真正执行的条件与操作数处仍需要严格 bool。 `bind(null)` 是解除本地槽，
`bind(const(null))` 是把 unit 值写入槽。closure 若 captures 的值是 ref
则附带局部槽索引，VM 要捕获活的绑定 cell，非 ref 捕获是独立值 cell。
`end` 只结束当前调用实例，reason 编译为声明的 exit 索引；单 value exit
直接返回值，其余返回 reason/value 记录。

## 已翻译的动作与字节码

| 操作 | 字节码字段/栈约定 |
|---|---|
| const/ref | Const.literal；Load.a 槽 |
| bind/unbind | Bind.a 槽，弹出值；Unbind.a 槽 |
| list/record | List.a 项数；Record.literal 排序键数组，弹出对应值 |
| prim | Prim.a 枚举，b 参数数（别名 int_add/less 归一化） |
| call | Call.a 定义索引，edges 是栈参数位置→稳定参数槽 |
| closure | Closure.a 定义索引，edges 同 call；refs 为局部槽或 -1 |
| invoke | Invoke.literal 有序剩余端口 ID；先压 callable 再压 args |
| activate | Jump/JumpFalse 明确目标（PC）；keep 反向跳回条件 |
| end | End.a 当前函数 exit 索引，弹出返回值 |
| emit/wait | Emit.a 是否有显式目标/text event；Wait.a 目标槽、b 是否有 timeout、text event |
| spawn/join | Spawn.a 定义索引、b 任务绑定槽或 -1、edges；先 group 后 args；Join.a 结果槽 |
| atomic | AtomicBegin.a 对应 End PC；AtomicEnd.a 对应 Begin PC |

共享读写/组/时间也有明确的 Prim 枚举。前端不把所有操作都承诺为可编译：
VM/scheduler 负责暂停与恢复/实际执行；AOT 对尚不支撑的特性须明确拒绝，
不能偷偷生成模拟解释循环。未登记的外部 primitive 返回 E_REF，而不是
凭名称推断业务效果或调用 Python。

事务安全由调用反向图上的单调工作队列推导；直接/间接闭包调用、堆修改、
任务/等待/发事件/时间、嵌套 atomic 或直接 end 不得进入原子重试区域。
共享 cell_write 需要 enclosing atomic；root/spawn 目标不能依赖缺失的
上层事务。此门不证明一般性 liveness/deadlock，也不把业务语义从调用图猜出。

## 资源与类型边界

- JSON byte 64 MiB、节点 2,000,000、深度 160；键和值均计预算。
- 单一派生类型 16,384 节点/1 MiB；泛型代换先预测展开预算再复制。
  静态局部类型与环境复制另有累计 64 MiB/2,000,000 节点预算。
  全程序字节码 2,000,000 指令；附加源路径、边、捕获元数据 128 MiB 预算。
  这些是逻辑安全上限，不是实际 RSS，也不是执行中资源配额。
- 此原型与冻结 VR 一致采用擦除后的 rank-1 泛型，静态推导重复已知 T
  必须一致，缺失推导拒绝。本地 known 类型变化需要明确解绑后重新绑定。
  `any` 是真正的动态边界，而不是任意签名正确的证明；动态调用与运行时
  参数/返回检查是独立保障。
- 已验证原型的局限应保留：高阶多态/任意泛型实例化、名义类型、传统
  任意 FFI ABI、通用 V2 旧平面图自动迁移均不属于该前端已经实现的保证。
  运行模式与 AOT 的 instruction step 数不与 Python AST Tick 一一对应。

## 实测前端门

公共 CLI 回执的独立 `tests/test_frontend.py` 检查包括 200 次随机键序、
真实逆序 PortID 调用、泛型、可观察的求值先后/捕获别名、局部解绑和结束
目标、原子效果及异步槽元数据、输入 JSON/资源攻击、3001 个定义的调用链。
冻结 VR 的六个 JSON 图都经过实际 C++20 parse/check/lower（composite18、
integrated27、closure12、combined13、scan1、payment8 个定义）；这项
结果本身只证明翻译通过，不冒充其所有动态运行与原生编译都通过。

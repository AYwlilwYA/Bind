# 第二波：Bind 自身的类型资源计量（独立模块，未改第一波）

## 已经真正运行的部分

`compiler/resource_meter.json` 是6个纯Bind定义；writer只是写图。
`measure_type(source:any)` 返回 `{ok:true,nodes,bytes}` 或
`{ok:false,code,path,error}`。该定义使用通用keys/len/text_bytes/slice等
原语、普通循环与函数调用，计算每个逻辑出现次数（不可变Value共享不会
让重复子树逃预算）。文本分为最多2048码点的块来数UTF8 bytes，避免
为计数而构造数百万单字节值。对象/list先检查最小长度预算，再逐子项消耗
剩余节点和字节；深度160。

`project_type({type,substitutions})` 在构造替换结果之前预测一次代换的
逻辑资源。list/cell/record类型位置递归替换；变量若已有映射则对映射值做
普通walk，不递归再替换它。尚不承诺泛型闭包嵌套量词/nominal替换。
该算法不先生成巨大替换图；未采用memo，每个逻辑出现重复计入并受上限。

| 实际输入 | Bind结果 | Bind dispatch |
|---|---|---:|
| 普通含Unicode键的record类型 | nodes9,bytes94 | 984 |
| 9000字段类型 | E_RESOURCE | 232 |
| 400000个中文码点（UTF8>1MiB） | E_RESOURCE | 6045 |
| 正常record/list泛型代换 | nodes17,bytes177 | 1637 |
| formal64次T，每个T含512字段 | E_RESOURCE（未构造展开） | 1980800 |

小型正常结果由独立 oracle 计算一致。原始回执和输入SHA位于
`stage2-evidence/resource-meter-{walk,project}.log`、
`resource-meter-oracle.json`。第一波 Bind checker 实际检查资源模块本身
返回ok（388546 dispatch）。这不是第二波checker已完整接入的证据。

## 下一波实际集成方案（第一波固定点冻结之前不修改）

原native检查器存在两种不同资源限额，不应混合或以IR loader拒绝冒称
Bind checker已拒绝：

1. 单类型节点16,384、UTF8逻辑字节1,048,576、深度160；泛型代换先预测。
2. 整个检查过程中，累计派生类型和环境搬运 type_work 节点2,000,000、
   逻辑字节64MiB。重复求值/循环重新进入的静态复检也消耗该预算，
   而不仅仅是最后一种类型的大小。

共享新内部模块状态：

```text
Work = {nodes:i64, bytes:i64}  // remaining, 不可由被检查的source改写
entry check(source:any) = check.with_budget(source, fixed_work)
expr_raw(x, env, defs, path, work) -> {ok:true,type,work} | Error
expr(x, env, defs, path, work)     -> {ok:true,type,work} | Error
block(body, env, defs, ret, path, work) -> {ok:true,env,ended,work} | Error
check.meter.walk(x,nlim,blim,depth,p) -> {ok:true,nodes,bytes} | Error
check.meter.consume(work,metric,p) -> {ok:true,work} | Error
```

`expr` 先调用 `expr_raw`（递归表达式仍调用 `expr`），成功后用
meter.walk度量结果类型的**完整逻辑出现次数**，超限立即结构化E_RESOURCE，
再从共享remaining work中扣除。常量、record、list的字面类型构造应在逐字段
添加前合计子类型资源，不能先构造一个远超限的逻辑DAG再度量。merge/list
派生也须走相同门。header的参数和返回类型进行单类型meter，但按照当前
native规则不重复扣累计type_work。

`block` 入场度量incoming Env，每个key记1node+8bytes+UTF8长度，
每个类型从自身depth0度量；不记Env容器包装本身，因为原native charge_env
恰是遍历字段而非完整map。然后扣共享预算。该 helper 可复用meter.walk
对子类型的度量以及text_bytes_bounded对键的度量，逐字段传递剩余预算。
不能将work藏在Env中加保留键（稳定局部ID可自定义，发生冲突），也不新增
堆可变全局/动态host分析原语。

状态传递是显式编译实现细节，与程序的运行时分支不同：

- prim/call/list/record 每项表达式检查从前项 `receipt.work` 继续，收集
  类型并最终由expr wrapper再记结果类型一次。
- once先检查yes，使用yes.work检查no；即使源条件是静态false也检查两侧。
  环境合并如第一波，work不是控制流可选择结果，必须记两侧实际检查成本。
- keep先检查condition、body；未always end的body再用joined environment
  检查condition和body，仍使用最新work；最后else继续使用最新work。
- check第二遍按稳定DefID顺序验证所有体，跨定义保留同一work。
  第一遍header可先做单类型meter再验证类型形状，资源拒绝优先级如有差异
  要明确，而不是对超限输入做无限格式验证。
- 泛型扩展：unifier映射保持每个实参检查后的类型；代换在调用result类型之前
  用meter.project预检，只有成功才生成代换结构。单类型深度预算与累计
  type_work分别验证。

生成器中允许一个机械图构造 helper（扩展出三条Bind激活：bind receipt、
错误立即end、bind work=receipt.work）；它不接收待编译程序、不运行规则。
该helper只能写明确的work连线，所有计量与决策仍由Bind定义执行。

第二波合入时首先独立跑小预算负对照（测试专用with_budget允许降低阈值，
不允许source提高生产阈值）、过大声明类型、顺序record推导指数膨胀、
大量函数/分支累计work耗尽、正常3001定义链、自身checker与全部组件。
固定点前不得替换第一波checker源哈希或突然提高执行预算掩盖失败。

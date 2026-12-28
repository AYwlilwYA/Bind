# 编译器读图实验：让连线真的携带意义（独立分支）

**用户问题：看到编译器代码，能立即分清什么是什么吗？** 原始 master
49个定义，176个参数和返回位置，其中166个仅叫 `any`。稳定连接边告诉人
或AI“连到哪”，但在没有具体类型时说不清“这条边传的是啥”。例如
`lower.emit(state,op,path,a,b)` 仅靠端口名仍分不清 `state` 究竟是编译中
的状态还是已完成的函数信息，也分不清 `a/b` 是字符串还是槽号。

本实验不改自举中的 canonical 文件。`master_typed.json` 保留原49个定义
执行体，只精确化签名，另加小型查询探针。`master_typed_catalog.json`
进一步把原三组件的四份 intrinsic 表收敛为同一个实际可调用目录。

## 已用现有语言做成什么

| 原接口 | 实际可执行的精确接口（简写） |
|---|---|
| `lower.emit(state:any,op:any,path:any,a:any,b:any)->any` | `(LowerState, text, text, i64, i64)->LowerState` |
| `lower.emit_call` | `(LowerState, list<i64>, text, i64)->LowerState`，边是 dense 端口编号 |
| `lower.patch` | `(LowerState,at:i64,target:i64)->LowerState` |
| `lower.error` | `(code:text,message:text,path:text)->Error`，字段是 `ok:bool,code:text,error:text,path:text` |
| `lower.index(items:any,value:any)->any` | `<T>(items:list<T>,value:T)->i64` |
| `check.identity` | `<T>(x:T)->T`，没有重复传/猜返回类型 |
| `shape` | `(need:i64,next:list<i64>,pop:i64,push:i64,text:text)->Shape` |

本轮 `LowerState` = `{code:list<any>,error:any,locals:list<text>,slots:any}`。
`code` 是不等形状的IR指令集合，`slots` 是动态ID索引字典，`error` 是
空值或诊断；三者目前只能部分定型，不能假装是完整静态类型。

编译输入是外来的 JSON，`source:any` 是合理的**边界**。不应把 malformed
输入变成运行时参数 trap 并丢失编译器原有结构化错误。验证以后内部接口
应逐步变为已检查的图/记录，而不是让 `any` 漫延到所有内部函数。

机器可读签名映射 `signature-map.json`、`signature-map-catalog.json` 是由
真正的 definitions/signatures 自动投影；不是手填代码地图，也不作为
第二份权威。因为当前语言没有稳定 type-definition ID，本实验在机械
writer 中只定义一个 STATE/ERROR/FUNCTION/PORT 结构，再生成标准源图；
但标准 JSON 仍重复展开类型描述。这恰好暴露语言下一步需要**原生可复用
的类型定义**，不是继续维护一份特殊 Python 规则表。

## 独立实测

`semantic-probe-receipt.json` 是最终原始回执（编译器源哈希
`1f0a3febb84a9c6a84f4e32fcc05c3da435e735061d6561a120a67d6904b7f18`）。

- 相同49旧定义：根级 any 166→75（减少91，54.8%）；内部嵌套的 any
  类型叶166→138，类型叶总数176→247。这不是“所有不确定性消除”。
- 52份原checker正/负/新增输入，原版与新目录版检查结果逐字相同。
  5份整编译结果逐字相同（含合法heldout、alias及明确不支持/未知诊断）。
  typed 版本实际生成C++，通用C++20链接产物执行32项独立业务oracle全部
  通过，ELF符号无 `bind::lower`/`bind::VM::call`。
- 六个错误接线原版均**编译通过**，其中五个甚至运行成功并生成错误值：
  把已完成IR函数当LowerState，无声追加了一条指令；把字符串数组接入
  numeric边编号，产生无效IR；泛型索引混用text/i64，原版返回-1；错误码
  传7得到非文字诊断；CFG后继PC接成字符串。另一个错误path传9运行才
  E_TYPE。精确化版本在编译前6/6 E_TYPE，真正的独立 Bind checker
  验证相同调用点也6/6拒绝。
- 用实际生成的IR函数记录拿到端口offset/sample/weight与slots 0/1/2；
  用同一真实源调用节点拿到它有序的实参端口 weight/sample/offset；
  用真实 Wave2 checker 的 writer 效果回执（16，requires_atomic=true）
  得到不可从无事务入口执行。并非另写一份手工说明数据。

## 单一 intrinsic 目录是已执行的，不是未来口号

原 compiler 在 checker 有签名/类型规则表，lowerer 有名字→
index/arity 表，codegen 有两份重复枚举/arity/effect gate表。
`intrinsic.catalog` 现在是49条 canonical descriptor 的**唯一**实际源，
`intrinsic.aliases` 只有2条别名边（int_add→add，less→lt）。每条记录保存
IR index、形式类型与返回、效应位、requires_atomic、稳定type_rule与后端
enum/binary属性。arity = len(params)，pure profile 是否允许由 effect
推导，别名不复制规则。checker特殊类型判断按 descriptor 的 `type_rule`
分派，lowerer读取相同签名与编号，codegen读取相同编号/后端资料/效果。
IR入口只能使用canonical名。`intrinsic-map.json` 是实际目录的机器投影，
不是再维护的源配置。为保持对照，真实Stage0 enum与旧三份表的迁移前
一致性逐条断言；该独立实现仍充当基准，不能因三消费者共享一个错误
目录就认定规则正确。runtime的具体运行语义、可信IR validator仍独立。

实际只改目录中 add 的一项 `effect_mask:0→1`，不改应用程序、不改三个
消费者。分别实际调用 checker、lowerer、codegen，三者均返回原来的
E_UNSUPPORTED，路径一致。原表中的重复 arity 与 effect gate 无需再手改。
这证明一条事实能联动，不证明目录本身的业务语义对，更不应删独立对照。

## 真正仍不够的能力（已有反例）

1. **名义类型稳定ID**。当前 `DefID:text` 和 `PortID:text` 互换，即便签名
   名称叫 definition/port，仍执行成功。结构包装 `{def_id:text}` 与
   `{port_id:text}` 可挡不同形状的错误，但同布局跨包不同角色不应靠额外
   字段制造冗余。应以稳定TypeID定义一次，引用即可；布局投影不决定语义。
2. **封闭和类型、分支缩窄、递归类型**。`CallNode` 可以表达
   `{op:text,target:text,args:list<{port:text,value:any}>}`，却不能防
   同形状的假标签 `op:"not-call"`；真实探针已证明它会接受。希望表达
   `Expr = Const(Value)|Ref(LocalID)|Call{target:DefID,edges:list<Arg>}|…`，
   每个variant对应稳定ID和字段，穷尽匹配后编译器自动给出精确分支型，
   递归表达式通过TypeID引用（限制非法无限展开）。`IRInstruction` 同理。
3. **Option/Result从和类型直接派生**，不另造两套语法。`Result<T,E>`
   可精确表示成功checked graph或失败diagnostic，不用 `ok:boolean+any`
   反复验字段。现有 multi-exit 统一payload类型，不能替代不同variant
   的类型；单纯bool guard也不能让静态分析自动缩窄variant。
4. **键类型受约束的 map<K,V>**，不能拿固定字段record冒称动态字典。
   `slots:Map<LocalID,SlotIndex>`、`defs:Map<DefID,Definition>`、
   `effects:Map<DefID,EffectSummary>` 应保留稳定键角色和缺失Option。
   这是开放集合，与定义一次的闭合product record互补。
5. **少量受控精化与checked capability**。`text` 不能证明路径是已规范化
   的DiagnosticPath；`i64` 不能证明slot index位于已知函数局部表；一个
   同形状record不能证明已经检查/验证且属于同一源码版本。优先从可信
   constructor（parse/validate/checkout）获得 opaque `Checked<SourceID>`
   或范围凭证，对动态索引继续做实际检查。不要要求人/AI写无限制的数学
   证明或把任意 JSON 的 `checked:true` 当授权。

优先组合为**稳定TypeID + product/sum + 受控类型参数 + 真实能力边界**。
定义者只描述无法推导的角色/变体；编译器从这一权威生成类型表、结构
查询、连线提示、错误方向、代码地图。开发者/AI不需要另写一份同义说明。
对外来的 JSON 仍须验证；接口精确化改善错线和阅读，但无法保证独立
业务意图正确，也不是节省Token或全语言固定点的证明。

## 重现

项目根目录，已有 `build/bind` 与 checker harness 时：

```sh
python3 compiler/semantic-probe/build_typed_probe.py
python3 compiler/semantic-probe/build_intrinsic_probe.py
python3 compiler/semantic-probe/test_semantic_probe.py
```

其中前两者只机械写**编译器自身源图**，第三者通过真实 seed/Bind程序执行，
对照Stage0和实际ELF；全部文件隔离。在测试结束后第一波 canonical master
SHA `fdcab78e…255d` 和 checker SHA `9294d084…d724` 保持原样。

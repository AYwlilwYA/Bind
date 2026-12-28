"""Human commentary for the frozen 49-definition master, not executable code.
Every note is an independent metadata card on a verified entity selector."""
import json
from pathlib import Path
P=Path(__file__).parent
source=json.loads((P/"fixtures/master-49.json").read_text())
D={
"check":("入口静态检查：先校验所有函数的声明，再逐个检查函数体。首波仅支持纯函数子集，未承诺完整语言检查。",{"source":"待编译的原始 Bind 源图，包含 schema、入口及定义表。"}),
"check.block":("按书写次序检查语句块，更新局部类型环境并跟踪是否已返回；分支之后只保留可靠的绑定。",{"body":"当前语句列表，保持原有执行顺序。","defs":"全程序 DefID→声明表，供嵌套调用类型检查。","env":"进入语句块时已确立的槽及其类型。","p":"语句块的诊断路径，给子语句附加索引。","ret":"本函数承诺的返回类型，用于每个 end。"}),
"check.call_expr":("用稳定 DefID 找被调函数，检查实参边的 portID、唯一性、完整性和类型；调用边数组次序保留。",{"defs":"可调用定义的完整声明表。","env":"调用者当前已经绑定的槽类型环境。","p":"调用表达式的诊断位置。","x":"调用节点：target DefID 和 args 稳定端口边。"}),
"check.compatible":("首波结构类型兼容关系：相同类型或 any 可兼容，列表/记录等递归检查；不是业务角色或全域正确性证明。",{"a":"比较左侧的实际或推导类型。","b":"比较右侧的预期或合流类型。"}),
"check.contains":("顺序扫描列表寻找完全相等的元素，命中即返回 true。",{"x":"要精确比较的候选元素。","xs":"参与成员检查的列表。"}),
"check.empty":("构造空记录，供类型环境、端口集合等逐步建立，不共享可变字典。",{}),
"check.env_bind":("将局部槽加入类型环境；已有槽重绑定时先验证类型兼容，而非建立影子槽。",{"env":"当前局部类型表。","k":"同一 DefID 内的稳定局部槽 ID。","p":"发生绑定的诊断路径。","t":"此次绑定推导出的类型。"}),
"check.expr":("按表达式 op 分派，推导字面量、局部引用、列表、记录、primitive、普通调用的类型。",{"defs":"全程序定义声明，供调用查找。","env":"当前作用域可读槽类型表。","p":"表达式节点所在诊断路径。","x":"要推导类型的源表达式节点。"}),
"check.field_path":("把记录字段名安全转义后拼到诊断路径，不把字段中的斜杠当作层级。",{"k":"原始字段名称，可能包含须转义字符。","p":"已有父路径。"}),
"check.fields":("校验记录对象的必需字段、可选字段及未知字段；阻止多余 schema 内容绕过检查。",{"optional":"此节点允许但不强制出现的字段名。","p":"对象的错误定位路径。","required":"此节点必须具有的字段名。","x":"待验证字段结构的 JSON 记录。"}),
"check.header":("先验函数声明的参数/返回/函数体字段、类型参数和退出接口；首波对未支持声明保守拒绝。",{"f":"单个 DefID 对应的完整函数声明。","p":"该定义在 defs 中的诊断路径。"}),
"check.identity":("此首波实现只是原样返回 x 的辅助函数；名称不代表已做独立安全身份校验。",{"x":"原样传回的值，不作额外验证。"}),
"check.join_env":("两个控制流分支合流：仅保留两侧均存在的局部槽，并合并各自类型。",{"a":"第一条控制流分支退出时的类型环境。","b":"另一条控制流分支退出时的类型环境。"}),
"check.kind":("识别单键复合类型构造器（例如 list 或 record），要求对象形状精确。",{"k":"期望的类型构造器字段名。","x":"待判定类型描述对象。"}),
"check.literal":("从实际 JSON 字面量推导类型；bool 与 i64 分开，列表/记录逐项递归合并。",{"p":"当前字面量的诊断路径。","v":"真实字面量值，不按其中 op 形状执行。"}),
"check.merge":("求两种类型的保守合流：相同直接保留，复合结构递归，必要时退回 any。",{"a":"第一个已有类型形状。","b":"第二个待合并类型形状。"}),
"check.prim":("根据首波支持的 primitive 签名检查元数和实参类型，针对列表与记录操作进一步推导返回类型。",{"defs":"全程序 DefID 声明表（实参可能是调用）。","env":"当前可引用局部槽类型环境。","p":"primitive 表达式诊断位置。","x":"包含 name 与按序 args 的 primitive 节点。"}),
"check.segment":("逐字符构造 JSON Pointer 段，对 ~ 和 / 做标准转义。",{"x":"未转义的路径段文本。"}),
"check.type":("递归检查声明类型描述是否属于首波可接受类型集合，拒绝未知构造或非法形状。",{"p":"类型声明所在诊断路径。","t":"基础类型名或复合类型描述。"}),
"codegen":("接收已降低的 schema-1 IR，检查入口和函数表、逐定义生成 C++ 元数据与函数体，输出纯 native 目标描述。不是外部 shell 执行。",{"ir":"已检查/降低的 describe(Program) IR，非原始 Bind 代码。"}),
"compile":("编译器公开总入口：先 check，成功才 lower，再 codegen。任一前置阶段错误原样返回，不产生目标代码。",{"source":"唯一权威的目标程序 Bind 源对象图。"}),
"cpp_json":("将常量转换为适用于生成 C++ 的转义 JSON 字符串表达式，保持字面量数据边界。",{"value":"需作为生成 C++ 数据而非代码插值的 JSON 值。"}),
"edge_cpp":("把已检验的数字边索引列表按顺序格式化为 C++ 端口索引片段。",{"edges":"稳定端口映射降低后的稠密索引顺序。"}),
"error":("构造统一 codegen 失败记录，不返回伪成功的 C++ 片段。",{"code":"机器可读错误码。","msg":"面向人的错误原因。","path":"失败 IR 对象的定位路径。"}),
"flow":("用工作队列传播可达 IR 指令的操作数栈高度；检测非法跳转、下溢及同一汇合点高度冲突。",{"code":"此函数原始 IR 指令列表及路径。","shapes":"每条指令已推导的栈需求、弹入弹出和后继关系。"}),
"function":("验证单个 IR 函数的签名、局部槽、端口、效果与指令；跑栈流检查后才组装 C++ 函数和 metadata。",{"fn":"待生成的单函数 IR 记录。","functions":"全程序函数表，用于检查调用目标及端口。","index":"该函数在稳定排序后 IR 表中的稠密索引。"}),
"instruction":("校验 IR 单条指令的 opcode、pc、操作数、引用范围，生成该指令的目标 C++ 和栈/控制形状；未知操作拒绝。",{"fn":"指令所属函数的元数据、槽表和代码范围。","functions":"全部 IR 函数，供跨函数调用验证。","row":"正在校验并转换的 IR 指令行。"}),
"lower":("确定稳定 DefID 排序与稠密函数索引，逐函数降低源码；输出 schema-1 IR 或结构化错误。",{"source":"已经过独立静态准入检查的源图，lower 自己仍有形状防线。"}),
"lower.block":("按语句顺序累积 lowering state，一旦有错误便停止生成后续语句。",{"defs":"原源图的定义声明表。","indices":"稳定 DefID→目标稠密函数索引表。","nodes":"将被顺序降低的语句块数组。","path":"当前块的诊断路径。","state":"已有指令、局部槽及错误状态。"}),
"lower.emit":("构造基础 IR 行，pc 为当前 code 长度，追加后返回新 state。",{"a":"指令第一整数操作数。","b":"指令第二整数操作数。","op":"IR opcode 标识。","path":"源操作的定位路径，输出前截断保护。","state":"追加指令前的 lowering state。"}),
"lower.emit_call":("构造 call IR 行：目标稠密函数索引及按原实参边次序排列的稳定端口索引。",{"edges":"调用的端口稠密索引向量。","path":"调用的源定位路径。","state":"追加调用前的 lowering state。","target":"被调用 DefID 的稠密函数索引。"}),
"lower.emit_literal":("将字面量相关 IR 的 literal 字段作为数据写入，不重解释其 JSON 形状。",{"a":"该指令的指定整数操作数。","literal":"需保留的字面量/常量数据。","op":"承载 literal 的 IR opcode。","path":"原始字面量定位路径。","state":"追加指令前的 lowering state。"}),
"lower.emit_prim":("根据已知 primitive 编号、元数和名称生成 prim IR 行。",{"arity":"已核验的实参个数。","name":"原 primitive 稳定标识。","number":"映射后的 IR primitive 枚举编号。","path":"primitive 源位置。","state":"追加操作前的 lowering state。"}),
"lower.error":("构造统一 lowering 错误记录，供上层传播。",{"code":"机器可读错误码。","message":"失败的具体原因。","path":"源语句或表达式的诊断位置。"}),
"lower.expr":("递归降低常量、引用、记录、列表、primitive 与调用，按源边顺序生成栈操作；未支持节点失败。",{"defs":"源函数声明表（含稳定端口）。","indices":"DefID→稠密函数索引。","node":"待降低表达式。","path":"当前表达式路径，用于细化错误定位。","state":"已生成指令和局部槽映射及错误状态。"}),
"lower.fail":("将结构化错误写入 lowering state；后续块/表达式应传播而非继续发指令。",{"code":"本次降低失败的错误码。","message":"失败原因。","path":"失败源位置。","state":"当前 lowering state，保留诊断上下文。"}),
"lower.fields":("局部防御式 schema 检查，检验 required/optional 与未知字段，不替代静态语义检查。",{"object":"待验证形状的源 JSON 记录。","optional":"允许出现的额外可选字段名。","required":"必须存在的字段名列表。"}),
"lower.index":("在有序列表找精确等值元素，返回零基索引；未命中返回 -1。",{"items":"按序候选 ID/元素表。","value":"需查找的精确值。"}),
"lower.member":("顺序成员检查，返回布尔；无模糊名称匹配。",{"items":"已知候选列表。","value":"待核验元素。"}),
"lower.patch":("回填先前的跳转 IR 行 a 字段，保留其余行与 state 字段不变。",{"at":"待回填 IR 行的已知 pc。","state":"已发出占位跳转的 lowering state。","target":"在后续代码生成后确定的目标 pc。"}),
"lower.segment":("转义路径段，构建正确诊断路径并施加长度保护。",{"text":"原始字段或名称文本。"}),
"lower.short_path":("按 UTF-8 字节边界安全截短长诊断路径，避免截断多字节字符。",{"text":"可能超过诊断长度预算的路径文本。"}),
"lower.slot":("按源 localID 查槽；若无则追加 locals 并分配新稠密槽，已有 ID 不重复分配。",{"name":"单个 DefID 内的稳定局部槽名，不是运行时 cell 实例。","state":"包含 locals 数组及 slots 名→稠密索引映射。"}),
"lower.stmt":("降低 bind/activate/end 等顺序语句；条件分支与循环生成跳转，首波不支持的外效/异步明确拒绝。",{"defs":"全程序源定义声明表。","indices":"稳定 DefID 对应稠密调用索引。","node":"当前源语句。","path":"此语句的诊断路径。","state":"指令列表、局部槽及错误状态。"}),
"lower.type":("递归规范化首波支持的类型描述；未知/非法形状不伪造目标类型。",{"type":"源类型描述值。"}),
"shape":("构造单条 IR 指令的已核验形状记录，供 flow 检查和目标生成。",{"need":"执行前至少需要的操作数栈高度。","next":"正常/分支后继 pc 集合。","pop":"该指令消耗的操作数数量。","push":"该指令产生的操作数数量。","text":"已生成的单条 C++ 指令片段。"}),
"valid_edges":("验证端口边索引为有界整数、数量正确、没有重复，防止稠密端口错接。",{"edges":"实际 IR 端口边索引列表。","n":"目标合法端口数量。"}),
"valid_names":("验证稠密名称序列是非空字符串列表且没有重复项，确保映射一对一。",{"names":"需检查的局部槽/稳定名称列表。"}),
"valid_type":("独立检查 codegen 可接受的 IR 类型描述；递归检验基础/支持的复合类型。",{"type":"IR 中经过 lowering 的类型值。"}),
}
assert set(D)==set(source["defs"]),set(source["defs"])^set(D)
batch=[]
def note(kind,text,**selector):batch.append({"target":dict(kind=kind,**selector),"text":text})
modules={"总入口":["compile"],"静态检查":[k for k in D if k=="check" or k.startswith("check.")],
         "IR 降低":[k for k in D if k=="lower" or k.startswith("lower.")],
         "本地代码生成":[k for k in D if k!="compile" and k!="check" and not k.startswith("check.") and k!="lower" and not k.startswith("lower.")]}
(P/"fixtures/master-modules.json").write_text(json.dumps(modules,ensure_ascii=False,indent=2)+"\n")
note("application","这份便签项目对应实际首波49定义的 Bind 编译器 master。之后波次新增能力不由此旧图注释冒充。",id="bind-master-49")
note("application","程序自身由单一源图定义；这些便签独立存在于对象锚元数据，不参与类型检查、IR 或目标代码。",id="bind-master-49")
for label,text in {"总入口":"串联三个独立组件，只将通过检查的结果交给下一步。","静态检查":"验证语法形状和首波类型/控制流准入；并非业务合同证明。","IR 降低":"把稳定标识和有序源操作转换成稠密槽、调用索引及跳转；输出权威 IR。","本地代码生成":"再检查 IR 结构与栈流，生成实际 C++ 本地目标描述；链接工具独立。"} .items():note("module",text,id=label)
for name,(desc,ports) in D.items():
    assert set(ports)==set(source["defs"][name]["params"]),(name,set(ports)^set(source["defs"][name]["params"]))
    note("definition",desc,**{"def":name})
    for port,description in ports.items():note("port",description,**{"def":name,"port":port})
for kind,name,path,text in [
 ("call","compile",["body",0,"value"],"先调用静态检查器；没有成功 receipt，不得进入 lowering。"),
 ("call","compile",["body",0,"value"],"这个调用边只引用 checker 的稳定 DefID。不复制检查器实现；可展开目标定义阅读。"),
 ("data_edge","compile",["body",0,"value","args",0],"source 端口传入同一权威输入图。这里不经过 JSON 文本重新解析或改写。"),
 ("condition","compile",["body",1,"cond"],"检查失败（checked.ok 为 false）时短路，保留原错误路径。"),
 ("call","compile",["body",2,"value"],"lower 使用已经检查的同一 source；自己的结构保护仍有效。"),
 ("condition","compile",["body",3,"cond"],"lower 的失败信封有 ok 字段；正常 schema-1 IR 没有该字段。这里禁止错误信封进入生成器。"),
 ("value","compile",["body",3,"cond","args",1,"value"],"字面量 ok 是失败信封字段名，不是普通返回值。"),
 ("call","compile",["body",4,"value"],"codegen 仅接收实际 lower 产生的 IR。它生成目标描述，交由独立工具链链接。"),
 ("data_edge","compile",["body",4,"value","args",0],"稳定 ir 端口携带 lowering 的结果，而非再次把原始 source 交给后端。"),
 ("operation","check",["body",11],"第一轮走全部函数声明；先建立可调用接口，有利于相互调用的检查。"),
 ("operation","check",["body",13],"第二轮逐函数体检查，第一次失败立即返回诊断。"),
 ("condition","check.call_expr",["body",10,"cond"],"按源码 args 边序遍历，检查每个稳定 portID；不得把参数位置当作身份。"),
 ("condition","check.call_expr",["body",11,"cond"],"检查已见 port 集合大小匹配声明，防止漏参。"),
 ("condition","lower.slot",["body",0,"cond"],"如果局部 ID 已存在，只复用它的稠密槽。不表示跨 activation 的运行时数据同一。"),
 ("condition","lower.stmt",["body",5,"cond"],"依据 activation 节点分派控制流 lowering；跳转目标由后续 patch 回填。"),
 ("operation","lower",["body",12],"以稳定排序后的 DefID 建立稠密函数索引。"),
 ("operation","lower",["body",15],"遍历定义生成真实函数 IR，不把源图直接嵌入运行时解释器。"),
 ("condition","codegen",["body",2,"cond"],"首波 codegen 明确拒绝未支持的外部 imports；需要另一个受信任运行时通道。"),
 ("operation","function",["body",21],"所有指令转换以后再检查控制流栈形状，防止不一致目标被输出。"),
 ("condition","function",["body",22,"cond"],"flow 验证失败时原样返回错误，不组装 C++ 函数。"),
 ("operation","flow",["body",7],"工作队列传播可达 pc 的操作数栈高度；不是简单线性遍历。"),
 ("condition","instruction",["body",20,"cond"],"当前纯同步后端未支持的 IR 操作显式失败，别假装运行成功。"),
 ("operation","codegen",["body",16],"由前面已检验的片段拼装完整 C++ 源。目标结构不是手工为测试答案特判。"),
]:
    note(kind,text,**{"def":name,"path":path})
note("variable","check 的结果记录；只有 ok 真时允许下一阶段。注意此注释贴的是静态槽，不是某次编译调用的实例。",**{"def":"compile","slot":"checked"})
note("variable","lower 成功返回 IR，失败返回错误信封；codegen 只接收成功路径。",**{"def":"compile","slot":"ir"})
(P/"fixtures/master-notes.json").write_text(json.dumps(batch,ensure_ascii=False,indent=2)+"\n")
print("authored",len(batch),"notes across",len(D),"definitions",sum(len(v[1]) for v in D.values()),"input ports")

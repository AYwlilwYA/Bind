# 独立结构化关系观察候选（不是 Gate）

普通规则现在仅能声明具体 case(... expected=常量)，原独立有限关系观察仅支持纯单i64返回及1–4个i64输入。这里不改原工具，不复用其不适配的标量验证器，也不改规则、Pin或批准。新独立纯候选解释器只检查明确提供的已记录值/合成值；没有执行 Bind 程序。

order-relations.json 是独立手写业务目标：对明确观察域内ids长度0..129，≤128要求Ok且完整并行字段、计数守恒、重复数、逆向映射、各组精确计数、首次位置与顺序、组值唯一；129要求明确Error并报告实际长度及上限。不是自动从实现或实际返回值推导的规则。表达式为显式封闭数组 AST，例如 ["len",["input","ids"]]，支持 i64 常量、显式case/payload/field、len/sum、index，有限 all/count 绑定列表索引、比较和逻辑、受检查加减；无宿主eval、文件、用户函数或任意执行。候选语法尚非 Bind 正式语言。

先完整检查输入及输出形状和所有表达式类型（包括未执行分支）。必须引用实际 result；只允许封闭i64/list/record/sum、有限索引绑定。请求≤16KiB，类型深度8/256节点，值最多4096节点且单list≤129，表达式深度24/768节点，规则≤16、求值≤200000步。i64溢出、非法索引、错误类型/字段、超资源、未知操作或无适用规则返回UNKNOWN，任何已知假关系返回CONFLICT；全部适用关系为真才MATCH。逻辑短路不会访问已明确拒绝的索引。没有全输入证明。

test_recorded.py 从原已真实验过的订单批次项目接受记录及原完整gzip的28个输出项重新核对原raw SHA、当前Pin与start、Source和独立IR的值/步数/类型/IR摘要；这仅重放保留证据，未再运行Bind。原6个实际Source/独立IR对各自MATCH。另独立合成损坏值（不是真保留运行）引入错误逆向映射、保持总数但错误分组计数、错误首次位置，3个均CONFLICT。合成布尔伪整数、i64 sum溢出、越界、域超限、未声明字段、未知操作6个均UNKNOWN。没有签署、Gate集成或改变旧工程。可复用独立解释器和明确既有记录格式做验证：

    python3 -B test_recorded.py --evidence-dir OWN_RECORDED_PROJECT_DIR --target order-relations.json

需要已有原保存运行和独立IR gzip记录、原ledger/start/accepted Pin及独立规则。不能把其他工程或合成结果冒称原真实运行。首次手写JSON的括号遗漏已保留在独立失败证据，修正后真实重放通过；成功报告以逐字复核gzip保留。未来先做原引擎结构化值只读观察接口，再经独立审批+类型/版本绑定接入原Gate，不静默迁移。

后续[明确新输入的实际只读观察](LIVE-OBSERVATION.zh-CN.md)：原已接受 r1 上的新 [2,2,1] 独立目标，真实保存图 Source/独立IR 两次224步、结构关系两次MATCH，原权威前后保持，未接入Gate。

[参数化真实只读新输入观察研究入口](../bind-structured-relation-live-research/README.zh-CN.md)：真实原正常 current521 认证、同一真实图重新翻译与独立 IR、新 Source/IR 共两次匹配、关系 MATCH；错真实 Pin 和错 case 结构零执行拒绝。不接入正式Gate。

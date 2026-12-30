# 锁库工程：有限局部条件预测与实际见证

外围只读分析，不增加 Bind 底层语义、修改程序或批准业务。仅支持明确的同步纯值锁库工程和单个已选稳定分支节点。当前旧全程序 symbolic branch 工具不支持这种锁库作用域；本工具复用现有 SMT 和 checked IR 实际源/IR 证明，选定一处明确的局部标量条件，不假装解决所有 CSV 输入。

bind standard-locked-local-branch-witness --workspace <workspace.json> --pin <program.json> --request <request.json> --request-sha256 <文件SHA256> --output <新私有目录>

请求结构 {"schema":"bind.standard-locked-local-branch-witness-v1","node_id":"<已选真实分支NodeID>","node_sha":"<当前分支完整对象SHA256>","domain":{"min":0,"max":3},"goals":[...]}。goal 是已有独立 GoalStore 已正式批准的精确原 Gate 输入及具体期望，包含一个匹配收货的完整 Result 标量 case、matched_count、p50_days、p95_days、late_count 和一个明确 branch_condition Bool 序列。必须为非负小整数域每一个值提供一个独立明确的唯一实际输入，最多16个；不允许仅凭程序输出来构造目标或把局部域冒充全程序域。

当前只支持独立 checked 的特定安全形态：从唯一不可变 record 形参取 list<i64>，确定支配该循环的局部绑定，索引从0开始每次加1，单一比较 get(list,i) 与显式整数常量，真分支仅一个整数计数更新。实际检查稳定分支/条件/阈值/绑定/循环 NodeID、形参稳定 PortID、原 checked PC/CFG和精确比较指令。冻结 SMT 预测与模型和独立输入映射后，实际运行源和独立 checked IR。只在完整 trace 中核对实际同一激活、完整保留一个标量元素的输入字段、循环护栏 true→false 及真实比较结果，并与独立批准标量结果核对一致时输出真实根输入见证。局部整数域中 UNSAT 只说明该明确域不可能满足条件；不是全程序不可达。缺值、缺输入、未知局部形态、事件截断及求解器未知不冒称成功。

真实合成月结对账 V2，独立批准 late_count 严格 >2 日，原25 Gate 不变。批准的原 Gate 单匹配收货日差0、1、2、3精确四输入。现有 SMT 在域0..3 自动找出假分支见证0、真分支见证3；实际四次源/IR均匹配 0/1/2假、3真。独立另批域0..2，假分支 SAT，真分支 UNSAT；实际三个根输入全为假。该结论仅针对这两个完整批准的有限局部域，不预测未明确输入的 CSV、动态状态或全局分支。原 V2 独立业务批准及程序无改动，无发布；不是原生执行证据。

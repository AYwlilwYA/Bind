# 锁库项目：独立分支目标及完整性

本外围只读工具采用原固定核心、实际源执行/独立 checked IR 以及已有独立 GoalStore。不会修改程序、语言、锁库、批准目标或业务 Gate。原普通 standard-branch-coverage 有独立显式编辑作用域，不擅自扩大到锁库程序；本命令只检查独立目标已明确给出的有限具体输入，不是求解任意 CSV 输入。

bind standard-locked-branch-goal-review --workspace <workspace.json> --pin <program.json> --request <request.json> --request-sha256 <文件SHA256> --output <新私有目录>

请求 {"schema":"bind.standard-locked-branch-goal-review-v1","goals":[{"id":"case-1","store":"<独立GoalStore>","revision":1,"approved_sha256":"<已批准对象SHA256>","args":{...}}]}。每个目标由已有独立 GoalStore 的 --leaf-profile 正式批准，使用明确的 branch_condition Bool sequence、定义ID及原 checked 源路径，不从当前源码或执行自动推导期望。要求提供目标的每个已批准场景，且属于原工程 Gate。源路径是明确版本相关观察定位，不自动猜其他版本的节点；报告原稳定 activation statement NodeID、实际 checked PC及两个分支目标。

两层证据分别显示：
1. status 只有完整实际事件序列（包括可核验的同步调用生命周期、节点、当前条件及真实跳转）才核对顺序。截断、缺失或歧义保持 UNKNOWN，计数相同也不能替代顺序。
2. count_status 是固定核心另行记录的实际全运行分支站点计数。要求完整站点表、无漏计、核验实际 checked PC及 successor、源/IR精确一致。可在事件序列截断时匹配完整 true/false 次数；这不是顺序、因果、全输入可达性或原生执行证明。

原合成月结对账 Phase A 独立合同、原20 Gate、已有 Python 独立参考冻结后才映射分支观察角色。8 个输入、9 个独立预期 Bool sequence：period/batch、订单与跨批次收货重复、未知PO、SKU与价差、已匹配订单及是否存在延迟。七个有限输入完整源/IR分支序列全部匹配；真实月结32PO/64收货的实际195097事件超过保留预算，顺序未知，但独立完整9站点计数均匹配。原 V111 完整根类型结果目标8条全部匹配，V112 原验证顺序/标量目标4条全部匹配。不得把这称作任意输入预测、总体业务正确性、数据因果或用户真实采购/财务批准。旧工具及原策略未改变，未发布任何草案。

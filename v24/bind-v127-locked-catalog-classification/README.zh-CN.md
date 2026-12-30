# 已批准有限输入目录：自动局部分类分支覆盖

命令：
`bind standard-locked-catalog-classification --workspace WORKSPACE --pin PIN --request REQUEST --request-sha256 RAW --output NEW`

请求 schema=`bind.standard-locked-catalog-classification-v1`；
owner_definition（选择要分析的自有函数，不填写 branch NodeID）、
seed_case_id（已批准基线输入）、catalog_case_ids（最多8个明确原 policy
输入 ID）、independent_final_goals（完整既有独立最终值批准目录）。
不会产生或自动批准另外的业务输入。真实选中的具体原输入保存在
`actual-0/args.json`、`actual-1/args.json` 等，每项记录 input SHA。

从现行 source + independently checked IR 自动识别受限的局部结构：
有限列表从0到length循环，正式输入 Map 是否含当前记录中的文本key，
else 中相应记录字段是否与另一文本字段不等；严格核对正式输入类型、
稳定 NodeID / PortID、唯一读取和写入slot、跳转及局部前缀。当前实际
用途是订单PO/SKU分类。不是完整根程序符号解释，也不声称适用任意字段。

用独立CSV规范读明确已批准输入的PO/SKU/receipt投影，从检查过的局部
条件推导有序分支预测；独立policy完整业务结果只作独立分类 cross-check，
不是从当前实现产生新的期待。冻结该目录全部预测、基线预计缺口和最小
见证计划。有限目录穷尽组合选择最少输入；同数量多个集合以总收货行数
最少，再 lex case ID 排序，明确多个可行，不把选中项称唯一可行。

先实际 source 与独立 checked IR 核对基线，只有基线完整匹配才运行选中
见证。核对完整实际事件、检查过的稳定分支/实际条件和跳转、同一局部
activation，且只验证所选确切 PO/SKU/receipt 标量投影及 Map 键数/前缀，
不把 Map 类型witness或未保留嵌套值称完整相等；另外真实完整根返回等于
原独立policy期待、已批准 typed 最终值目标匹配。未执行、截断、缺失
载体投影、未知形状等均不算 actual coverage。

真实8包152定义/9907稳定节点工程：从4个已经批准输入，基线
grace-boundary-0实测原两分支均false；自动选取
grace-no-match-exclusion（另一个最少1输入组合也存在），实际获得
PO未找到=true、SKU不一致=true 两新增结果，相对明确已实测基线。
原25 Gate没有重跑，不能称原Gate漏测或全局覆盖率；未选目录项实际未知。
图/JSON分开局部静态结构、独立要求、冻结预测、实际、未知，截断不会
冒充可达或不可达。不新建权威，不新批准，不提交，不涉及native。

# 固定位宽整数项目：独立目标实际流程审查

普通 GraphMove 项目可以使用已有 GoalStore 独立审批的运行观察目标，自动核对签名为 signed32/64 的输入、返回和实际调用先后。开发者不必手工生成或提供执行轨迹；工具从确切当前 ProgramPin 和原批准输入自己运行源、独立 checked IR，核对两者完整真实生命周期和稳定 DefID/NodeID/PortID。

在既有 GoalStore 目标草稿中，使用原 runtime_leaf_selector_v1：activation_input（完整值，value_path=[]）或 return_value（完整 value 出口，value_path=[]），单独的根完整 result 及 observed_order 关系。先按正常已有目标审批入口批准独立规则，不从运行结果自动编造目标。观察序列是闭合的：明确空序列要求没有指定被观察的函数事件；它不是禁止所有调用、任意指令或副作用。相同观测值不能独立确定业务角色，工具显示实际调用身份的同时将等值角色身份保留 UNKNOWN。

请求 schema 为 bind.standard-fixed-int-goal-review-v1，填写原独立 policy SHA、已有 GoalStore 批准对象引用（store/revision/approved_sha256）、1–8 个原批准 case ID。可选显式原 standard_statement_move_v1 草案和 selected draft_case_ids（合计实际基线+草案最多12）用于原 planner 的只读隔离验证；不自动提交或生成修复提案。

```sh
bind standard-fixed-int-goal-review --workspace WORKSPACE --pin PIN \
 --request REQUEST --request-sha256 REQUEST_SHA256 --output OUTPUT
```

实际证据：两个独立合成 signed32/64 目标经过明确本地测试审批，原8项独立数值 Gate 保留。六个不同原案例的完整实际流程均 MATCH；同值 wrong 32 位调用顺序和 wrong 64 位提前多余调用两个隔离草案均发生目标 CONFLICT；最终数值仍 MATCH。等值输入的交换草案与弱目标值序列仍 MATCH，但独立角色身份 UNKNOWN；不能假装业务身份和顺序已区分。缺目标未执行且 UNKNOWN；截断实际轨迹虽然最终值 MATCH，流程仍 UNKNOWN。实际共11次源/独立 IR 配对（含重复基线、等值弱例、截断），不声称原8项门禁在本次审查全部重跑。没有用户真实业务审批、自动修复、提交、数据因果推断或任意类型/动态执行支持。

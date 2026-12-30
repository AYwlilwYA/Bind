# 多数据真实工程：局部静态分支预测与独立实际验证
对原已有独立批准、明确具体多数据当前Pin，执行：
    bind standard-multi-data-prefix-coverage --workspace WORKSPACE --pin PIN --output NEW_DIR
从原checked根真实前2个纯直线首调用的load/const/list/record/已有primitive
及原有序参数边推导实际局部输入。不手工提供根定义、参数值或节点编号。
局部闭合无泛型子图保留原 checked 指令/类型/PC，不产生新的可执行IR或执行权威。
复用既有 typed_symbolic_witness 的确定性无solver静态模型，
仅对原独立policy具体有界目录评估局部branch/match及调用序列。
在任何实际运行前冻结完整预测，基于每根第一批准输入选择最少额外候选，
既覆盖目录内局部预测控制结果，又覆盖原独立预期结果tag（两者区别）。
本例真实33批准输入均可预测局部，选择3 baseline+1/2/3额外见证共9；
原真实全根source/independent IR路径与原独立完整结果核，实际首调用链、
局部调用/branch/match序列都核证，不把已观察实际轨迹当独立目标路径。
三个根局部根各新增2/3/5真实控制结果特征；本轮9实际、24未重新验证。
7个原局部静态可能结果未在目录预测，保持UNKNOWN，不称全域不可达。
原根后续的泛型/slice等原未支持，whole-root future prediction UNKNOWN；
未独立批准的期望控制路径UNKNOWN，局部返回payload实际来源也不推断。
--max-case-count 3 预算不足则UNKNOWN且不执行；--max-static-steps 1
静态预算不足UNKNOWN；--trace-limit 1 实际完整结果即使MATCH局部控制仍UNKNOWN。
只读现有业务批准，未重新运行整原Gate，不生成新批准、修复、源码、native或提交。

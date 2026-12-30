# 独立目标驱动的有限流程修复

结果正确不代表流程正确。例如在专门的合成测试中，先校验两个区间，再正规化左右输入；一个无用的提前正规化调用不改变最终结果，却违反独立流程要求。

该工具只支持明确的有限修复族：静态纯调用位于 record/get 的唯一未选字段，选中字段必须是原有形式参数引用。候选从错误草案本身导出：保留原表达式，或者仅去掉未选字段；保留选中的引用和 get，不把当前已接受的好源复制成答案。真实原 planner、独立 checked IR、稳定调用节点及实际父 activation 链确证提案范围。不宣称删除纯调用总能全局保持行为，因为它仍可能耗时或失败。

请求使用 `bind.standard-multi-data-workflow-goal-repair-v1` schema，提供确切原 policy SHA、已有独立批准 GoalStore 引用、1–3 个同一受影响根原批准案例 ID、错误 detached draft 和用于定位冲突的 draft_case_id，并明确 `candidate_family: retain-or-remove-one-unselected-record-field-v1`。运行：

```sh
bind standard-multi-data-workflow-goal-repair --workspace WORKSPACE --pin PIN \
 --request REQUEST --request-sha256 REQUEST_SHA256 --output OUTPUT --full-original-gate
```

没有显式 `--full-original-gate`，最多报告有限独立目标唯一候选，proposal 仍为空。原实际完整业务门禁及独立目标都通过后才输出唯一隔离修复建议。候选预算不足、目标缺失或歧义、证据截断、类型/作用域不支持均保持 UNKNOWN 或拒绝。任何提案仍需正常重新预览、批准和原 Gate/CAS，不自动提交、不改变独立批准。

合成实际证据：原错误候选在3个旧批准输入上最终值均与独立期望相同，但3个独立流程目标冲突；去掉未选字段后3个流程目标匹配且最终值保持相同，原完整33项独立业务门禁实际通过。错误候选没有重跑完整33项门禁（已被独立流程目标排除）。只证明指定有限修复族和已选择的目标输入，不证明任意业务规则、全局等价或任意副作用代码。

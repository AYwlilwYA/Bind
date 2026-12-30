# 具体数据、多入口：实际流程与独立目标对齐

普通结果测试只能发现结果错了。独立目标还可以规定经过哪些函数、观察到多少次调用，以及先后顺序。这里复用已有 GoalStore 审批，不从程序运行结果自动生成目标，也不自动更改原审批。

1. 在已有项目的指定 ProgramPin 上，独立编写并审核目标草稿（同一根入口、确切输入摘要、通道、期望观察、严格先后关系）。例如独立定义 validation-completed 和 normalized-left、normalized-right 观察项，然后声明 observed_order 关系；这只是规则设计示例，不是已批准对象。
2. 按已有 `bind goal init/draft/approve --help` 流程显式审批。使用已批准的对象 SHA，而不是草稿的 SHA；审批者和程序编辑者的权威仍分离。
3. 准备 `bind.standard-multi-data-workflow-goal-alignment-v1` 请求（确切原 policy SHA、现有 GoalStore 的路径/批准版本/批准 SHA、1–9 个原政策 case ID；可选隔离草案及该 case ID）。命令帮助以本机为准：

```sh
bind standard-multi-data-workflow-goal-alignment --workspace WORKSPACE --pin PIN \
  --request REQUEST --request-sha256 REQUEST_SHA256 --output OUTPUT
```

逐个案例查看报告和 `alignment.svg`：MATCH 是当前已选择输入下完整实际观测符合指定独立目标；CONFLICT 是实际违反明确目标；UNKNOWN 是目标缺失、歧义或轨迹/类型证据不足。输出通道分别包含完整最终结果、观察到的 Sum 标签和完整的调用输入；稳定定义、端口、节点和调用指令位置可用于定位。虚线表示实际先后顺序，不表示 payload 因果。截断轨迹不能证明全序列匹配。

独立合成区间示例：先校验，再按左、右输入各执行一次正规化；非法输入不执行正规化。实际6个指定原政策案例的独立目标匹配，4个有效案例共12条先后关系匹配，2个错误出口均无正规化。另一个故意插入额外纯调用的隔离错误草案，最终结果仍完全相同，却触发目标冲突并定位提前发生的稳定调用节点。第三入口没有提供独立流程目标，因此不执行且保持 UNKNOWN。上述仅是合成测试目标，并非用户业务审批。整个原33项门禁没有重新执行，也没有提交草案、推断任意路径或生成修复。

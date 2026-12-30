# 两个候选都通过当前测试时，寻找最小区分案例

如果两个错误修复候选都在一个弱测试中得到正确结果，不要猜哪一个正确。这一工具只在开发者明确选择的原批准输入目录中寻找一个额外的、能区分两个候选的案例，不自行创造业务目标或批准新输入。

它复用原普通 concrete-data 多根 planner、两同型 PortID 引用替换的有限候选、独立具体泛型类型见证和有界静态预测，对每个候选和每个明确原案例预测完整输出与控制事件。只有预测恰好一个候选符合原独立完整结果，另一个结果冲突，且所有目录预测都完成，才进入选择。指标：最少新增案例数（一个），再最小 canonical JSON 输入字节数；同成本案例全部列出，稳定 case ID 选择可复现示例。它不是任意输入域最小或全局不可达证明。

请求 schema `bind.standard-multi-data-distinguishing-witness-v1`：确切原 policy SHA、原显式 bad_request、allowed_port_ids（两个）、domain_case_ids（最多36个原批准案例）、seed_case_id（已经选择但不能区分的原案例）、max_static_steps。运行：

```sh
bind standard-multi-data-distinguishing-witness --workspace WORKSPACE --pin PIN \
 --request REQUEST --request-sha256 REQUEST_SHA256 --output OUTPUT
```

在运行前冻结目录预测、独立原期望摘要、候选及选择。随后仅真实执行弱 seed 和选择的额外输入，对两个候选各做源/独立 checked IR，逐一核对完整控制事件、输出和步骤。未实际执行的目录仍只是预测；没有独立期望控制路径的规则不从程序猜出。预算不足、目录无区分案例、任何静态未知影响最小判断或实际轨迹截断时，返回 UNKNOWN，不给测试建议。

真实既有合成区间工程原33个批准案例，两个候选66个静态预测完成，其中13个可区分。弱案例 availability-8 在两个候选都实际 MATCH；自动选择最小额外案例 availability-0（13字节 canonical 输入），一候选真实 CONFLICT，另一 MATCH。实际只检查了两输入×两候选，不是执行其余目录或完整原33门禁。输出仅是已批准目录里的额外测试建议，相对弱 seed 是新的选择，不是新批准，不自动修复、提交或更改独立目标。

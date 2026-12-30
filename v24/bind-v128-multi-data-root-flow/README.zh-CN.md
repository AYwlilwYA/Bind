# 已接受多入口结构化数据工程：独立目标与实际流程

以当前唯一 Bind 工程对象和现有独立业务批准为依据，而不是根据程序猜测目标。适用于当前普通 concrete-data multi-entry authority，固定现有解释核心与原已接受 ProgramPin、现有独立 policy。入口是确切 DefID；例如不同业务入口可以分别返回嵌套 Result、列表与记录、整数。每个 case 必须在原独立批准 policy，不能把其他入口的 case 拿过来。

命令（由宿主选择自己的工作区、当前 pin、独立政策摘要和批准案例 ID；输出是新的本地目录）：

```sh
bind standard-multi-data-root-flow --workspace workspace.json --pin pin.json \
  --request selected.json --request-sha256 <selected.json文件SHA256> \
  --output evidence
```

请求结构：
```json
{"schema":"bind.standard-multi-data-root-flow-v1","original_policy_sha256":"<现有批准摘要>","selection":[{"entry":"Example.Availability@1::run","case_ids":["availability-5","availability-7"]}]}
```

最多3个明确入口、最多6个原已批准 case、每入口最多4例。实际 profile 是原 concrete data editor 精确组件，不自动迁移旧工程。当前闭合结果支持 bool/i64/text/unit 及其现有 list/record/sum 组合；固定宽度专有编码、map、引用、未知或动态调用等未验证，不冒称支持。运行前只冻结原独立期待和 exact selected root 检查凭据，不代表全局预测。

每例会用原固定核心重新翻译 exact root、独立检查 IR，再实际运行 source 和 checked IR，比对完整类型化结果及保留轨迹。完整控制轨迹验证 activation、return、直接调用、branch/match 与原已接受稳定 NodeID/PortID；布尔短路表达式的实际 checked branch 锚定在原表达式（而非假冒外层语句）。结构化 JSON 保留实际发生顺序与稳定边，SVG 是聚合调用次数与控制节点结果，绿色实线不代表跨调用的任意数据因果；点线仅为展示/对照。原 policy 独立批准的是完整结果，不是目标控制路径，因此控制路径目标始终 UNKNOWN_NOT_INDEPENDENTLY_APPROVED。截断保留完整实际结果比较，但流程 UNKNOWN。未执行的任何原 case 或入口不重新认证。

无新 GoalStore、审批、提交、发布、宿主权限、原生编译或业务目标推测；不重跑完整原 Gate，只显示其历史原收据数量和确切新选中 case 的实际复验。完整 JSON 中的已批准与实际业务数据不应导出给未授权的人。

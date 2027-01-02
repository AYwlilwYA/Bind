# 从实际错误原因定位该审查哪里，而不是改根返回值

给定已经真实运行的有限 cause witness（原 Source 与独立 IR 轨迹、选定输入、见证结果）、当前原 Pin 和明确独立预期错误标签，定位同一图中的最小真实因果证据路径：

    PYTHONDONTWRITEBYTECODE=1 python3 -B causal-location.py \
      --bind /absolute/trusted/bind --bind-sha256 <verified-cli-sha> \
      --locator /absolute/project/locator.json --pin /absolute/current-pin.json \
      --checked-ir /absolute/actual-checked-ir.json --checked-ir-sha256 <raw-sha> \
      --witness-dir /absolute/actual-cause-witness-output \
      --witness-sha256 <result-json-raw-sha> \
      --source-receipt-sha256 <actual-source-stdout-raw-sha> \
      --ir-receipt-sha256 <actual-ir-stdout-raw-sha> \
      --expect-cause MissingDigits --output /absolute/new-location

前置见 [同结果不同错误来源](../bind-causal-error-witness/README.zh-CN.md)。三个明确可选择的独立期望标签为 MissingDigits、InvalidDigit、Overflow。这里提供的目标是独立测试预期，不是现有业务规则的修改、更不是正确性批准。

该入口用原 current check 确认实际 checked IR，重验原完整 Source/独立 IR 事件生命周期，从实际源调用激活、返回错误标签、根 match 选中分支三个事件得到 checked 源位置；用原当前 node/node-list/standard-development-options 查询定位真正稳定 NodeID、指纹、编辑范围。节点查不到或原查询拒绝保留 UNKNOWN，不从路径构造 NodeID。

真实 Overflow 见证，根结果 -40，但故意给不同的独立测试预期 MissingDigits，得到 cause CONFLICT/numeric MATCH。最小证据路径：

- App 根调用 N83：原 checked PC28 激活锁定 parser，原实际稳定指纹；开发选项确认 app_owned=true、已有表达式替换模板可查，但不是某个修复合法的证明。
- 锁定库真实错误返回 N152：Overflow、PC104、事件110，原开发选项明确 locked dependency read-only，不能直接改这个节点。
- App 根 match N84：外层 Error、PC29、事件111，原开发选项为 app-owned statement，但当前表达式替换适配器不支持这个 statement。

实际建议先核对独立期望是否真正想表达的内容。若该测试要求确实正确，需要审查 App 的适配器/调用或根错误处理，而非凭根数值或直接修改锁定库。从这组有限观察不能确定一个正确补丁，所以 repair_candidate=null。仍需独立规则及原完整 Gate，不自动迁移、修改、提交或批准任何东西。该示例是明确错误期望控制，不宣称原 Overflow 实现有 bug；外层 payload 不完整、其他输入未知。

旧六模块图的 DB/WAL/locator/Pin/policy 保持不变；没有运行程序修改或启动浏览器。

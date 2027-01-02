# observe-live：独立结构化只读新输入观察（研究候选）

仅固定公开 current521 学习入口和原正常已接受本地程序图。显式选择真实 context/locator/currentPin、独立目标和新案例原始SHA及新外部输出目录。没有让已有 Gate 或用户规则发生变化。

使用真实工具已经成功创建并运行订单示例后，一行完整命令可重复观察另一个明确的未批准输入：

    python3 -B observe-live.py --context "$CTX" --locator "$PROJECT/locator.json" \
      --pin "$PROJECT/pin.json" --target "$REPO/v24/bind-structured-relation-research/order-relations.json" \
      --target-sha256 "$(sha256sum "$REPO/v24/bind-structured-relation-research/order-relations.json" | cut -d ' ' -f1)" \
      --case "$CASE" --case-sha256 "$(sha256sum "$CASE" | cut -d ' ' -f1)" \
      --output "$NEW_EXTERNAL_REPORT" --test-only

CASE 是独立具体预期JSON（args/expected/reference，如随附new-case.json）。目标与输入必须符合已公开严格结构化关系候选，病例不能已经属于原Gate。使用尚不存在的绝对外部报告目录，且不能在仓库、学习根、原工程、Core或目标/案例所在目录下。没有自动批准/提交。

候选使用固定原真实 versioned verifier、原CLI source-local read/currentPin认证、原LocalProfile/Project readonly/query_only/data_version/sidecar_state，原 source_local_impact.prepare_observation 从当前真实源重新翻译并独立check-ir，原Source run与原Core独立IR执行。不是用任意用户IR或Python替代Bind执行。前后捕获身份、原当前read、Pin、原policy、DB、原组件和明确输入；仅有限结构scope，独立外部脚本，不是原统一CLI新命令或原relation action完整集成。

实际公开81 80badeab真实新输入[8,4,8,0]（不在原6规则）执行2次：原Source/另独立IR真实输出values[8,4,0]、counts[2,1,1]、first_indices[0,1,3]、inverse[0,1,0,2]、duplicate_count1，与独立期望一致，310步、effect0、checkedIR 9eb9585d…dd52，公开关系目标MATCH720步。原身份未改。原实测保存回执时阶段72KiB超过预定峰64KiB，随后仅精确成功重复副本32768B经另行批准、逐字复原/恢复ledger清理，真实原回执保留，未重跑正例。实际输出目录包含可较大的完整只读回执及checkedIR，须预留磁盘空间。

## 真实0执行拒绝对照
- wrong-current-pin：实际rc2、输出目录未创建、0次测试执行。
  {"actual_test_only_executions":0,"approval_granted":false,"gate":false,"ok":false,"reason":"exact normal accepted local authority","status":"UNKNOWN"}
  stdout SHA e4edacef16d3af264c12fe28c90c20e558a032e795d90acc70401b2f401ba37c；case SHA 586f2048786405ff02ba37dd9c84bd9812fa9ccc08a0e1408be462a089160473
- wrong-case-structure：实际rc2、输出目录未创建、0次测试执行。
  {"actual_test_only_executions":0,"approval_granted":false,"gate":false,"ok":false,"reason":"explicit independent concrete expectation","status":"UNKNOWN"}
  stdout SHA 632df2f81353880410d058841c70438653dcb2115efaf2c7cec70efb7f828d51；case SHA cf893e72dd6003cb3fbbefa87ad8f452cbe2ffc7145bf95cf7d1f2ea67402d0f
两个拒绝前后自己的订单DB、Pin、policy、locator及另一真实Pin SHA原样。身份负例仅使用另一个原独立合成工程的Pin，未打开其程序图；结构负例使用公开radix-plan-example/radix.lock.json作为错误case结构。不代表Gate或自动批准。

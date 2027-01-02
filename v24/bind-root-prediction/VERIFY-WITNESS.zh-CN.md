# 从预测见证到真实独立测试

根 bindlang branch predict 的 PREDICTED_NOT_EXECUTED 不是测试通过。本只读研究桥消费真实当前图的已产生预测，重新查询当前 Pin/NodeID、重新用原 checked IR 校验，并实际运行一个明确的 test-only 根输入，比较独立业务目标。不是重新播放旧收据，也不把新输入添加到原 Gate，不自动批准或提交。

## 统一根入口（固定 current521）

显式当前 context、locator 与 Pin；以下均须为真实已核验的目标、输入及新证据目录，不能让程序的实际输出成为独立预期。实际公开 Git dccfa9b 的根命令再次真实 Source/独立IR 双路 MATCH，-31 UNKNOWN 且零执行；输出与原独立桥逐字相同，原五项权威文件未改变，原标准库根查询也实际通过。

```sh
./bindlang --context "$CTX" --locator "$LOC" --pin "$PIN" branch verify \
  --prediction "$PRE" --prediction-sha256 "$PRE_SHA" \
  --prediction-report "$EVIDENCE/prediction/report.json" \
  --catalog "$CATALOG" --checked-source "$TRANSPORT" --checked-ir "$IR" \
  --intent "$INTENT" --intent-sha256 "$INTENT_SHA" \
  --case audit_denied --expected-i64 -30 --test-only --output "$NEW"
```

## 独立操作（供审计复建）

先用实际公开根 branch predict，将完整 JSON stdout 保存到 PRE 文件，并保留新证据目录。PRE_SHA = PRE 文件的真实字节 SHA（`sha256sum "$PRE" | cut -d' ' -f1`）；不要读取 PRE 中的 `prediction_stdout_sha256` 字段来填这个参数，该值绑定下层报告而非 PRE。真实公开根误传该字段实际返回 UNKNOWN、零执行。原独立业务目标必须事先明确：例如公开六模块订单意图里的 audit_denied，明确预期 -30、库存/账户/审计各一次、后续解析与报价不执行。用原已提供独立 case-class 的数字预期，不能从这次程序输出倒推；选择这个 case 只提供业务参考，不把新的 args 当作原批准用例。

使用实际正规原 current521 源 CLI、原 locator/当前 Pin、同一当前图的原只读 flow 静态 catalog/checked transport/IR。以下省略实际绝对路径，所有摘要使用真实文件字节计算：

    python3 -B verify-witness.py \
      --bind BIND --locator LOCATOR --local-pin CURRENT_PIN \
      --prediction PREDICTION_STDOUT --prediction-sha256 PRED_SHA \
      --prediction-report PREDICTION_EVIDENCE/prediction/report.json \
      --catalog ACTUAL_CATALOG --checked-source ACTUAL_TRANSPORT \
      --checked-ir ACTUAL_CHECKED_IR \
      --intent INDEPENDENT_INTENT --intent-sha256 INTENT_SHA \
      --case audit_denied --expected-i64 -30 --witness 0 \
      --test-only --output NEW_EVIDENCE

本工具目前明确锁定原实际 source-local CLI 0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd 与原只读 flow/lifecycle 组件精确闭包。它检查原正常 locator/current Pin、原 policy raw SHA、现有 WAL 必须空、历史预测 stdout 与原统一报告/底层 solver raw SHA、一致的 stable NodeID/路径、当前 Core 检查与原 attestation。必须是尚未运行且不同于原 Gate 输入的一份候选。原 Core source/independent IR 分别真实运行，默认拒绝外部 host、无 effect，并验证原完整同步事件生命周期。

实际报告区分：
- MATCH：当前预测的分支前缀、实际值、独立调用次数与顺序均真正匹配。
- CONFLICT：实际双路正常运行一致，但选定独立目标/预测不匹配。错误的独立参考也可能导致此结果，不自动判程序存在缺陷。
- UNKNOWN：身份、独立目标、实际执行或完整事件证据不足；不视为通过。

原始参数、查询、双路实际 stdout/stderr 与摘要保存在新压缩证据；没有自动写入 Store 或更新规则。

## 实际三类结果

使用已经公开且真运行的根 branch predict 输出，原真实 G06 当前 N60 witness：stock=0/account=1/audit=-100、quantity_text="19"、price=11、live=false。再次原真实 current node/check 独立 check-ir 和实际 Source/IR 运行，两个完整事件流一致。真实 N35 stock 返回 true，N38 account 返回 true，N41 audit 返回 false；真实 PC11 false→15、17 false→21、23 true→24，结果 -30。独立审计目标八个角色次数和两个顺序全 MATCH。

独立对照明确改选原另一个 case-class account_denied（预期 -20），并重新实际 Source/IR 各一次，仍得到 -30，完整分支同预测但独立预期 CONFLICT；这证明拒绝错误目标参考，不冒充发现新程序缺陷。

再尝试无法与原独立 case-class 匹配的 -31 预期，UNKNOWN，在任何根输入执行之前停止。四次实际双路运行只属于两个有限新测试，不属于原 Gate。原 DB/WAL/locator/Pin/policy 全部逐项 SHA 保持。

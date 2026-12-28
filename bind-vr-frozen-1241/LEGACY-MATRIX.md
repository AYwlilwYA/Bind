# 原 Bind V2 → VR 行为迁移矩阵

基线来源：`legacy-v2-original/extracted/verify.py` 和 `bind_closures.py::check`。原文件不修改。2026-12-28 在原解压目录执行 `python3 verify.py`，退出 0，4.300 s：两组原解释器有效案例、变异、14 张坏图拒绝、各 200 次重排全部通过。**这仅证明旧基线，不证明 VR 同一运行时已覆盖。**

VR 新图采用结构化语义对象，不声称原平面键格式直接兼容。下表逐项记录行为要求和真实新入口验收。

本组 test_legacy_tooling.py 6/6（9.300s），test_legacy_payments.py 初轮3/3（6.877s），通用lease补齐后4/4（2.444s），包含参数化场景。旧平面格式不直接兼容。

| ID | 原始验证现象（独立预期） | VR 迁移目标 / 当前证据 |
|---|---|---|
| C01 | Demo：共享格初值10，f(3)=16，写20后f(3)=26 | PASS · LegacyUnified.test_closures_recursion_cancellation_and_explicit_gc，真实16→26 |
| C02 | Make(10) 与 Make(100) 隔离；第二个 f(3)=106；外层帧释放但闭包持格 | PASS · 同测试，106隔离，捕获引用真实共享，外层运行帧清理 |
| C03 | 取消深递归一支；另一份 f(20)=310；仍可用旧闭包 f(0)=20 | PASS · 实际cancel一条递归子链、另一条310、原闭包20 |
| C04 | f(10000)=50005020，峰值10001调用帧，结束后0帧 | PASS · 10000递归输入，结果50005020，峰值至少10001 contexts；结束无active |
| C05 | 最后外部捕获引用删除，2格/帧均回收 | PASS · Engine.collect 显式heap可达性，最后释放所有结果根，live=0/roots=0 |
| S01 | 嵌套扫描跳过 skip、遇 found，提前停止，不读后面的 fault | PASS · LegacyUnified.test_scan_early_exit_errors_cancel_and_graph_change，skip退出整行、found提前返回 |
| S02 | 读 fault 返回结构化 error；非找到 | PASS · 同测试，原fault结构和独立reason=error |
| S03 | 空行和 more 后穷尽，not-found | PASS · 同测试，not-found |
| S04 | 取消扫描，仅一个取消终态，无子调用残留 | PASS · 实际运行20步后cancel，终态cancelled且无active；新dispatch步非旧虚拟2ms |
| P01 | 每次4000ms paid：提交于0、3000，4000成功；7000迟到进对账 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P02a-d | 首轮3300ms failed/network/pending409/declined，次轮900ms paid：3900成功，旧轮失败不污染 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P03 | 三次无回复，9000未知，3次同键同参数，独立扣款1次，余额998800，导出对账键 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P04 | 无重放授权时，永久无回复仅一次提交并未知 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P05 | 10ms declined：一次提交且明确拒绝 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P06a-b | charge 20ms error、timer error：未知且 source分别为 charge/timer | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P07 | network100ms、pending409 200ms、paid20ms，发出时刻0/350/800，820成功 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P08 | 无重放授权的 pending409 不重试 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P09 | 首次调用不终止，第二次3100成功；原句柄隔离/未假称已释放，timer于3000释放 | PASS · test_legacy_stuck_resource_quarantine_and_isolated_confirmed_release，真实通用lease保持quarantined、watch8100、未假称释放。VR timer是内部journal事件，3000已consumed，不伪造外部timer句柄释放。 |
| P10 | 隔离工作者请求8100终止、8101释放，前台3100成功 | PASS · 同测试，隔离真实OS子进程收到SIGTERM并观察exit -15后才确认8101释放，前台3100。 |
| P11 | 3000取消与paid同刻默认取消优先；一次提交，迟到成功进入对账 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P12 | 无取消时同刻3000paid优先于timeout，只有一次提交 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P13 | 3200取消，两次调用，不被后续回执改变前台 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P14 | 第三次迟到11000，9000前台未知保持，11000对账确认 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P15 | 回执业务键不符，不能接为成功；4110未知 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_core_temporal_and_financial_oracle |
| P16 | a、b两根交错，分别4000/4600成功且键身份不串 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_multi_root_isolation |
| M01 | 仅改扫描图错误接线：fault返回 from-handler，正常仍 found | PASS · VersionStore.bind更换内层error结束接线，fault→from-handler，正常found不变 |
| M02 | 重试限制由3改2：丢包6000未知，2次提交 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_config_mutations_and_independent_negative_dedup |
| M03 | 删除 late success接线：4000迟到不结束前台，6000未知 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_config_mutations_and_independent_negative_dedup |
| M04 | 同刻优先级反转：cancel与paid同刻判为paid | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_config_mutations_and_independent_negative_dedup |
| M05 | backoff由250改500：network1ms，paid2ms，503成功 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_config_mutations_and_independent_negative_dedup |
| M06 | 关闭模拟服务商去重：3次独立扣款，余额996400；负对照 | PASS · 新JSON+统一Engine DurableRuntime，独立旧支付oracle test_legacy_config_mutations_and_independent_negative_dedup |
| M07 | 删除14项具体接线或错误引用：检查器全部拒绝 | PASS · 新图14种独立无效接线确实拒绝（对应新结构语义，非原flat键直接兼容） |
| M08 | 两张原图各随机重排200次，core行为及闭包16→26不变 | PASS · 本组同一combined图随机递归重排dict keys 200次，Demo及4个扫描案例每轮；durability组 test_200_key_order_permutations_use_same_graph_semantics 独立实际完整payment late-fail场景200次（Engine+durable+服务），均保持数组顺序。 |

原坏图集合：删除 `scan.outer.inner.end.error`、`scan.outer.end.ok#hit`、`pay.attempt.end.error#A`、`pay.attempt.end.error#B`、`pay.attempt.B.start`、`pay.end.cancelled`、`scan.end.cancelled`、`pay.attempt.A.stop`、`pay.attempt.B.release`、`pay.attempt.start#first`、`pay.check.b`；新增错字目标 `pay.attempt.B.strat`、改 `pay.attempt.B.start` 为不存在的源 `foo`、非法expired错误线 `pay.end.unknown#bad`。VR 新图的等效负例必须真正走新检查器，不以原14条直接替代。

验收约定：只有实际统一运行时执行对应场景且独立预期吻合才标通过；单独/旁路旧解释器、组件测试、文档设计均不能算统一验收。对于旧机制中没有新等价实现部分，保留未覆盖原因，不用“差不多”代替。

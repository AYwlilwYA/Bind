# 独立因果冲突→稳定根修复请求（只读候选）

本工具先从明确独立流程目标和真实原 Source/IR 生命周期证据定位错误，再调用原当前图查询得到实际稳定身份与类型模板。它不需要用户先猜要改哪个 NodeID，不从数值结果生成业务规则，不自动产生批准，也不执行候选、写图或提交。输出 PROPOSED_NOT_PREVIEWED 表示待审查假设。

只考虑以下有限形状：
- 独立目标明确禁止的一个实际 app-owned 静态调用边，以及同 caller/module/boundary 唯一明确必需而缺失的目标边。原真实静态调用定义/PortID、参数 ABI/type 必须完全对应，按旧实际求值顺序映射参数。
- 两个同 caller 的明确互斥业务角色，在既有原完整观察中都有实际双方向相反的案例；不能忽略已经正确的同类案例。实际选择定义必须是一个由直接 Bool formal 控制、两边各一个直接调用并立即返回的简单条件。实际生命周期中的 Bool formal 与实际 branch condition/后继均须一致，候选只在这个已证形状中考虑取反现条件。
- 独立目标或实际因果不唯一、复杂控制、锁定库、未知 shape、没有双方向证据，不猜修改：UNKNOWN。两个根是上述有限形状中具体的局部候选，不证明全局最少修改或全输入正确。

## 调用

从实际原只读 source-local flow 完整参考观察保留的目录读取 call-flow-reference.json、checked source/IR 与实际 Source/run-ir receipts；独立业务 intent 在执行前给定，而不是根据程序输出推导。按原正规图工作流取得真实 current locator/Pin。

    python3 -B propose.py \
      --bind BIND --locator LOCATOR --pin CURRENT_PIN \
      --intent INDEPENDENT_INTENT --intent-sha256 INTENT_SHA \
      --flow ACTUAL_FLOW_DIR --flow-sha256 FLOW_REPORT_SHA \
      --output NEW_EVIDENCE

此版锁定已真实验证的原 source-local CLI 0b8232e0cdb3ba50e059ce60429721252e59de98fb06538ccb25c820c4faf2cd；SHA 取真实文件字节。原当前 check 与已有观察的 checked/source SHA 一致、原精确组件生命周期重新对照八案例，工具进行新的真实 node-list / node / standard-development-options / standard-ports 查询验证合法模板。只读原 DB/WAL/policy/current Pin 保持。

## 真实例子

现有六模块独立订单目标要求实时 verified、缓存 cached、禁止 legacy_source、要求 cache_source。原错误图 8 条数值规则仍通过，实际完整流程有三个冲突，不代表可直接从数值推导修复。

这里没有传 N8/N90 或任何路径位置。实际自动从独立静态缺边/禁边推出现图 N8 调用目标修复，旧 price PortID port:9（i64）对应新目标 port:2（i64），保留实际参数 ref port:3。再从原 cached/live/live_zero_price 双向角色冲突及 Bool 真实输入、checked 分支、直接返回路径推出 N90 条件取反：live_required port:16 (bool)。实际 cached_order false→N93 verified（独立要求 cached）；另两实际 live true→N87 cached（独立要求 verified）。

最终两份原表达式请求与之前独立实验中真实已审查两根请求逐字 canonical 相同；此前实验的联合候选 Gate8、独立flow8/static3通过，仅证明那次真实候选，本站不重播为本次候选执行。正式批次 CLI 仍 HOLD。本入口输出 PROPOSED_NOT_PREVIEWED，不能将这两份模板拼成正式 token 或宣称已提交。

真实反例：省略缓存方向的独立业务案例，只有单向对照则 UNKNOWN；另提供两个都缺失的必需来源，没有唯一替换目标，也 UNKNOWN。均不输出可接受候选、不申请批准。原权威保持。

## 统一根入口候选（固定 current521）

```sh
./bindlang --context "$CTX" flow repair-hypothesis --intent "$INTENT" --intent-sha256 "$INTENT_SHA" \
  --flow "$ACTUAL_FLOW_DIR" --flow-sha256 "$REPORT_SHA" --output "$NEW"
```

`REPORT_SHA` 是原真实 `call-flow-reference.json` 的字节摘要；独立意图和实际 current Pin 不可替代。现有 `flow propose` 仍是原 reviewed order proposal。候选根独立真实验收：正例实际10个当前图查询 rc0、N8/N90两个表达式，PROPOSED_NOT_PREVIEWED 输出与原真实助手逐字一致；两缺失来源的不唯一反例 rc2 UNKNOWN且无候选目录；5份原权威文件不变。真实已公开 Git f9ae3a8e 根入口再次正向通过、N8/N90请求与独立真实查询逐字一致，不唯一 UNKNOWN 亦逐字一致；原五项权威文件不变，旧 flow propose --help 保留原 request-file/request-sha256/trace-limit，实际未 preview/审批/提交。

## 公开根身份负控

实际公开 Git 85480b1（与 f9ae3a8 的根、dispatcher、propose.py 逐字相同）分别查询：错误 flow 报告 SHA → rc2 UNKNOWN（exact input changed）；另一真实 G03 工程的 r3 Pin 配 G06 locator → rc2 UNKNOWN（exact original current pure locator）；自己预先创建的输出目录 → rc2 E_SCOPE，哨兵与目录原样。前两例无候选目录。原两个工程的权威文件、旧 WAL、独立意图及 context SHA 均保持，不预览、不批准、不写图。

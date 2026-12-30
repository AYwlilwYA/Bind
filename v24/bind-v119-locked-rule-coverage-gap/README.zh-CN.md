# 发现原门禁漏测的重复业务规则

工具仅支持已经固定的普通纯同步锁库工程、精确 ProgramPin、原始 Gate 及固定 checked IR schema5。它不是语言规则、没有新权限，也不修改数据库、库锁或原批准。

例子：业务要求订单重量和收货重量都大于零；两处重复零重量判断被错误修改。即使旧门禁全部通过，也不能证明这个独立规则仍成立。本工具在明确的独立诊断范围检查已有批准的有限输入，而不是自行猜测业务规则。

- 原工程的已批准 Gate 保持原样。诊断输入必须来自另行明确批准的完整 typed final/branch GoalStore 目录，且必须不属于原 Gate；这是纯值只读诊断，不是原 Gate 的批准。旧命令的原 Gate 输入限制不改。
- 请求明确指定两个不同 owned 函数的整数比较分支叶节点及原指纹、新整数值。两处须有同一原比较运算和同一明示的旧、新值，分别使用原叶节点纯变换，再组合仅这两个独立局部差异，保留全部旧稳定身份、端口和库锁。
- 在独立私有派生对象上实际执行原候选 Gate；另验证全部明确诊断输入的完整 typed source/checked-IR 返回，以及实际稳定分支路径。原 Gate 通过且独立目标冲突才是覆盖缺口。完整顺序证据缺失时分支定位 UNKNOWN，即使完整最终值和完整计数仍可独立证明冲突。
- 只有完整期望值的每一个字段已由独立目标明确批准并与 checked 类型一致，才生成完整测试建议。建议不是新 policy 或 Gate 批准；不自动改变或发布原工程，不能直接作为提交预览 token。若原 Gate 已拒绝，则不是漏测的成功 Gate。

```sh
bind standard-locked-rule-coverage-gap \
  --workspace workspace.json --pin pin.json \
  --request request.json --request-sha256 <确切请求文件摘要> \
  --output <新私有诊断目录>
```

请求 schema 为 `bind.standard-locked-rule-coverage-gap-v1`。
- `diagnostic_scope` 必须明确为 `explicit-independent-pure-read-only-diagnostic-not-gate`。
- `original_policy_sha256` 固定当前原始 Gate 批准。
- `sites` 恰两项，分别含 `node_id, old_node_sha, value`；value 为已有整数常量对象。
- `typed_goals` 与 `branch_goals` 沿用 `id,store,revision,approved_sha256,args` 完整独立目标目录格式，必须具有同一明确原 root/input 集合，输入完全不在旧 Gate 中。typed 期望是完整 Sum scalar-record payload，每一项字段与 case 标签都必须显式独立批准。branch 目标必须明确两个真实所选分支位置。

输出区分原 Gate、独立目标、完整结果、实际分支顺序、完整计数、定位未知及未批准的测试建议。不是全域自动生成输入、任意程序证明或 native 执行证明。

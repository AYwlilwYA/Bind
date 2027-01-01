# 原规则都通过，为什么折扣还是改错了？

Bind 的原始业务 Gate 只检查已经独立写明的规则；如果原规则没覆盖某种情况，Gate 通过不代表那种情况也正确。这里提供一个**完全可选**的边界输入工具。它根据你另外提供的独立业务目标生成最多 16 个候选输入，交给已有的 Bind read-only impact 实际比较旧图和候选图，不修改原程序或批准规则。

例如这个合成的九模块报价练习：VIP、满 100 分才能享受 7% 折扣。原有四条规则碰巧都没覆盖这个折扣分支，所以把图中的 7 改成 8，旧 Gate 仍通过。用独立价格规则检查新的候选输入后，实际发现：

- 输入：商品金额 100 分、VIP 档位 1、本地配送 0
- 独立期望：197 分（折后 93 + 税 4 + 运费 100）
- 旧图实际：197 分
- 候选图实际：196 分
- 原有四条业务规则不含这项输入。

这是**另一个明确的合成练习**，不是用户提交的原报价复现、任何用户的真实订单或生产业务规则。另有已明示但未选中的候选及其他输入、路径保持 UNKNOWN。发现反例只说明这组输入与独立规则冲突，不等于找到所有错误。

## 1. 先准备练习和独立目标

使用支持当前文档中 source-local 图查询和 impact 的真实 Bind 工具绝对路径，已有自己真实本机构建的 attestation.json，以及公开 Bind.Data.Index@1 库。有关真实本机构建过程参见对应的公开 source-local 入门文档。不要使用 Bash 自带的 bind。

```bash
set -eu
BIND="/实际Bind可执行文件的绝对路径"
ATT="/实际本机构建的attestation.json"
LIB="/实际公开纯库目录"
TOOLS="/本工具目录"
D="$PWD/quote-boundary-practice"
mkdir "$D"
cp "$TOOLS/examples/quote/"*.bind "$D/"
cp "$TOOLS/examples/quote/independent.spec.json" "$D/"
cd "$D"
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
"$BIND" project source-local plan --module-manifest modules.bind \
  --rules-text rules.bind --library-dir "$LIB" --attestation "$ATT" \
  --attestation-sha256 "$ASHA" --review review.json --directory "$D/project" > plan.json
```

阅读实际 `rules.bind` 和完整审核回执 `review.json`，只有你明确接受这个固定练习的独立规则时才执行：

```bash
RH="$(python3 -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project source-local start --module-review --review review.json \
  --review-sha256 "$RH" --accept-reviewed-rules --directory "$D/project"
LOC="$D/project/locator.json"
PIN="$D/project/pin.json"
```

`independent.spec.json` 是**另外写明**的业务目标，而不是从 Bind 旧输出复制来的答案。它声明 subtotal 的合法区间 0..2000，tier 和 zone 的区间 0..1，关键金额 50、100、1000，以及两个完整的 VIP 场景（100 分本地、1000 分远程）。独立规则是：有效金额按条件减去 7% 且向下取整的折扣，折后金额税费为向下取整的 1/20，满 1000 分免运，未满时本地运费 100、远程 200，低于 50 分加处理费 5。非法输入按独立规则返回 -1。

该工具的期望表达式只允许显式 i64/Bool 输入、整数/Bool 字面量、加减乘、数学向下取整的 `//` 与对应的 `%`、同类型比较、布尔逻辑和条件表达式。不是 Python 执行器，不允许函数调用、属性访问、任意代码或文件访问。整数中间结果超 i64、除数为零时相应输入不产生独立期望，显示 UNKNOWN。这里只对这份独立表达式负责；它不替你定义价格或决定哪份业务规定真实有效。

## 2. 只读定位候选节点，不提交

```bash
printf '%s\n' '{"relation":"standard-find-expression","definition_id":"App.Local@1::vip_rate","match":{"op":"const","value":7}}' > find.request.json
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" \
  --request-file find.request.json > find.json
python3 - <<'PY'
import json
q=json.load(open("find.json"))
assert q["ok"] and q["app_owned"] and q["total_matches"]==1
[n]=q["matches"]
assert n["value"]=={"op":"const","value":7}
with open("edit.json","x") as f:
    json.dump({"op":"standard_replace_leaf_v1","node_id":n["node_id"],
               "old_node_sha":n["node_sha"],"value":{"op":"const","value":8}},f)
PY
```

这个文件只是用于只读观察的候选请求；没有执行 commit，也没有审批这次改动。NodeID 和指纹来自自己的当前程序图，不要照抄别人项目的身份。

## 3. 生成独立候选输入、交给原 impact、查看反例

```bash
python3 -I -S -B "$TOOLS/bind-boundary-probes.py" plan \
  --spec independent.spec.json --cases candidate-cases.json --plan boundary-plan.json
"$BIND" project source-local impact --locator "$LOC" --local-pin "$PIN" \
  --request-file edit.json --cases-file candidate-cases.json > impact.json
python3 -I -S -B "$TOOLS/bind-boundary-probes.py" summarize \
  --plan boundary-plan.json --impact impact.json --pin "$PIN" > boundary-summary.json
python3 - <<'PY'
import json
d=json.load(open("boundary-summary.json"))
print(d["existing_gate"]["status"])
print(d["first_counterexample"])
print(d["coverage_of_other_inputs_and_paths"])
PY
```

先选用户明确提供的场景，再选关键值及相邻值，最后选择区间端点与中点；只保留前 16 个不同输入（或你明确要求的更低上限）。它不是笛卡尔积全探索，不是实际分支覆盖率，不能宣称未测试路径不可达。影响报告来自 Bind 原检查后旧 source/候选 source 与独立 IR 实际运行；辅助摘要比较你提供的原回执，并记录其原始 SHA，不替代原 Store/Pin 的实时身份核验。

如果没有自己确定的独立目标，将规格的 `reference` 和 `expected_expression` 都置为 `null`。仍可观察候选在哪些输入改变输出，但这些变化的业务正确性保持 UNKNOWN，即使旧 Gate 仍通过。本练习实际验证了这种情形。不要为了让程序通过而从旧图或候选图输出反推规则。任何新增业务规则都只是待审查的测试候选；只有另外明确审核接受后，才能改变实际项目。此工具不会批准、提交或迁移任何内容。

**已实测范围：** 既有本机 source-local 锁定多模块的 leaf 候选 impact，纯 i64/Bool 输入和标量输出。当前正式 ordinary 的 impact 范围本来较窄，不能由本例推定支持正式锁定多模块；本辅助工具不扩大原 CLI 的支持范围。缺少独立参考、输入截断、未覆盖路径或不支持的结果都不宣称正确。
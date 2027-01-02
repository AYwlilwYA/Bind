# V174：结果一致，但非相邻调用执行顺序错误

**这是 Bind 0.1 的源码预览，不是可安装工具包。** 本扩展只改变既有锁定工程的图移动安全范围及流程修复候选生成；没有新增底层原语、语言标准、profile、图操作或宿主权限。源码已进行真实隔离验证，原正式 V169 的普通命令尚未集成非相邻移动，不能把下面的候选结果当成正式版本已经可用。

## 1. 它解决什么？

库存、权限、审计三个检查都对最后的业务结果有影响。如果它们是输入独立、无副作用、总能正常结束的调用，调整顺序仍可能得到相同的业务结果。

```text
原图：权限 ──> 审计 ──> 库存
目标：库存 ──> 权限 ──> 审计

候选 A：库存 ──> 权限 ──> 审计  ✓
候选 B：审计 ──> 库存 ──> 权限  ✗
```

目标不是从原程序的输出推导出来的，而是由业务方另外写下两条先后规则：库存应在权限之前，权限应在审计之前。仅要求第一条规则时，两种移动都会满足，Bind 必须报告 `UNKNOWN`，不能挑一个自认为正确。

此次扩展复用原 `standard_statement_move_v1`：允许将同一块中一个已存在的直接调用绑定语句移动到另一个既有间隙，跨越 2 至 7 个其他调用。逐个检查整个跨越区间内的调用是否属于现有的已检查总纯标量子集、是否使用不变的形式参数或类型明确的常量、是否为各自新的局部绑定；还核对原词法引用和控制目标。任何依赖、可能溢出或不受支持的求值、库内部移动、作用域不明、动态调用、状态或外部副作用，都不会被当成可证明安全的一种顺序。

仅考察有限的两个端点移动及保留原图。如果有未解析的成员、两个都符合、预算不足或轨迹不完整，就返回 UNKNOWN。这里的“唯一”不是任意程序所有可能修改中的全局唯一。

## 2. 实际验证了什么？

使用七模块的库存应用，真实依赖 `Bind.Data.Index` 和 `Bind.Data.MapPatch` 两个原锁定库。以下为实际观察结果，不是计划：

- 原正式工具建立新合成 r1，15 条独立业务结果规则全部通过；四种实际情境（正常预留、库存拒绝、权限拒绝、审计拒绝）的 Source 与 checked IR 完整执行证据一致。尽管每个完整业务结果正确，独立的库存→权限关系均有冲突。
- 隔离候选使用真实原正式只读 Workspace、原引擎与原 Gate。两种移动分别重新执行完整 15 条规则，全部输出符合独立预期；再分别核验四种实际流程，只有 A 满足两条流程关系。
- 644 个稳定节点身份全部保留，0 个新增、0 个退役，仅 9 个节点的路径变化。独立逆向移动得到完全相同的原图。
- 仅保留一条目标关系时，两种候选都经真实验证匹配，结果 UNKNOWN。限制候选预算、截断轨迹、跨越可能溢出的计算、跨越有本地依赖的调用，也都没有提出修复。
- 原普通工具的相邻移动与实际预览仍通过；原普通工具的非相邻动作仍明确 E_SCOPE。初始两次隔离测试的预检停止记录被保留，后续只修正配置路径对象和目标数组排序的比较方式，没有更改业务规则、请求原字节或授权。

原合成 r1、库锁、独立规则和数据库不变，没有任何候选获批、提交或发往外部。这里未证明所有可能输入的功能等价或执行步数等价。

## 3. 用现有正式普通工具复现“顺序错误”的诊断

需要实际已安装并可运行的正式工具，例如本次验证所用 V169，而不是下载两份源文件后自称安装了新命令。

以下操作是新建合成学习项目的初始文本草案；一旦建立 accepted 图，就按 [AI 图操作入门](../../AI-START.md) 使用真实项目身份、节点身份、查询、预览，不要覆盖存储文件或把整图 JSON 当普通文本源码。

从公开的 [V165 六模块仓库示例](../bind-v165-locked-order-and-read/examples/warehouse/) 复制到新的可写目录。下面在**复制后、尚未创建工作区的新目录**执行。它增加审计模块和独立审计拒绝规则；原六模块示例和已接受的任何项目均不修改。

```sh
set -eu
BIND=/path/to/genuine-installed-toolkit/bind
test -x "$BIND"
"$BIND" project doctor
# 此时当前目录是刚复制的六模块示例，尚未建图。
python3 - <<'PY'
from pathlib import Path
p=Path(".")
assert not (p/"program.sqlite").exists()
assert not (p/"workspace.json").exists()
assert not (p/"audit_policy.bind").exists()
def replace_once(s,old,new):
    assert s.count(old)==1
    return s.replace(old,new)
m=p/"modules.bind"
m.write_text(m.read_text()+'module("audit_policy", "audit_policy.bind")\n')
(p/"audit_policy.bind").write_text(
    "def check_audit(level: i64) -> bool:\n    return level >= 2\n")
a=p/"app.bind"
s=a.read_text()
s=replace_once(s,"permission_level: i64) ->",
                 "permission_level: i64, audit_level: i64) ->")
s=replace_once(s,"    stock_ok = check_stock(stock_level)\n",
                 "    audit_ok = check_audit(audit_level)\n"
                 "    stock_ok = check_stock(stock_level)\n")
s=replace_once(s,"    match load_stock(rows0=stock_rows):",
                 "    if not audit_ok:\n"
                 "        return make_error(kind0=\"AuditDenied\", pos0=-1, sku0=\"\")\n"
                 "    match load_stock(rows0=stock_rows):")
a.write_text(s)
r=p/"rules.bind"
lines=r.read_text().splitlines()
assert len(lines)==14 and all(s.count(", expected=")==1 for s in lines)
base=next(s for s in lines if s.startswith("case('two_line_reservation', "))
prefix=base.split(", expected=",1)[0]
audit=prefix.replace("case('two_line_reservation', ",
                     "case('audit_denied', ",1)
audit+=", audit_level=0, expected={'case':'Error','value':{'kind':'AuditDenied','index':-1,'key':''}})"
r.write_text("\n".join([s.replace(", expected=",", audit_level=2, expected=",1)
                        for s in lines]+[audit])+"\n")
PY

"$BIND" project plan --text-source modules.bind --rules-text rules.bind \
  --review review.json --text-package App.Warehouse > plan.json
```

先阅读 `rules.bind` 的 15 条结果规则和生成的 `review.json`，确认是你愿意接受的**新合成学习项目**。仅在你明确认可后：

```sh
REVIEW_SHA=$(python3 -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')
"$BIND" project start --review review.json --accept-reviewed-rules \
  --review-sha256 "$REVIEW_SHA" > start.json
```

这只接受新示例的结果规则，不等于授权任意流程或未来修复。以下从真实当前图查询节点。输出另放在项目目录外的**新建同级目录**，不得放进正式工具、原工作区或输入文件目录；这是原有保护规则。

```sh
EVIDENCE=$(mktemp -d "$(cd .. && pwd)/bind-flow-evidence.XXXXXX")
printf '%s' '{"schema":"bind.standard-locked-call-flow-reference-v1","cases":[]}' \
  > static.request.json
STATIC_SHA=$(sha256sum static.request.json | cut -d' ' -f1)
"$BIND" standard-locked-workflow-goal-review \
  --workspace workspace.json --pin pin.json \
  --request static.request.json --request-sha256 "$STATIC_SHA" \
  --trace-limit 16384 --output "$EVIDENCE/catalog" > static.stdout.json
```

应看到真实 `STATIC_CATALOG_ONLY`。接下来只把**预先指定**的业务流程关系绑定到你当前工作区的真实调用节点，不从执行结果推测目标，不复制他人的 NodeID：

```sh
python3 - "$EVIDENCE/catalog/call-flow-reference.json" <<'PY'
import sys,json,pathlib
d=json.load(open(sys.argv[1]))
assert d["ok"] and d["status"]=="STATIC_CATALOG_ONLY"
assert d["program"]==json.load(open("pin.json"))
root="App.Warehouse@1::main"
names=("check_stock","check_permission","check_audit")
selected={}
for name in names:
    rows=[a for a in d["catalog"]["anchors"]
          if a["caller"]==root and a["callee"]=="App.Warehouse@1::"+name
          and a["boundary"]=="APP"]
    assert len(rows)==1
    selected[name]=rows[0]
def occurrence(name):
    a=selected[name]
    return {"node_id":a["node_id"],"node_sha256":a["node_sha256"],"count":1}
def before(a,b):
    return {"from":selected[a]["node_id"],"to":selected[b]["node_id"],
            "kind":"same_direct_parent_return_before_activation"}
# 这两条业务先后关系是独立明确给出的，不是从图推测的。
relations=[before("check_stock","check_permission"),
           before("check_permission","check_audit")]
cases=[{"case_id":cid,"occurrences":[occurrence(n) for n in names],
        "relations":relations}
       for cid in ("two_line_reservation","stock_denied",
                   "permission_denied","audit_denied")]
out=pathlib.Path("flow.request.json")
with out.open("x",encoding="utf-8") as f:
    json.dump({"schema":"bind.standard-locked-call-flow-reference-v1",
               "cases":cases},f)
PY
FLOW_SHA=$(sha256sum flow.request.json | cut -d' ' -f1)
"$BIND" standard-locked-workflow-goal-review \
  --workspace workspace.json --pin pin.json \
  --request flow.request.json --request-sha256 "$FLOW_SHA" \
  --trace-limit 16384 --output "$EVIDENCE/diagnosis" > diagnosis.stdout.json
python3 - <<'PY'
import json
d=json.load(open("diagnosis.stdout.json"))
print("状态：",d["status"])
for x in d["actual_cases"]:
    print(x["case_id"],x["status"],[z["status"] for z in x["relation_reference"]])
PY
```

这条**现有正式命令**可以实际指出顺序冲突。原普通工具也允许已存在的严格相邻修复族 `app-adjacent-total-call-order-swap-v1`；对此非相邻例子它应返回 UNKNOWN。不要通过修改规则、伪造组件哈希或手工改数据库来让它接受新移动。

## 4. 本次源码究竟改变哪些地方？

新增有限非相邻候选族标记为 `app-total-call-order-move-v1`，预算至少 3（保留原图和两种端点移动），仍生成原稳定 `standard_statement_move_v1` 请求。**它尚未集成当前原普通 CLI，不能把该族添加到刚才的请求然后宣称真正可运行。** 此处不发布独立测试适配器、正式安装清单或用户工作区。以上普通诊断路线与新候选源码的验证是两件事。本页从公开六模块例子生成九份新源码及独立结果规则，已离线逐字节核对与实际验证的新仓库文件完全一致。

本目录只公开两份由 Bind 项目修改的语义源码，按相对实际工具根目录的路径保存，公开前驱 Git `9ad9bc5484e11c3e589783811a57af0fc42d0957`：

- [ordinary_locked_call_swap.py 原源码](../bind-v165-locked-order-and-read/current-v165-source-overlay/ordinary_locked_call_swap.py)，原 SHA-256 `6c57e602d600f5cd80514f06aab683f6c8d455943aa83ee9efbe8bb32a9f1098`，本次 `675f7ccc66b775ab10f5de157197987d6d6b26b6428d4a1b73710fb4e11df0fa`。
- [standard_locked_call_flow_reference.py 原源码](../bind-v165-locked-order-and-read/current-v165-source-overlay/standard_locked_call_flow_reference.py)，原 SHA-256 `816d2cc5578310aa5ee81d4ea0e105283b9072fbd0407805f497180a0a7bab1e`，本次 `8ab897f6fea2419e8f3195143b9a9077047d621a116a009a706cc683792398bb`。
- 复用的精确原 [standard_graph_move.py](../bind-public-cli-release-v122-next/standard_graph_move.py) SHA-256 `78dee46c59695f84357e0f16b302e08522b10c11cd0fd780e2adc92da300c433`，以及 [standard_signature_lifecycle.py](../bind-public-cli-release-v122-next/standard_signature_lifecycle.py) SHA-256 `5052a1b241ab12e7d79e1f3c8acd749f17c0dd2cc264cd88a33bbbf4e64fb5c2`。这些未修改的文件与实际原 V169 完全相同。
- 原 [普通图入口](../bind-v165-locked-order-and-read/current-v165-source-overlay/ordinary_graph_operator.py) 和 [锁定流程入口](../bind-v165-locked-order-and-read/current-v165-source-overlay/standard_locked_workflow_goal_review.py)，以及原锁定 Workspace、Gate、引擎均未改变业务语义。依赖链静态完整校验需要另外 53 份组件的哈希绑定更新，新正式工具尚未完成一体化构建、封存和独立复验；公开的现有本机源码学习工具也不是这一候选的完整正式构建闭包。

正式集成之后，候选仍必须通过原正常 `project preview`、原 Gate 和独立确认才能提交。在此之前，现有普通 CLI 对它明确拒绝就是正确行为，不允许提供绕过正规工具的替代入口。

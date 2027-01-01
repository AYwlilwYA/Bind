# Bind 实例：库存数算对了，为什么仍然漏了审计？

这是给普通程序员和 AI 的五模块练习。它以程序图为主体：先用简短文本建立图，明确写出两类独立要求，再查询真实稳定身份和提出一处修改。**不需要把整个程序图变成 JSON 文本来重写。**

练习使用 Bind 0.1 语义和已验证的 V164 正式 Linux x86-64 工具（不是 GitHub 源码学习版，不是任意工程的自动修复）。如果你只有 GitHub 源码，可以先从[公开源码入门](../bind-v158-public-source-learning/README.zh-CN.md)学习基本图操作；下面的已安装 V164 因果诊断入口必须在真正支持它的工具上执行。

## 1. 你要程序做什么？

小商店的处理流程分为五个模块：

| 模块 | 做什么 |
| --- | --- |
| catalog | 建库存索引，按商品查库存 |
| orders | 确认订单不存在重复商品 |
| audit | 执行纯函数形式的示范审核（不是写日志或外部安全服务） |
| reservation | 核对库存与版本，整批更新 |
| app | 把上面的功能连接起来 |

库存与订单使用原公开 Data.Index@1 和 MapPatch@1 库，不重新发明一套专用实现。

有一处特意留下的教学错误：

~~~bind
audit_code = audit_level
if audit_level >= 2:
    audit_code = audit_order(audit_level)
~~~

audit_level=1 时程序没有调用 audit_order，audit_level=2 时调用一次。但两种情况最后的出库数量可能完全一样。只判断结果，无法发现漏掉审核。

因此，我们独立写了两种要求，**不能用代码运行结果倒推要求**：

- `rules.bind`：13 条独立输入/输出规则，包括正常出库、重复商品、不足库存、版本冲突，以及 256 条库存/64 条变更等合成案例。只有满足这些规则，初始程序才可能建立。
- `independent-flow-intent.json`：两个明确上下文（审核等级 1 和 2），都要求原库存加载、订单验证、审核、预留各实际调用一次，并按以下先后执行：

~~~text
加载库存 ──返回──▶ 订单验证 ──返回──▶ 审核 ──返回──▶ 预留库存
~~~

这份流程要求与返回值规则是两份独立材料。初始运行可能通过第一份，但不符合第二份。以下只是独立的合成流程参考与候选诊断，不把它变成获准的新生产目标。

## 2. 建立你自己的新图

首先在**真正已取得的 V164 工具包根目录**打开 Linux Bash 终端。Bash 自带 bind 是键盘绑定命令，不是 Bind 编译器，因此后面始终使用绝对路径 "$BIND"。

~~~bash
type -a bind || true
set -eu
export PYTHONDONTWRITEBYTECODE=1
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v164-next/bind"
test -x "$BIND"
python3 -I -S -B "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
~~~

以上核验应成功，doctor 必须显示你实际取得的 V164。不要修改核验器或把源码预览当成正式安装。

用文件管理器找到本教程的 examples/warehouse 公开示例目录，记为 EXAMPLE（将下面路径替换为它的真实绝对路径），复制这八份独立教学输入到**自己新建的**工程。不要复制别人已有的项目数据库、Pin、policy 或审核文件。

~~~bash
export EXAMPLE="/真实路径/Bind/v24/bind-v164-locked-flow-repair/examples/warehouse"
mkdir "$HOME/bind-audit-example"
cd "$HOME/bind-audit-example"
cp -- "$EXAMPLE"/{modules,catalog,orders,reservation,app,audit,rules}.bind .
cp -- "$EXAMPLE/independent-flow-intent.json" .
"$BIND" project plan --text-source modules.bind --rules-text rules.bind \
  --text-package App.Warehouse --review review.json > plan-result.json
~~~

这一步从真实安装目录解析两个公开库、形成原精确依赖锁，生成候选图和待审核规则。还没有获准接受的图，不要把 plan 当成成功执行。

新手不需要读完整的工具内部 JSON。下面命令核对原审核文件、显示实际入口和模块目录以及所有独立规则（小规则完整显示，大规则显示准确 ID 供单独阅读），不批准项目。

~~~bash
python3 - <<'PY'
import json, hashlib
p=json.load(open("plan-result.json"))
raw=open("review.json","rb").read()
if not p["ok"] or hashlib.sha256(raw).hexdigest()!=p["review_sha256"]:
    raise SystemExit("原审核文件与返回令牌不符，停止")
r=json.loads(raw)
if any(r.get(k) is not False for k in ("approval_granted","business_accepted","workspace_created")):
    raise SystemExit("不是原未接受审核，停止")
policy=r["policy"]
canonical=lambda v:json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
if hashlib.sha256(canonical(policy)).hexdigest()!=r["policy_sha256"]:
    raise SystemExit("原独立规则指纹不符")
print("入口:",r["entry"],"模块:",r["module_mapping"])
for c in policy["cases"]:
    if len(canonical(c))<=1024:
        print(json.dumps(c,ensure_ascii=False))
    else:
        print("须完整查看的大规则:",c["id"],len(canonical(c)),"字节")
PY
~~~

把上一条输出中所有大规则逐一完整查看，两个中等规模规则与 11 条小/普通规则都需要理解。例如：

~~~bash
python3 - warehouse_multi_line warehouse_last_missing <<'PY'
import json,sys,hashlib
raw=open("review.json","rb").read();p=json.load(open("plan-result.json"))
if hashlib.sha256(raw).hexdigest()!=p["review_sha256"]:
    raise SystemExit("审核已改变")
cs=json.loads(raw)["policy"]["cases"]
for name in sys.argv[1:]:
    hit=[c for c in cs if c["id"]==name]
    if len(hit)!=1:raise SystemExit("没有找到唯一实际规则:"+name)
    print(json.dumps(hit[0],ensure_ascii=False,indent=2))
PY
~~~

人（或明确代表人所授权的 AI）必须真正独立认可输入和期待结果，包括错误后不可部分更新。不能只看测试名字和数量就接受。

只有确认这些都是自己这份合成练习的真实预期时，才检查 plan-result.json 中的原 start_command，复制它的完整参数执行。它使用原审核令牌，不能用其他项目或历史令牌：

~~~bash
python3 - <<'PY'
import json,hashlib
p=json.load(open("plan-result.json"))
if not p["ok"] or hashlib.sha256(open("review.json","rb").read()).hexdigest()!=p["review_sha256"]:
    raise SystemExit("审核改变，停止")
print(p["start_command"])
PY
~~~

原命令应与如下结构一致（令牌必须是你本机刚取得的真实实际值）。首词若为真实绝对 BIND 路径则原样使用；若为裸 bind 仅替换首词。不要通过 eval 自动执行。

~~~text
"$BIND" project start --review review.json --accept-reviewed-rules --review-sha256 实际审核令牌
~~~

原 Gate 通过后，自动建立当前 workspace.json、program.sqlite 和 pin.json。此时文本草案只是历史输入：后续权威是图，不是你刚复制的文本文件。别向已接受目录里手写或修改数据库、Pin、policy。

## 3. 从真实程序图查询调用，不去逐行猜代码

下面只是读实际当前图，不运行程序，也不批准流程要求。新建一个证据目录来存放工具返回的原完整证据：

~~~bash
mkdir "$HOME/bind-audit-evidence"
export E="$HOME/bind-audit-evidence"
printf '%s\n' '{"schema":"bind.standard-locked-call-flow-reference-v1","cases":[]}' > static.request.json
STATIC_SHA=$(sha256sum static.request.json | cut -d ' ' -f 1)
"$BIND" standard-locked-workflow-goal-review \
  --workspace workspace.json --pin pin.json \
  --request static.request.json --request-sha256 "$STATIC_SHA" \
  --trace-limit 16384 --output "$E/static" > static-result.json
~~~

空 cases 表示只查询静态调用目录，不执行。它返回实际 Caller/DefID、Callee/DefID、调用节点的稳定 NodeID、节点指纹、函数所属模块等。没有 approved target 或真实用户的授权。

回到独立流程要求：在两个明确案例中，审核都需要执行一次，并且在订单验证结束后、预留开始前。我们应该把这个独立要求连接到**刚刚查出来的真实调用节点**，而不是猜节点号或改源文件。

本例附带一个小型请求生成器，读取这个真实静态目录及完全独立的 intent，自动产生原工具接受的结构请求。它不读取实际程序运行结果，不连接数据库，不审批、不执行、不提交。它只针对这个固定教学练习（不能拿它为任意业务自动产生意图）。

~~~bash
python3 -I -S -B "$EXAMPLE/prepare_flow_request.py" \
  --catalog "$E/static/call-flow-reference.json" \
  --pin pin.json --intent independent-flow-intent.json \
  --output proposal.request.json
~~~

它显示选出的实际调用 NodeID 和 fingerprint，并核对了两条独立要求。原目标里的数字是独立意图：每个调用恰好 1 次。不是因为某个实现恰好执行了一次才要求它执行一次。

## 4. 让工具找出问题和一个候选，不提交

保持同一个已接受的 pin.json，运行：

~~~bash
PROPOSAL_SHA=$(sha256sum proposal.request.json | cut -d ' ' -f 1)
"$BIND" standard-locked-workflow-goal-review \
  --workspace workspace.json --pin pin.json \
  --request proposal.request.json --request-sha256 "$PROPOSAL_SHA" \
  --trace-limit 16384 --output "$E/proposal" > proposal-result.json
~~~

该请求明确指定一个受限的修复范围：根入口直接 i64 形参的 >= 守卫、某个需要但缺失的真实调用、至多 2 个候选。不是让工具任意修改业务。

为了看清结果，不必把完整运行轨迹喂给 AI：

~~~bash
python3 - <<'PY'
import json
r=json.load(open("proposal-result.json"))
if not r.get("ok") or r.get("approval_granted") or r.get("database_write") or r.get("publication")!="NOT_PUBLISHED":
    raise SystemExit("未确认这个只是未发布候选，停止")
for c in r["actual_cases"]:
    print("案例",c.get("case_id"),"状态",c["status"],"真实 Source/IR 一致",c.get("actual_source_ir_agreement"))
    for x in c["occurrence_reference"]:
        if x["status"]!="MATCH":print("  实际调用不符",x)
fix=r["repair"]
print("候选状态:",fix["status"])
print("有限候选:",fix.get("candidates"))
p=fix.get("proposal")
if p is not None:
    print("修改提案:",p["request"])
    print("原始规则执行数量:",p["original_gate_case_count"])
    print("候选权限:",p["candidate_authority"],"发布:",p["publication"])
PY
~~~

真实 V164 的这个合成例子已经观察到：

- 初始等级 1、2 的库存输出都与独立结果规则一致。
- 等级 1 缺少审核调用（需要一次，实际零次），所以对应顺序关系没有足够端点，不能声明整条路径 MATCH；等级 2 的审核和顺序实际 MATCH。
- 在两种明确候选 1/2 中，阈值 1 是唯一满足这两个独立流程参考的有限候选；原 13 个独立 Gate 案例重新执行通过。两条候选实际流程的 Source 与独立 checked IR 轨迹一致，所有指定调用和排序关系实际匹配。
- 候选是将已定位的稳定守卫常量从 2 改为 1（类似这次实际找到的 N68，但你应使用自己真实返回的 ID），不是替换整个 app.bind，也不修改其他模块。状态为 UNIQUE_DETACHED_LOCKED_FLOW_GUARD_REPAIR；原图和原 Pin 未变，候选明确 NOT_APPROVED_NOT_ACCEPTED / NOT_PUBLISHED。

如果返回 UNKNOWN，请认真看缺少的证据、预算或不支持范围。UNKNOWN 不是已经修好的意思；原工具不会自动替你猜意图。

**本教程到这一步结束。不要执行 commit。** 保留 proposal-result.json、证据目录和现有 pin.json。候选提出、原规则再次测试和实际流程比较，并不等同于人批准新的过程目标或正式接受修改。将来如果真的要接受，应该单独明确批准目标与修改、从原当前图重新验证，并使用正常预览与提交入口；旧候选不能跨当前版本重用。

这条路线不承诺任意业务合规、任意流程修复或一般程序证明。它证明了在这个受限但实际的五模块示例里，即使结果完全一样，独立过程目标仍能发现真实漏调用，并产生一个尚未批准的局部图修改候选。

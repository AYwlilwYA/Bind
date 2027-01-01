# Bind V165：结果一样，执行顺序却错了

这是一个能用正式 V165 工具包实际复现的六模块合成库存项目。你会看到 Bind 通过独立的业务流程规则找出错误调用顺序，并提出一个局部图修改候选。不是让 AI 重写文本文件。它不会自动批准或提交修复。

## 问题是什么？

这个程序的库存检查和权限检查都会影响最后返回的业务结果，但原本先执行权限检查：

```text
现有图：权限检查 ──> 库存检查 ──> 业务处理
目标图：库存检查 ──> 权限检查 ──> 业务处理
```

两次检查都没有副作用、不会失败退出，输入也相互独立，所以只改变顺序时结果可能保持完全相同。这里的流程顺序由独立的 `independent-flow-intent.json` 明确规定，而不是从现有程序的执行结果推测出来。

V164 的例子是缺少一个应执行的审计调用；这个 V165 例子是两个已经存在的调用次序错误。两者不同，这次不新增调用，不生成新节点，而是移动既有语句，保留节点身份。

## 1. 准备一个新项目

需要正式安装且可运行的 V165 Linux x86-64 工具包。仅有当前公开学习源码，不等于具备正式工作区流程功能。Bash 本身有个 `bind` 内置命令，因此不要裸写 bind：

```bash
type -a bind
KIT="/实际正式安装目录"
BIND="$KIT/bind-public-cli-release-v165-next/bind"
test -x "$BIND"
python3 -I -S -B "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
```

先把本教程旁边的 `examples/warehouse` 目录复制到新的可写目录，以下操作在复制后的目录中执行。保留 `modules.bind`、`catalog.bind`、`orders.bind`、`reservation.bind`、`app.bind`、`stock_policy.bind`、`access_policy.bind`、`rules.bind`、`independent-flow-intent.json` 和 `make_request.py`。

这是第一次建图时使用的六模块文本草案；后续通过稳定节点 ID 编辑已接受的图。业务结果规则在 `rules.bind`；三个独立流程情境在 `independent-flow-intent.json`。先阅读它们。中等规模规则含 256 行库存与 64 次更新，因此不要把整张程序图塞进 AI 上下文。

```bash
"$BIND" project plan --text-source modules.bind --rules-text rules.bind \
  --review review.json --text-package App.Warehouse > plan.json
python3 - <<'PY'
import json
p=json.load(open("plan.json"))
assert p["ok"] and not p["approval_granted"]
print("Review SHA256:",p["review_sha256"])
PY
```

阅读你刚生成的 review.json 和两份独立规则。只有确认愿意接受这 14 条业务结果规则来创建**这个示例的新项目**，才执行：

```bash
REVIEW_SHA="$(python3 -c 'import json; print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project start --review review.json --accept-reviewed-rules \
  --review-sha256 "$REVIEW_SHA" > start.json
```

该步骤应创建新的 accepted r1 和对应 `pin.json`。这仅接受原始示例程序的结果规则，不等于批准目标流程或未来修复。出错先停止，保留日志，重新从新目录开始，不改哈希，不覆盖旧工作区。

## 2. 查实际图中已有调用的身份

先进行不执行程序、不修改数据库的静态查询：

```bash
printf '%s' '{"schema":"bind.standard-locked-call-flow-reference-v1","cases":[]}' > static.request.json
STATIC_SHA="$(sha256sum static.request.json | cut -d' ' -f1)"
"$BIND" standard-locked-workflow-goal-review \
  --workspace workspace.json --pin pin.json \
  --request static.request.json --request-sha256 "$STATIC_SHA" \
  --trace-limit 16384 --output static-report > static.stdout.json
```

应看到 `STATIC_CATALOG_ONLY`。报告包含当前 Pin、调用者、被调用函数，以及实际稳定节点身份和哈希。不要复制别人项目里的 Nxx；每个新建工作区都应该从自己的报告查询。

```bash
python3 -B make_request.py \
  --static static-report/call-flow-reference.json \
  --pin pin.json --intent independent-flow-intent.json \
  --output order.request.json
```

辅助脚本只读取你刚取得的本地静态目录、当前 Pin 和独立流程意图，匹配 `check_stock`、`check_permission` 的真实稳定调用节点，形成三个独立情境的出现次数和先后顺序请求。不读程序数据库，不运行程序，不修改图，不授权。它针对本固定合成示例，不自动推导你其他业务的真实规则。

## 3. 生成一个修复候选，不提交

```bash
REQUEST_SHA="$(sha256sum order.request.json | cut -d' ' -f1)"
"$BIND" standard-locked-workflow-goal-review \
  --workspace workspace.json --pin pin.json \
  --request order.request.json --request-sha256 "$REQUEST_SHA" \
  --trace-limit 16384 --output order-report > order.stdout.json
python3 - <<'PY'
import json
r=json.load(open("order-report/call-flow-reference.json"))
print("Original:",r["status"])
for c in r["actual_cases"]:
    print(c["case_id"],c["status"])
print("Repair:",r["repair"]["status"])
p=r["repair"].get("proposal")
if p:
    print("Candidate operation:",p["request"]["op"])
    print("Original gate cases:",p["original_gate_case_count"])
    print("Authority:",p["candidate_authority"])
PY
```

实测的原始版本三个指定情境均为 `CONFLICT`，虽然业务结果吻合。候选状态为 `UNIQUE_DETACHED_LOCKED_FLOW_ORDER_REPAIR`，操作 `standard_statement_move_v1`，三个修复后的情境均为 MATCH，并重新执行原来的全部 14 条独立业务结果规则。原有稳定节点身份不变；本次真实程序 627 个节点身份全部保留，6 条路径发生移动。

报告的 `original-preview.json`、`full-original-gate.json`、三个候选情境的 `observation.json` 位于 `order-report/repair/candidate/`，可查看细节。候选明确 `NOT_APPROVED_NOT_ACCEPTED`，原图 Pin 未推进。本示例到此结束，不包含提交命令。

## 4. 适用范围

V165 此修复族只处理同一 APP 直接父块中的两个相邻、安全可移动、无相互依赖且总能正常结束的调用；对非相邻调用、候选预算不足、可能失败的调用、相互依赖或过期节点身份必须停止或拒绝。不是全自动修复任意程序，也没有证明所有可能输入的功能或耗油等价。不要通过改规则、跳过原始 Gate 或手工覆盖程序数据库来获得成功。

这里最重要的是：独立流程约束和程序图结合起来，才能发现传统结果测试不一定能发现的错误；修改的仍是原有程序图中的既有节点，而不是整段生成的新代码。

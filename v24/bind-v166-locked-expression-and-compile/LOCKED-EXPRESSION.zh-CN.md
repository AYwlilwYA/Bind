# Bind V166：在使用真实库的九模块工程中改一处图

这次不是特制自动修复命令，而是普通图结构编辑：**把一处重复计算改为已有应用函数的调用**。原有两个标准库和其余模块不必重写。示例在正式 V166 Linux x86-64 工具包的真实合成项目中通过；公开源码学习版不自动具备这个正式工作区能力。

## 1. 要修改的是什么？

假设订单预订模块有一处扣减：

```text
当前图：原库存 qty0 ──┐
                     ├── 减法节点 ──> new_qty
申请量 units0 ───────┘

目标图：原库存 qty0 ──> [数学模块 remaining 的 quantity2 端口] ──┐
       申请量 units0 ─> [requested2 端口] ──────────────────────┴──> new_qty
```

`maths.bind` 已经定义 `remaining(quantity2, requested2)`，原应用另一个容量检查也在复用它。现在让预订模块也复用同一个函数，避免两处业务公式以后分别变化。程序图中原表达式根保留身份，内部节点按本次真实变更退休和新增。

九个模块包含目录、订单、预订、应用入口、数学、校验、权限、版本和错误；依赖 Data.Index 与 MapPatch 两个实际库。独立 `rules.bind` 已规定 14 条结果规则，包括权限拒绝、配额、重复、缺键、冲突、库存不足和 256 行库存/64 行订单。我们不能为了重构而修改原规则。

## 2. 新建你自己的演示图

Bash 自带一个名为 `bind` 的内置命令，它不是 Bind 编译器。设置正式工具绝对入口，不使用裸 bind：

```bash
set -eu
type -a bind
BIND="/实际V166安装目录/bind-public-cli-release-v166-next/bind"
test -x "$BIND"
```

将本示例的 11 个 `.bind`（含 modules、rules）、独立 `independent-flow-intent.json` 和 `make_request.py` 复制到一个新的可写目录，在该目录执行。不要复制别人的数据库、Pin、已接受规则或工作区；这些应由你的工具在本地新建。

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

阅读本地生成的 `review.json` 和独立规则，只有你本人同意这 14 条固定合成结果规则用于新建你自己的演示图，才执行：

```bash
REVIEW_SHA="$(python3 -c 'import json; print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project start --review review.json --accept-reviewed-rules \
  --review-sha256 "$REVIEW_SHA" > start.json
```

`pin.json` 是当前已接受的 r1 版本身份。首次建图使用文字草案；从现在开始不编辑原始 .bind 文本来假装更新程序图。不要直接改数据库。出错先停止并保留输出，不覆盖工程。

## 3. 按独立流程规则观察原图

这一份独立规则明确要求：先完成角色检查，再完成配额检查、目录、订单、预订；被明确拒绝的情境不应进入后续调用。JSON 对象的字段顺序不是流程规则，本示例的独立既定要求是这个明确业务顺序。

```bash
printf '%s' '{"schema":"bind.standard-locked-call-flow-reference-v1","cases":[]}' > static.request.json
STATIC_SHA="$(sha256sum static.request.json | cut -d' ' -f1)"
"$BIND" standard-locked-workflow-goal-review \
  --workspace workspace.json --pin pin.json --request static.request.json \
  --request-sha256 "$STATIC_SHA" --trace-limit 16384 --output baseline-static > baseline-static.stdout.json
python3 -B make_request.py flow --static baseline-static/call-flow-reference.json \
  --pin pin.json --intent independent-flow-intent.json --output flow.request.json
FLOW_SHA="$(sha256sum flow.request.json | cut -d' ' -f1)"
"$BIND" standard-locked-workflow-goal-review \
  --workspace workspace.json --pin pin.json --request flow.request.json \
  --request-sha256 "$FLOW_SHA" --trace-limit 16384 --output baseline-flow > baseline-flow.stdout.json
```

报告应显示三个独立情境 MATCH。它观察当前真实程序流程，不是从实现反推规则，不授予修改权。

## 4. 找到原图中的节点，连接现有函数

```bash
python3 -B make_request.py edit --bind "$BIND" \
  --workspace workspace.json --pin pin.json --output edit.request.json
cat edit.request.json
```

这个小辅助脚本用普通只读 query API：

1. 检查当前真正支持的 `standard_replace_expression_v1` 能力。
2. 在实际 `App.Warehouse@1::reserve` 中按局部结构查找唯一的 `sub(qty0,units0)`，不猜 Nxx，不读取整张图。
3. 调用 `standard-development-options` 检查根由应用所有、有明确的闭合 i64 结果类型，得到此根的当前哈希及请求模板。
4. 查询已有函数 `App.Warehouse@1::remaining` 真实当前的两个稳定 PortID，生成调用并把原来的两个输入接上。

请求通过标准 `standard_replace_expression_v1` 进行普通表达式替换。它保留原表达式根身份；不是新增核心指令，也不允许改动锁定依赖的程序本体。辅助脚本只生成请求，不批准、不预览、不提交。

```bash
"$BIND" project preview --pin pin.json --request-file edit.request.json > preview.json
python3 - <<'PY'
import json
p=json.load(open("preview.json"))["preview"]
c=p["change"]
print("Root",c["node_id"],"type",c["checked_root_result_type"])
print("Stable root preserved:",c["preserved_node_identity"])
print("Retired/new descendants:",c["retired_node_ids"],c["allocated_node_ids"])
print("Runtime cases:",p["runtime_cases"])
PY
```

**默认到这里结束。** 已经看到结构编辑候选，但预览只检查候选结构与闭合根类型，这不等于原独立规则实际运行，更不是总正常结束或任意输入等价证明。真实测试原根保持同一稳定身份，两个原子节点退休、两个新子节点分配，其余源关系不变。

## 5. 可选：只在自己的新建合成项目上明确确认后提交

若你已经阅读 edit.request.json、完整 preview.json 和原规则，确认要对这个本人新建的合成例子进行明确重构，才手动执行以下命令；不适用于未经确认的真实业务、其他工作区或外部效果。

```bash
TOKEN="$(python3 -c 'import json; print(json.load(open("preview.json"))["preview"]["preview_token"])')"
"$BIND" project commit --pin pin.json --request-file edit.request.json \
  --preview-token "$TOKEN" --next-pin pin2.json > commit.json
python3 - <<'PY'
import json
r=json.load(open("commit.json"))
assert r["ok"] and r["program"]==json.load(open("pin2.json"))
assert r["program"]["revision"]==2
print("New revision:",r["program"]["revision"],"original rule cases:",len(r["gate"]["cases"]))
PY
```

提交时真正运行原始 14 条规则；任一不符将拒绝，所以不能伪造下一 Pin。成功后以真实新 `pin2.json` 为准，再观察未变的独立流程：

```bash
"$BIND" standard-locked-workflow-goal-review \
  --workspace workspace.json --pin pin2.json --request flow.request.json \
  --request-sha256 "$FLOW_SHA" --trace-limit 16384 --output successor-flow > successor-flow.stdout.json
```

实际原测试和新版本 14 条独立规则全部通过，三个独立流程结果均 MATCH，库锁、端口身份和不相关节点保持；已退休节点及旧 Pin 拒绝。这里成功仅限这个固定合成业务及实际覆盖输入，不是授权真实业务。

## 适用范围

支持普通锁定工作区中应用所有、具有已验证闭合结果类型的有限表达式结构替换，保留原锁与原 Gate。锁定库自身只读，错误端口、未知目标、错误类型、Any/不能确认的根、引入外部包调用、状态/宿主/动态闭包等受限构造和过期信息都会拒绝。类型正确但业务错误的候选也不能通过原 Gate。不是任意结构、任意跨语言替换或完全证明所有后代类型/控制/输入等价。

这才是 Bind 的日常维护方向：程序图作为真正主体，标准库继续原样复用，改一个节点就检查真实独立规则，经过明确确认才更新。

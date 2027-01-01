# Bind 图编辑进阶：从一个比较节点改为函数调用

> 此例已在完整公开 V168 Git 全新构建的本机核心和两个明确版本的纯标准库组合中实际运行；此前真实 V167 本机核心复用路线也通过。31 个命令包含两次独立 Gate7（初始与正确提交）和 7 次提交后运行；错误业务候选被拒绝。没有正式安装身份、原生执行或主机权限。

## 1. 新建练习

先按 [V168 公开源码入口](README.zh-CN.md) 完成投影，再使用以下命令；BIND 必须是实际已支持 V168 新能力的可执行文件绝对路径，ATT 是你本人构建的 attestation.json，LIB 是包含真实 Bind.Data.Index@1 与 Bind.Data.MapPatch@1 的纯库目录。不要使用 Bash 自带的 bind 命令。TOOLS 指向本教程目录，ROOT 是普通可写目录。

```bash
set -eu
test -x "$BIND"
D="$ROOT/Bind-expression-practice"
mkdir "$D"
cp "$TOOLS/examples/expression/"{app,batch,guards,index,patch,modules,rules}.bind "$D/"
cp "$TOOLS/examples/expression/"{update,duplicate,late_missing,conflict,negative,empty,medium_256_64}.args.json "$D/"
cd "$D"
cat batch.bind guards.bind
less rules.bind
```

按 q 退出 less。原函数判断负批号：

```text
def invalid_batch(batch_id: i64) -> bool:
    return batch_id < 0
```

第五模块 guards 定义两个可供调用的函数：

```text
def below(value0: i64, threshold0: i64) -> bool:
    return value0 < threshold0
def at_least(value1: i64, threshold1: i64) -> bool:
    return value1 >= threshold1
```

我们的目标是把原比较换为同义的 `below(batch_id, 0)`，不是调换条件。初始独立规则有更新/删除/插入、重复、后段缺失、冲突、负批号、空库存、256 条库存/64 次改动。

```bash
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
"$BIND" project source-local plan --module-manifest modules.bind \
  --rules-text rules.bind --library-dir "$LIB" --attestation "$ATT" \
  --attestation-sha256 "$ASHA" --review review.json --directory "$D/project" > plan.json
python3 - <<'PY'
import json,hashlib
p=json.load(open("plan.json"))
assert p["ok"] and not p["approval_granted"] and not p["workspace_created"]
assert hashlib.sha256(open("review.json","rb").read()).hexdigest()==p["review_sha256"]
print(p["module_mapping"],p["complete_lock"])
print(p["independent_rules_readable"])
PY
```

阅读实际规则、理解预期结果并明确同意固定练习后，才执行：

```bash
H="$(python3 -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project source-local start --module-review --review review.json \
  --review-sha256 "$H" --accept-reviewed-rules --directory "$D/project" > start.json
LOC="$D/project/locator.json"
PIN="$D/project/pin.json"
```

现在图已经建立，文本草案不是权威程序。不要修改数据库或重写整个模块。

## 2. 查找语义结构、稳定节点和端口

`standard-find-expression` 按函数和具体结构查找，不用人工搜索整张 JSON 或手写数组下标。它只返回只读匹配，不代表允许改。先查询当前能力：

```bash
query() {
  "$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file "$1" > "$2"
}
printf '%s\n' '{"relation":"standard-development-capabilities"}' > caps.request.json
query caps.request.json caps.json
python3 - <<'PY'
import json
q=json.load(open("caps.json"))
assert q["ok"] and any(x["operation"]=="standard_replace_expression_v1" for x in q["operations"])
print(q["limitations"])
PY
printf '%s\n' '{"relation":"standard-find-expression","definition_id":"App.Local@1::invalid_batch","match":{"op":"prim","name":"lt"}}' > find.request.json
query find.request.json find.json
python3 - <<'PY'
import json
q=json.load(open("find.json"))
assert q["ok"] and q["total_matches"]==1 and q["next_cursor"] is None and q["app_owned"]
[n]=q["matches"]
print(n)
with open("options.request.json","x") as f:
    json.dump({"relation":"standard-development-options","node_id":n["node_id"]},f)
PY
query options.request.json options.json
printf '%s\n' '{"relation":"standard-ports","definition_id":"App.Local@1::below"}' > ports-below.request.json
printf '%s\n' '{"relation":"standard-ports","definition_id":"App.Local@1::at_least"}' > ports-at_least.request.json
query ports-below.request.json ports-below.json
query ports-at_least.request.json ports-at-least.json
```

如果查不到唯一匹配，或查询不给 `replace_expression` 能力，就停止并重新理解图。本例实际找到 N27，但不在提案中写死此 ID。两个目标函数输入各有独立 PortID；不能按参数位置猜测。原比较的引用也有自己的来源端口 ID。

```bash
python3 - <<'PY'
import json
def read(name): return json.load(open(name))
f=read("find.json")
o=read("options.json")
[n]=f["matches"]
assert o["node_id"]==n["node_id"] and o["node_sha"]==n["node_sha"]
assert o["source_result_type"]=="bool" and o["app_owned"] and o["program"]==f["program"]
assert n["value"]["name"]=="lt" and n["value"]["op"]=="prim"
ref,zero=n["value"]["args"]
assert ref["op"]=="ref" and zero=={"op":"const","value":0}
for name,value_name,threshold_name,target in [
    ("replace-root","value0","threshold0","below"),
    ("wrong-business","value1","threshold1","at_least")]:
    q=read("ports-"+target+".json")
    assert q["ok"] and q["program"]==f["program"]
    ports={p["name"]:p for p in q["ports"]}
    assert ports[value_name]["type"]==ports[threshold_name]["type"]=="i64"
    edit=dict(o["replace_expression"]["request_template"])
    edit["value"]={"op":"call","target":"App.Local@1::"+target,
                   "args":[{"port_id":ports[value_name]["port_identity"],"value":ref},
                           {"port_id":ports[threshold_name]["port_identity"],"value":zero}]}
    with open(name+".edit.json","x") as out:json.dump(edit,out)
print("Two local edit proposals written; graph unchanged.")
PY
```

提案只带当前 NodeID、旧节点哈希、原有类型化表达式的替换值。来源端口引用仍属于原函数；调用目的参数使用目标函数的真实 PortID。所有引用均来自当前图查询。

## 3. 类型正确不等于业务正确

下面只为**固定合成练习**展示失败路径，绝不用于生产工程，也不修改规则。先尝试错误的 `at_least(batch_id,0)`。预览能通过静态检查，因为返回的同样是 bool；真正提交时，包含七条原规则的 Gate 在 update 首个不符时拒绝它。

```bash
preview() {
  "$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" --request-file "$1" > "$2"
}
token() {
  python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["preview"]["preview_token"])' "$1"
}
preview wrong-business.edit.json wrong-preview.json
if "$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" \
  --request-file wrong-business.edit.json --preview-token "$(token wrong-preview.json)" \
  --next-pin rejected-pin.json > rejected.json; then
    echo "STOP: unexpected success"; exit 1
fi
python3 - <<'PY'
import json, pathlib
r=json.load(open("rejected.json"))
assert not r["ok"] and r["code"]=="E_VALIDATOR"
assert not pathlib.Path("rejected-pin.json").exists()
print(r["independent_case_mismatch"])
PY
```

实际错误：原规则 update 期望 Ok、库存 apple:4/lime:8，候选却返回 InvalidBatch。失败没有产生新 Pin。不要通过删改规则让错误候选通过。

## 4. 预览正确修改并接受

```bash
preview replace-root.edit.json preview.json
python3 - <<'PY'
import json
p=json.load(open("preview.json"))["preview"]
c=p["change"]
assert p["status"]=="checked_candidate_execution_pending"
assert c["preserved_node_identity"] and c["unrelated_source_unchanged"]
assert c["checked_root_result_type"]=="bool"
print(c)
PY
```

原、新表达式根都是 bool，原独立检查器实际见证；预览并不代表所有运行/分支/等价性已经验证。原根 ID 保留，原来的比较参数子节点退休，新调用的参数子节点分配新 ID；这不是不加区别地保留所有节点。

明确同意本次同义重构后才提交：

```bash
"$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" \
  --request-file replace-root.edit.json --preview-token "$(token preview.json)" \
  --next-pin pin2.json > commit.json
python3 - <<'PY'
import json
c=json.load(open("commit.json"))
assert c["committed"] and c["program"]["revision"]==2
assert c["program"]==json.load(open("pin2.json"))
assert len(c["gate"]["cases"])==7 and all(x["actual_sha256"]==x["expected_sha256"] for x in c["gate"]["cases"])
PY
PIN="$D/pin2.json"
for CASE in update duplicate late_missing conflict negative empty medium_256_64; do
  "$BIND" project source-local run --locator "$LOC" --local-pin "$PIN" \
    --args-file "$CASE.args.json" > "$CASE.run.json"
done
python3 - <<'PY'
import json
c=json.load(open("commit.json"))
for x in c["gate"]["cases"]:
    r=json.load(open(x["id"]+".run.json"))
    assert r["program"]==c["program"] and r["core"]["value"]==x["actual"]["value"]
    print(x["id"],r["core"]["value"]["case"])
PY
```

新版本七次实际运行和原规则一致。用当前 Pin 和原根 ID 再查询 `{"relation":"node","node_id":...}`，会看到它成为指向 below 的调用；旧子节点现在返回 E_ID_RETIRED，旧 Pin 返回 E_STALE。只用你自己查询/预览返回的具体 ID，不复制别人的身份。以后 AI 查找节点、提出小图补丁、预览、运行门禁、采用新 Pin，而不是重新写项目。

本例支持范围：应用自己拥有的纯表达式，原/新根有相同可验证闭合结果类型，保留原独立检查和 Gate/CAS，不允许擅改锁定库、引入新跨包直接调用或任意动态/宿主/状态表达式；具体操作先查询能力和选项。旧指纹、类型冲突、未知函数、错误来源端口、不可证明嵌套表达式和锁定库修改均实际拒绝。并未证明所有后代类型、总停机、控制流等价或所有业务输入正确，也不是任意重构、完整影响分析或自动授权。

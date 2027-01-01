# 改函数一次，所有调用同步：Bind 图签名编辑

这不是全文搜索替换。程序已经建立后，函数和调用点都有稳定身份，**改函数签名只需要提交一个图提案**。Bind 会找到实际调用点，按照你明确提供的新增参数配方同步它们；不会替你猜业务值。

本页的实际练习：10 个模块、两份真实标准库，三处调用分别负责库存扣减、库存修订号及额度校验。V169 合并源码的本机认证核心路径已实际通过 81 个操作，三次各 16 条独立业务规则，提交后 32 次实际运行。错误但类型正确的候选被原规则拒绝。不是正式安装、原生执行、宿主权限、全输入等价或生产批准。公开 V169 Git 投影已经实际物化并复验同一签名流程；使用真实新构建的 V168 本机核心（97 个核心构建输入完全不变）。这不是单独重新编译 V169 核心或正式安装。工具选择见[当前工具](../../CURRENT-TOOLS.md)，不用阅读内部开发史。

## 获取真正的公开工具（已有工程不必重新创建）

Linux x86-64/WSL2、完整 Git 克隆、Python 3.11+、GCC/G++ 14.2。使用真实终端、编译分区至少 2 GiB 空间。已有真正编译出的 V168 本机证明时，跳过重复核心构建，只运行第二条投影命令。

```bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
ROOT="$(pwd -P)"
REPO="$ROOT/Bind-public"
if [ ! -d "$REPO/.git" ]; then
  git clone https://github.com/AYwlilwYA/Bind.git "$REPO"
else
  git -C "$REPO" pull --ff-only
fi
# 不使用源码 ZIP 或浅克隆。
V168="$ROOT/Bind-learning-v168"
V169="$ROOT/Bind-learning-v169"
python3 -I -S -B "$REPO/v24/bind-v168-public-source-learning/projector.py" \
  --checkout "$REPO" --directory "$V168" --cc /usr/bin/gcc --cxx /usr/bin/g++
python3 -I -S -B "$REPO/v24/bind-v169-local-signature-recipe/projector.py" \
  --checkout "$REPO" --directory "$V169" --materialize-only
BIND="$V169/source/bind-public-cli-release-v169-next/bind"
ATT="$V168/work/local-core/attestation.json"
LIB="$V169/work/libraries"
TOOLS="$REPO/v24/bind-v169-local-signature-recipe"
test -x "$BIND"; test -f "$ATT"
```

若你已有真实 V168 核心，将 ATT 指向该认证文件；不要自己构造证明，不把旧项目 Pin/locator 当新工程。投影从完整公开 Git 核验 512 个源码、97 个原构建输入的身份，绝非预制二进制、正式工具包或权限。当前公开图路线不承诺 V169 的另外 C 回调编译入口。

## 1. 第一次：建立自己的练习

如果已有受支持的真实工程，直接跳到第 2 节，使用它本来的 locator 和当前 Pin，不另建工程冒充修改。若只有源码，按当前工具中的本机构建学习路线获得真实本机核心证明，且使用实际明确支持 V169 签名配方的工具。BIND 必须是真实可执行绝对路径，不是 Bash 自带 bind。ATT 是自己已有真实 attestation.json，LIB 是含实际 Bind.Data.Index@1 和 Bind.Data.MapPatch@1 的库目录。ROOT 是正常可写目录，TOOLS 是本页所在的公开练习目录。

```bash
set -eu
test -x "$BIND"
test -f "$ATT"
D="$ROOT/Bind-signature-practice"
mkdir "$D"
cp "$TOOLS/examples/warehouse/"{app,arithmetic,catalog,errors,maths,modules,orders,permissions,reservation,revisions,rules,validation}.bind "$D/"
cd "$D"
cat arithmetic.bind maths.bind revisions.bind permissions.bind
less rules.bind
```
（按 q 退出 less。）原函数是：
```bind
def sum_two(a: i64, b: i64) -> i64:
    return a + b + 0
```
三个模块实际调用它。我们希望增加 a1、让它接收原 a，并用 a1 替代原函数体的 a；业务规则不变。

```bash
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
"$BIND" project source-local plan --module-manifest modules.bind \
  --rules-text rules.bind --library-dir "$LIB" --attestation "$ATT" \
  --attestation-sha256 "$ASHA" --review review.json --directory "$D/project" > plan.json

python3 - <<'PY'
import json,hashlib
p=json.load(open('plan.json'))
assert p['ok'] and not p['approval_granted'] and not p['workspace_created']
assert hashlib.sha256(open('review.json','rb').read()).hexdigest()==p['review_sha256']
print(p['module_mapping'])
print(p['complete_lock'])
print(p['independent_rules_readable'])
PY
```
阅读完整规则，理解并明确接受这份独立练习才继续。程序自己的输出不能替代真值。

```bash
H="$(python3 -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project source-local start --module-review --review review.json \
  --review-sha256 "$H" --accept-reviewed-rules --directory "$D/project" > start.json
LOC="$D/project/locator.json"
PIN="$D/project/pin.json"
```

程序现已接受。以下不再修改最初的文字文件。正式安装的编辑权限与本机源码路径不同，本页只使用实际本机 locator。

## 2. 查真实函数、端口和三个调用点

```bash
query() {
  "$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file "$1" > "$2"
}
printf '%s\n' '{"relation":"standard-development-capabilities"}' > caps.request.json
query caps.request.json caps.json
python3 - <<'PY'
import json
x=json.load(open('caps.json'))
assert x['ok'] and any(o['operation']=='standard_signature_add_recipe_v1' for o in x['operations'])
print(x['limitations'])
PY
printf '%s\n' '{"relation":"standard-definitions","max_bytes":65536}' > defs.request.json
query defs.request.json defs.json
python3 - <<'PY'
import json
def put(name,x):
    with open(name,'x') as f:json.dump(x,f)
q=json.load(open('defs.json'))
assert q['ok']
# 本练习的定义集合应全部返回。如果 next_cursor 非空，先按实际游标继续查询。
assert q['next_cursor'] is None
[f]=[v for v in q['definitions'] if v['app_owned'] and v['definition_id'].endswith('::sum_two')]
for name,rel in [('definition','standard-definition'),('ports','standard-ports'),('refs','standard-refs')]:
    put(name+'.request.json',{'relation':rel,'definition_id':f['definition_id'],'max_bytes':65536})
PY
query definition.request.json definition.json
query ports.request.json ports.json
query refs.request.json refs.json
python3 - <<'PY'
import json
d=json.load(open('definition.json'));p=json.load(open('ports.json'));r=json.load(open('refs.json'))
assert d['program']==p['program']==r['program']
assert len(r['calls'])==3 and not r['closures'] and not r['dynamic'] and not r['type_refs']
print('定义：',d['definition_id'])
for v in p['ports']:print('端口：',v['abi_name'],v['type'],v['port_identity'])
for c in r['calls']:
    print('真实调用：',c['module'],c['owner'],c['call_node_id'],c['evaluation_edges'])
PY
```

这里会返回原 a/b 的真实 PortID 和所有调用 NodeID。函数名只是当前练习里的名字，真实 ID 来自图查询。已有其它工程不要假设有三个调用，更不能照抄某次测试的 ID。查看所有实际调用并确认新增参数来源。

## 3. 从 a,b 增加 a1，并同步所有调用

原来的函数展示 sum_two(a,b)，新展示 sum_two(a,a1,b)。新增 a1 的统一配方是复制旧 a 对应实参，如果某调用原来传 a=x,b=y，新的绑定关系就是 a=x,a1=x,b=y。**展示位置与实际求值顺序不同**：新参数显示在 a 和 b 中间；原实际求值边 a,b 保持原顺序，随后才加入 a1 的常量或形式参数引用。不会重做旧复杂表达式，不会重排其他实参。

定位函数体里那个 a 引用并从实际返回的稳定身份建立请求：
```bash
python3 - <<'PY'
import json
d=json.load(open('definition.json'));p=json.load(open('ports.json'))
[a]=[x for x in p['ports'] if x['abi_name']=='a']
req={'relation':'standard-find-expression','definition_id':d['definition_id'],'match':{'op':'ref','id':a['port_identity']}}
with open('leaf.request.json','x') as f:json.dump(req,f)
PY
query leaf.request.json leaf.json
python3 - <<'PY'
import json
d=json.load(open('definition.json'));p=json.load(open('ports.json'));r=json.load(open('refs.json'));m=json.load(open('leaf.json'))
assert d['program']==p['program']==r['program']==m['program']
assert m['total_matches']==1 and m['next_cursor'] is None and m['app_owned']
[n]=m['matches'];[a]=[x for x in p['ports'] if x['abi_name']=='a']
design={'definition_id':d['definition_id'],'expected_definition_sha':d['definition_sha256'],
        'new_port':'a1','type':'i64','display_index':1,
        'body_leaf_id':n['node_id'],'old_body_leaf_sha':n['node_sha']}
recipe={'kind':'copy_argument','source_port_id':a['port_identity']}
with open('recipe.request.json','x') as f:json.dump({'relation':'standard-signature-recipe','design':design,'recipe':recipe,'max_bytes':65536},f)
PY
query recipe.request.json recipe.json
python3 - <<'PY'
import json
r=json.load(open('recipe.json'));q=json.load(open('refs.json'))
assert r['ok'] and r['program']==q['program'] and r['static_call_count']==len(q['calls'])
print('将同步调用数：',r['static_call_count'])
print('配方样例：',r['callsite_samples'])
with open('edit.json','x') as f:json.dump(r['request_template'],f)
PY
```
若只添加新参数暂不修改函数体，可以同时省略 body_leaf_id 和 old_body_leaf_sha；本练习同时把原 a 叶引用接到新 a1。另一种配方是 {"kind":"literal","value":0}，必须与新参数准确类型一致。

适用范围：当前同一应用的私有静态函数和同一应用内完整的 1..256 个调用点（可跨模块），禁止修改锁定库、入口/导出签名、动态或外部消费者。copy_argument 只接受原实参为已验证的同类型常量或调用方形式参数；旧实参是复杂计算/局部引用时拒绝，不会猜值或重复执行。

```bash
"$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" --request-file edit.json > preview.json
python3 - <<'PY'
import json
p=json.load(open('preview.json'))['preview']
assert p['status']=='checked_candidate_execution_pending' and p['runtime_cases']=='not_run_in_preview'
print(p['change'])
print('调用数：',p['recipe_static_call_count'])
print('尚未提交；先确认独立规则和提案。')
PY
```
预览不执行独立业务规则、不修改程序。你读完预览确认该练习的修改后才执行：

```bash
TOKEN="$(python3 -c 'import json;print(json.load(open("preview.json"))["preview"]["preview_token"])')"
"$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" \
  --request-file edit.json --preview-token "$TOKEN" --next-pin pin-r2.json > commit.json
python3 - <<'PY'
import json
x=json.load(open('commit.json'))
assert x['ok'] and x['committed'] and x['next_pin_written'] and x['current_head_matches']
assert x['program']==json.load(open('pin-r2.json'))
print('独立规则通过：',len(x['gate']['cases']),'；新版本：',x['program']['revision'])
PY
PIN="$D/pin-r2.json"
query ports.request.json ports-r2.json
query refs.request.json refs-r2.json
python3 - <<'PY'
import json
p=json.load(open('ports-r2.json'));r=json.load(open('refs-r2.json'));o=json.load(open('refs.json'))
assert [x['abi_name']for x in p['ports']]==['a','a1','b']
old={x['call_node_id']:x for x in o['calls']};new={x['call_node_id']:x for x in r['calls']}
assert set(old)==set(new)
for i,x in old.items():
    y=new[i]
    assert x['evaluation_edges']==y['evaluation_edges'][:-1]
    print(x['module'],i,[v['name']for v in y['evaluation_edges']])
PY
```
注意：三处调用的旧 NodeID、两旧端口与原求值边保留，每处新增一个参数节点。这里不通过修改草案源文件来同步。实际 r2 Gate16 通过才接受新 Pin。

## 4. 另一个实际配方：新增 bias，所有调用给字面量 0

r2 已有 sum_two(a,a1,b)，原函数体尾部固定 +0。现在将其显式化为 bias，所有现有调用统一给字面量0。必须用 r2 重新查询定义指纹、真实固定常量 NodeID 和原调用关系：

```bash
query definition.request.json definition-r2.json
python3 - <<'PY'
import json
d=json.load(open('definition-r2.json'))
with open('zero.request.json','x') as f:json.dump({'relation':'standard-find-expression','definition_id':d['definition_id'],'match':{'op':'const','value':0}},f)
PY
query zero.request.json zero.json
python3 - <<'PY'
import json
d=json.load(open('definition-r2.json'));q=json.load(open('zero.json'))
assert d['program']==q['program'] and q['total_matches']==1 and q['next_cursor'] is None
[n]=q['matches']
design={'definition_id':d['definition_id'],'expected_definition_sha':d['definition_sha256'],
        'new_port':'bias','type':'i64','display_index':3,
        'body_leaf_id':n['node_id'],'old_body_leaf_sha':n['node_sha']}
with open('literal.request.json','x') as f:json.dump({'relation':'standard-signature-recipe','design':design,'recipe':{'kind':'literal','value':0},'max_bytes':65536},f)
PY
query literal.request.json literal.json
python3 - <<'PY'
import json
r=json.load(open('literal.json'));q=json.load(open('refs-r2.json'))
assert r['ok'] and r['program']==q['program'] and r['static_call_count']==len(q['calls'])
with open('literal-edit.json','x') as f:json.dump(r['request_template'],f)
PY
"$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" --request-file literal-edit.json > literal-preview.json
python3 - <<'PY'
import json
p=json.load(open('literal-preview.json'))['preview']
assert p['status']=='checked_candidate_execution_pending'
print(p['change'])
PY
```
检查并明确接受该具体新提案后：
```bash
TOKEN="$(python3 -c 'import json;print(json.load(open("literal-preview.json"))["preview"]["preview_token"])')"
"$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" \
  --request-file literal-edit.json --preview-token "$TOKEN" --next-pin pin-r3.json > literal-commit.json
python3 - <<'PY'
import json
x=json.load(open('literal-commit.json'))
assert x['ok'] and x['committed'] and x['next_pin_written'] and x['current_head_matches']
assert x['program']==json.load(open('pin-r3.json'))
print('独立规则通过：',len(x['gate']['cases']))
PY
PIN="$D/pin-r3.json"
query ports.request.json ports-r3.json
query refs.request.json refs-r3.json
```

当前程序已演进到 sum_two(a,a1,b,bias)，所有三处调用用同一明确的0。原调用边没有重排；r3 的原三个实参顺序 a,b,a1 保持，新增 bias 实参最后求值。

## 5. 运行真实库存程序，理解拒绝

原练习 rules.bind 中的输入是独立的；无需读取整个图。取一个已经手写的业务例 `two_line_reservation` 的输入数据：

```bash
python3 - <<'PY'
import ast,json
for s in ast.parse(open('rules.bind').read()).body:
    if ast.literal_eval(s.value.args[0])=='two_line_reservation':
        a={k.arg:ast.literal_eval(k.value)for k in s.value.keywords}
        expected=a.pop('expected')
        print('独立预期：',expected)
        with open('input.json','x') as f:json.dump(a,f)
        break
PY
"$BIND" project source-local run --locator "$LOC" --local-pin "$PIN" --args-file input.json > run.json
python3 - <<'PY'
import json
print(json.load(open('run.json'))['core']['value'])
PY
```
正确结果中 apple 库存由8变5、修订号由10变11，tea 库存由20变15、修订号由0变1。实际验证同时试过 r1 时将 a1 配成统一100：类型检查通过、预览成功，但提交得到 E_VALIDATOR，旧 r1 未变；不得改独立规则来放行错误业务方案。旧 Pin/过期草案或 token，错误类型、复制复杂实参、修改锁定库及入口均被拒绝。对于无法确认是否提交的回执，不盲重试，先按实际恢复定位符只读确认。Gate 只证明列出的有限业务案例，不能自动推断全部输入正确。


正式 V169 已完成相邻全新安装并独立实际复验（23,022 文件）。持有正式工具包请看[当前工具说明](../../CURRENT-TOOLS.md)；本页仍为真实本机图工具路线，不能以本机证明代替正式权限。

# Bind V174：改函数一次，三个调用各自选择不同参数来源

**程序图仍是主体，不是文件搜索替换。** 新增一个函数参数时，Bind 会列出所有实际静态调用点的稳定 NodeID、指纹及各自可读的同类型形参 PortID。不同模块可以提供不同值：某处是常量，某处是该调用方自己的输入。这些来源由你指定，Bind 不会自己猜。

这次是公开源码学习路径的增量，不是新正式安装包、核心语言原语或权限。合并候选使用了实际 public V173 的精确 513 文件作为基底：真实 10 模块、两份标准库、两个版本各 16 条原独立规则、5 次后续运行；59 条实际操作均符合预期。实际还复现了旧公开 V173 的直接草案拒绝、统一复制遇到复杂参数拒绝。新候选的错误业务参数被原 Gate 拦下。公开提交 `45e5c869934c1ebff923bf63c5974f76ccad6be9` 已实际从完整 Git 克隆重新投影到独立的新目录，核验 513 文件和两份确切公共库，并用此前实际本机构建的 V168 核心（97 个构建输入不变）完整复验本页 59 个实际操作：两个版本各 16 条原独立业务规则、5 次后续保存运行及 16 次预期拒绝均通过。原旧 V173 完整草案/统一复制之前实测拒绝依然保留，实际公开重测也包含原完整直接请求的拒绝。没有新编译核心、正式安装或全部输入证明。

## 1. 工具与示例起步

按 [V173 公开学习入口](../bind-v173-unused-formal-retirement/README.zh-CN.md) 先得到真实本机开发核心证明，及独立新构造的精确 V173 source projection。V174 仍使用同一 97 个原核心构建输入。已有真实核心不必再编一次。

以下 REPO、V173、V174、ATT、ROOT 都是实际绝对路径，V174 是还不存在的新目录。下面固定为已实际公开复验的完整 Git 提交。

```bash
PUBLISHED_V174_COMMIT=45e5c869934c1ebff923bf63c5974f76ccad6be9
python3 -I -S -B "$REPO/v24/bind-v174-explicit-site-signature/projector.py" \
  --checkout "$REPO" --base-projection "$V173" \
  --overlay-commit "$PUBLISHED_V174_COMMIT" --directory "$V174"
export BIND="$V174/source/bind-public-cli-release-v169-next/bind"
test -x "$BIND"; test -f "$ATT"
```

已有工程直接从第二节开始，APP 指向真实已接受的 source-local 项目。首次练习可从已公开的 V169 仓库工程开始，只在**新建图之前**构造两个原始示例条件。已有接受的图不能靠改初始文本来更新。

```bash
set -eu
set -C
export PYTHONDONTWRITEBYTECODE=1
D="$ROOT/Bind-explicit-site-practice"
mkdir "$D"
cp "$REPO/v24/bind-v169-local-signature-recipe/examples/warehouse/"*.bind "$D/"
cd "$D"
python3 -B - <<'PY'
from pathlib import Path
def change(name,old,new):
    p=Path(name);s=p.read_text();assert s.count(old)==1
    p.write_text(s.replace(old,new,1))
change('maths.bind','sum_two(quantity2, 0 - requested2)',
       'sum_two(quantity2 + 0, 0 - requested2)')
change('revisions.bind','sum_two(rev3, 1)','sum_two(1, rev3)')
PY
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
"$BIND" project source-local plan --module-manifest modules.bind \
  --rules-text rules.bind --library-dir "$V174/work/libraries" --attestation "$ATT" \
  --attestation-sha256 "$ASHA" --review review.json --directory "$D/project" > plan.json
python3 -B - <<'PY'
import hashlib,json
p=json.load(open('plan.json'))
assert p['ok'] and not p['approval_granted'] and not p['workspace_created']
assert hashlib.sha256(open('review.json','rb').read()).hexdigest()==p['review_sha256']
print(p['independent_rules_readable'])
PY
cat rules.bind
```

阅读原独立规则，确认它们符合这份合成练习的库存业务目标，才执行显式接受。规则不来自程序跑出的结果。

```bash
H="$(python3 -B -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project source-local start --module-review --review review.json \
  --review-sha256 "$H" --accept-reviewed-rules --directory "$D/project" > start.json
export APP="$D/project"
export PIN="$APP/pin.json"
```

## 2. 用实际图关系找函数、参数、调用

原函数 `sum_two(a,b)` 的结果是 a+b+0。我们想变成 `sum_two(a,a1,b)`，用 a1 代替原函数里的 a，原业务目标保持不变。本例三个调用分别给 a1 输入：

| 模块 | 新参数明确来源 |
|---|---|
| maths | 本调用方的 quantity2 形参，而不是再次计算旧实参 quantity2+0 |
| revisions | 常量 1 |
| permissions | 本调用方的 count3 形参 |

这不是自动选择默认值。其他工程必须自己查看独立业务目标和实际来源。

```bash
test -d "$APP"; test -f "$PIN" # 使用实际当前 Pin
export DEF="App.Local@1::sum_two"
query() {
  "$BIND" project source-local query --locator "$APP/locator.json" \
    --local-pin "$PIN" --request-file "$1" > "$2"
}
python3 -B - <<'PY'
import json,os
for name,rel in [('definition','standard-definition'),('ports','standard-ports'),
                 ('refs','standard-refs')]:
    q={'relation':rel,'definition_id':os.environ['DEF'],'max_bytes':65536}
    with open(name+'.request.json','x') as f:json.dump(q,f)
PY
query definition.request.json definition.json
query ports.request.json ports.json
query refs.request.json refs.json
python3 -B - <<'PY'
import json,os
p=json.load(open('ports.json'))
assert p['ok']
[a]=[x['port_identity'] for x in p['ports']if x['abi_name']=='a']
q={'relation':'standard-find-expression','definition_id':os.environ['DEF'],
   'match':{'op':'ref','id':a}}
with open('body.request.json','x') as f:json.dump(q,f)
PY
query body.request.json body.json
python3 -B - <<'PY'
import json,os
d=json.load(open('definition.json'))
b=json.load(open('body.json'))
assert d['ok'] and b['ok'] and b['total_matches']==1 and b['next_cursor'] is None
[x]=b['matches']
q={'relation':'standard-signature-draft','max_bytes':65536,
   'design':{'definition_id':os.environ['DEF'],
             'expected_definition_sha':d['definition_sha256'],
             'new_port':'a1','type':'i64','display_index':1,
             'body_leaf_id':x['node_id'],'old_body_leaf_sha':x['node_sha']}}
with open('signature.request.json','x') as f:json.dump(q,f)
PY
query signature.request.json signature.draft.json
cat signature.draft.json
```

用户界面中的显示位置 index=1 表示 a 后面，但调用的真实计算顺序不重排。新增参数对应的新读取是在各自原参数计算之后附加的。同一个函数的其他用法没有被重新生成。

## 3. 明确指定每个调用的参数值

草案的 `binding_choices` 给出实际 callsite 与同类型 caller formal PortID；`request_template.bindings` 只有精确 call_node_id 和 old_node_sha，**没有预设 value，也不能直接提交**。本练习按上面的明确三项业务来源补上 value（不要抄一次测试中的硬编码 NodeID/PortID）。

```bash
python3 -B - <<'PY'
import json
d=json.load(open('signature.draft.json'))
assert d['ok'] and d['all_values_explicitly_required'] and d['static_call_count']==3
assert {z['module'] for z in d['binding_choices']}=={'maths','revisions','permissions'}
choices={z['call_node_id']:z for z in d['binding_choices']}
q=d['request_template']
for b in q['bindings']:
    z=choices[b['call_node_id']]
    if z['module']=='revisions':
        b['value']={'op':'const','value':1}
    else:
        name={'maths':'quantity2','permissions':'count3'}[z['module']]
        [p]=[x['port_id'] for x in z['matching_caller_formals'] if x['abi_name']==name]
        b['value']={'op':'ref','id':p}
with open('signature.edit.json','x') as f:json.dump(q,f)
PY
"$BIND" project source-local preview --locator "$APP/locator.json" \
  --local-pin "$PIN" --request-file signature.edit.json > signature.preview.json
```

查看 preview.change 中实际 affected_calls、allocated_node_ids 和新增稳定端口，确认 preview.all_binding_values_explicit、preview.surviving_eval_order_preserved。预览只检查候选，**并不代表业务规则通过，也不发生提交**。确认自己要做的变更以后再明确提交：

```bash
TOKEN="$(python3 -B -c 'import json;x=json.load(open("signature.preview.json"));assert x["ok"];print(x["preview"]["preview_token"])')"
"$BIND" project source-local commit --locator "$APP/locator.json" \
  --local-pin "$PIN" --request-file signature.edit.json \
  --preview-token "$TOKEN" --next-pin pin-next.json > signature.commit.json
```

只有成功提交并确认原独立 Gate 结果才使用 `export PIN="$(pwd -P)/pin-next.json"`。原三个调用 NodeID、原参数身份与相对求值顺序都保留；只新增新 PortID 与每处一个实参节点；原选中函数体叶 NodeID 保留，仅重新绑定到新 PortID。无需手动同步三个模块文件。

## 边界与实际证据

* 这条路径只允许同一 app 私有函数、完整 1..256 个静态调用。库定义、主入口及外部接口迁移不在这里处理。
* 每个新参数值必须是准确类型的标量字面量（i64/Bool/text/unit）或该调用方真实同类型、未被重新绑定的形参 PortID。没有默认猜测，不能传其他函数的 PortID、猜局部变量或复制复杂表达式。可选函数体替换只选明确同类型的字面量或原形参叶。
* 缺少一个调用会 E_PENDING，重复、过时指纹或 Pin 会 E_STALE，错误类型会 E_TYPE，作用域错误 E_SCOPE。保留并分别验证了这些拒绝；原 compact recipe 与 unused-formal deletion 仍可使用已有范围。
* 如果有人将 revisions 的新值 1 改成 2，预览仍可能类型正确，但实际原独立业务 Gate 在提交时 E_VALIDATOR。旧 revision 保留。实际这不是假设，而是同一合成库存工程在本机开发核心上的真实错误候选测试。
* 此处只是原独立规则的有限测试，不是全输入证明，也不是自动推断业务约束或完整 C 级语言迁移。

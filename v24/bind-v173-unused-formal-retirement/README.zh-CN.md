# Bind V173：删除不用的函数参数，不用搜索替换全部调用

这是 **公开源码学习路径的增量能力**，不是新正式安装包，也不是新的语言核心。公开提交 `4d67759e22c24405c7f4b86de4848ae1c203f72e` 已从完整公开 Git 克隆实际重投影，核对最终 513 文件与两个精确公开库，并使用此前真实本机构建的 V168 核心（97 个构建输入未变）完整复验本页工程：46 个实际操作、两个版本各 16 个独立规则、5 次后续保存运行、14 次预期拒绝全部通过。不是新编译核心或正式安装。另有同源合并候选实际通过原 118 定义自用图工程回归、动态 JSON 新草案准入拒绝；这些是独立候选的证据，不冒充本次公开复验。先按 V172 公开目录的 README 重建 V172 的源码投影，并按其说明本机编译/验证核心；然后到一个全量普通 Git 克隆中，选定已经发布且包含本目录确切 7 个源码文件的完整提交 SHA。

```bash
python3 -I -S -B "$REPO/v24/bind-v173-unused-formal-retirement/projector.py" \
  --checkout "$REPO" --base-projection "$V172" \
  --overlay-commit "$PUBLISHED_V173_COMMIT" --directory "$V173"
```

其中 `V172` 是刚用 V172 projector 重建、未经修改的目录，`V173` 是一个尚不存在的新路径。原 V172 的 97 个本机核心构建输入不变。本工具没有构建、安装、授权程序；仅从已存在的完整 Git 对象树复制并核对公开源码与库。仍使用 V172 公开教程验证本机开发核心的步骤，不得把源码投影当成安装证明或授权。

## 一个实际例子

原来的仓库程序有一个私有辅助函数（实际验证工程包含 10 个模块、2 个锁定公开库）：

```
def sum_two(a: i64, discard: i64, b: i64, risky: i64) -> i64:
    return a + b + 0
```

它的三个静态调用分别来自 maths、revisions、permissions 模块。你不需要打开并手改三个源码文件，也不需要重写 JSON 图。查询告诉你 discard 的实际 PortID、所有实际调用，以及每条调用的稳定 NodeID 和参数对应关系。

已有真实工程的读者可跳过练习初始化，直接使用自己的当前 Pin 和实际 DefID/PortID。第一次练习时，用已经公开且与实际验证逐字节相同的 V169 仓库例子建立一份新草案。以下四处原始文字改动只用于构造新项目的初始条件，尚没有程序图，**接受后不得把它当普通源码文件再改**。原独立业务规则文件不修改。

```bash
# ATT 指向 V172 教程中真正本机编译产生的 attestation.json。
# REPO/V173/ATT 采用绝对路径。D 是尚不存在的新练习路径。
set -eu
set -C
export PYTHONDONTWRITEBYTECODE=1
export BIND="$V173/source/bind-public-cli-release-v169-next/bind"
test -x "$BIND"; test -f "$ATT"
D="$ROOT/Bind-unused-formal-practice"
mkdir "$D"
cp "$REPO/v24/bind-v169-local-signature-recipe/examples/warehouse/"*.bind "$D/"
cd "$D"
python3 -B - <<'PY'
from pathlib import Path
def change(name,old,new):
    p=Path(name)
    s=p.read_text()
    assert s.count(old)==1
    p.write_text(s.replace(old,new,1))
change('arithmetic.bind','def sum_two(a: i64, b: i64)','def sum_two(a: i64, discard: i64, b: i64, risky: i64)')
change('maths.bind','sum_two(quantity2, 0 - requested2)','sum_two(quantity2, quantity2, 0 - requested2, 0 - requested2)')
change('permissions.bind','sum_two(count3, reserved3)','sum_two(count3, 0, reserved3, reserved3 + 0)')
change('revisions.bind','sum_two(rev3, 1)','sum_two(rev3, rev3, 1, 1)')
PY
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
"$BIND" project source-local plan --module-manifest modules.bind \
  --rules-text rules.bind --library-dir "$V173/work/libraries" --attestation "$ATT" \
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

理解原独立业务规则后，明确接受这份**合成练习**才继续。以下命令接受它，不是批准实际库存业务或主机权限。

```bash
H="$(python3 -B -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project source-local start --module-review --review review.json \
  --review-sha256 "$H" --accept-reviewed-rules --directory "$D/project" > start.json
export APP="$D/project"
```

下面接续已经接受的 source-local 项目。示例中的 APP 是项目实际目录；BIND 是 V173 投影中的绝对路径可执行文件，切勿使用 Bash 内建命令的裸 bind。用当前实际 Pin。文件名仅用于局部请求与工具输出，并不是程序主体；这些路径在你的工作区必须可新建。已有工程把 APP 指向实际目录，不需要再做 plan/start。

```bash
export BIND="$V173/source/bind-public-cli-release-v169-next/bind"
test -d "$APP" # 已有工程先设为其实际绝对目录
export PIN="$APP/pin.json"
export DEF="App.Local@1::sum_two"
python3 -B - <<'PY'
import json, os
for name, relation in [('target.request.json','standard-definition'),('ports.request.json','standard-ports'),('refs.request.json','standard-refs')]:
    q={'relation':relation,'definition_id':os.environ['DEF']}
    if relation!='standard-ports': q['max_bytes']=65536
    with open(name,'x') as f: json.dump(q,f)
PY
for x in target ports refs; do
  "$BIND" project source-local query --locator "$APP/locator.json" \
    --local-pin "$PIN" --request-file "$x.request.json" > "$x.result.json"
done
```

检查 ports.result.json 中 discard 的 `port_identity`，refs.result.json 中所有调用与 `evaluation_edges`。不要从参数位置猜 PortID；真实显示顺序可能不同。确认选择后从当前精确查询结果创建删除草案请求。

```bash
python3 -B - <<'PY'
import json,os
d=json.load(open('target.result.json'))
p=json.load(open('ports.result.json'))['ports']
assert d['ok'] and len([x for x in p if x['abi_name']=='discard'])==1
port=next(x['port_identity'] for x in p if x['abi_name']=='discard')
q={'relation':'standard-signature-delete-draft',
   'design':{'definition_id':os.environ['DEF'],
             'expected_definition_sha':d['definition_sha256'],'port_id':port},
   'max_bytes':65536}
with open('retirement.request.json','x') as f: json.dump(q,f)
PY
"$BIND" project source-local query --locator "$APP/locator.json" \
  --local-pin "$PIN" --request-file retirement.request.json > retirement.draft.json
```

先阅读草案的 static_call_count、draft.sites，以及 request_template。每个真实调用有精确被删除的 argument_node_id 和剩余评价顺序。不要自行添加、猜测、重写其余节点或参数。以下仅把工具给出的原请求模板保存为一个局部请求文件：

```bash
python3 -B - <<'PY'
import json
d=json.load(open('retirement.draft.json'))
assert d['ok'] and d['draft']['body_references']==[]
q=d['request_template']
assert q['op']=='standard_signature_delete_v1' and q['body_replacements']==[]
with open('retirement.edit.json','x') as f: json.dump(q,f)
PY
"$BIND" project source-local preview --locator "$APP/locator.json" \
  --local-pin "$PIN" --request-file retirement.edit.json > retirement.preview.json
```

预览不运行旧独立业务 Gate，没有提交。检查 preview.change.audit 中删除的 PortID／参数 NodeID、全部调用和剩余评价顺序；确认 preview.change.unused_formal_only、preview.change.surviving_eval_order_preserved 为 true。若仍符合你的独立业务目标，显式提交。不要自动确认。

```bash
TOKEN=$(python3 -B -c "import json;x=json.load(open('retirement.preview.json'));assert x['ok'];print(x['preview']['preview_token'])")
"$BIND" project source-local commit --locator "$APP/locator.json" \
  --local-pin "$PIN" --request-file retirement.edit.json \
  --preview-token "$TOKEN" --next-pin pin-next.json > retirement.commit.json
```

提交依然运行原独立规则与版本门禁。成功后采用新的 Pin；旧 Pin 不再是当前版本。只有在实际 commit 成功并确认独立 Gate 结果后才继续使用新的 Pin。重新 query standard-refs / standard-ports 能看到其余稳定身份仍在；被删除的旧 NodeID 和 PortID 查询会明确 E_ID_RETIRED。

## 不是什么都能删除

* 真正在函数体内被读取的 a 不允许删。实际返回 E_SCOPE。
* 即使参数 risky 没被函数体使用，如果调用方传入复杂表达式，删除它可能丢掉原计算或副作用。工具也返回 E_SCOPE。这里只允许同类型的标量字面量或调用方原形式参数引用；不允许任意局部变量、计算、动态调用、主机调用。
* 主入口、锁定库定义、未能证明所有调用都在当前应用作用域内的操作不在此范围。
* 草案修改、漏一个调用、旧 Pin、错误预览令牌都不能更新程序。实际验证过这些拒绝。
* 动态调用是在新独立包预准入阶段被 E_SCOPE 拒绝的；没有声明可从含有已接受动态调用的工程删除参数。
* 已实测三个静态调用、原 Gate 的 16 个独立规则分别验证两个 revision、5 个独立后续运行；这是有限观察。不是所有输入的数学证明，也不是自动业务规则推导。

关键区别：**变更的是存储中的稳定图对象与绑定关系，不是源码字符串。** `discard` 的三个调用不用由 AI 搜索替换，不会误删其他同名形参。原有调用位置的稳定 NodeID、其他参数 NodeID 和相对评价顺序仍在，退出的身份由原生命周期机制明确标记。
# Bind V175：参数改名，所有调用显示自动同步

你不需要全局搜索替换。调用连接的是稳定的 PortID，不是名字字符串。把私有函数的参数显示名 `a` 改成 `quantity`，函数体与三个调用处的人类视图立即跟着显示新名称；原 PortID、DefID、NodeID 和机器接口中的名字（ABI name=`a`）都保留。

```
原显示：sum_two(a, b)
新显示：sum_two(quantity, b)
机器接口、传参次序和程序行为不变。
```

这是**参数显示名称**变更，不是删除旧参数再建一个，也不是重命名函数的实际 DefID/导出 ABI。普通本机锁定项目的函数定义显示改名属于另一套历史生命周期元数据，本页未增加或假称支持它。

本页同源合并候选已用真实本机开发核心实测：10 模块、两份锁定标准库、两版各 16 条原独立业务规则、5 次保存运行，52 个操作均达到预期。另有原公开 V174 的 11 项真实复现：原普通 source-local 拒绝改名，原文本投影可用。此次候选的实际原 checked IR 和 lowered transport 全字节一致，四份真实人类文本投影只修改相应标签/ABI 注释及版本头。公开提交 `a1284d90dc2ce4c8b31ab65446d4b445e23376ea` 已从真正完整 Git 克隆重新投影到独立新目录，513 文件及两份公开库身份逐一核验。使用此前真实本机构建的 V168 核心（97 个原构建输入完全一致）完整复验本页 52 个实际操作：两版各 16 条原独立业务规则、5 次保存运行、14 项预期拒绝、4 份真实文本投影全部符合预期。额外独立使用原核心重跑两个版本的 check/translate，29,816 字节原 lowered transport 与 88,803 字节实际 checked IR 逐字节相同，两份 check 回执都与原接受 Gate 完全一致。不宣称新正式安装、原生范围或重新编译核心。

## 1. 获得工具，建立练习（已有工程可跳过初始化）

先按 [V174 公开学习入口](../bind-v174-explicit-site-signature/README.zh-CN.md) 取得实际本机核心 attestation 和确切公开 V174 源码投影。已有真实本机核心不必再次编译，原 97 个构建输入没有改变。

REPO、V174、V175、ATT、ROOT 是实际绝对路径。V175 是尚不存在的目录。下面固定为已公开且通过真实复验的提交。

```bash
set -eu
set -C
export PYTHONDONTWRITEBYTECODE=1
PUBLISHED_V175_COMMIT=a1284d90dc2ce4c8b31ab65446d4b445e23376ea
python3 -I -S -B "$REPO/v24/bind-v175-private-port-display/projector.py" \
  --checkout "$REPO" --base-projection "$V174" \
  --overlay-commit "$PUBLISHED_V175_COMMIT" --directory "$V175"
export BIND="$V175/source/bind-public-cli-release-v169-next/bind"
test -x "$BIND"; test -f "$ATT"
D="$ROOT/Bind-port-display-practice"
mkdir "$D"
cp "$REPO/v24/bind-v169-local-signature-recipe/examples/warehouse/"*.bind "$D/"
cd "$D"
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
"$BIND" project source-local plan --module-manifest modules.bind \
  --rules-text rules.bind --library-dir "$V175/work/libraries" --attestation "$ATT" \
  --attestation-sha256 "$ASHA" --review review.json --directory "$D/project" > plan.json
cat rules.bind
```

阅读独立业务规则后，确认是自己愿意接受的这份合成练习才执行下一步：

```bash
H="$(python3 -B -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project source-local start --module-review --review review.json \
  --review-sha256 "$H" --accept-reviewed-rules --directory "$D/project" > start.json
export APP="$D/project"
export PIN="$APP/pin.json"
```

已有受支持的实际 source-local 工程无需复制源或重新建图：把 APP 指到原项目目录，PIN 指到实际当前版本即可。BIND 必须是上面工具的绝对路径，不用 Bash 的内建 bind。

## 2. 查图对象并改其显示名

```bash
export DEF="App.Local@1::sum_two"
query() {
  "$BIND" project source-local query --locator "$APP/locator.json" \
    --local-pin "$PIN" --request-file "$1" > "$2"
}
python3 -B - <<'PY'
import json,os
for f,rel in [('options','standard-development-options'),
              ('ports','standard-ports'),('refs','standard-refs')]:
    q={'relation':rel,'definition_id':os.environ['DEF'],'max_bytes':65536}
    with open(f+'.request.json','x') as out:json.dump(q,out)
PY
query options.request.json options.json
query ports.request.json ports.json
query refs.request.json refs.json
cat ports.json
cat refs.json
```

确认实际 PortID、现有显示名和实际调用。下例选中原 ABI name=a 的那个稳定端口，给出明确新显示名 quantity。不要从显示位置猜 ID，不需要自己列出并改写调用。

```bash
python3 -B - <<'PY'
import json
o=json.load(open('options.json'))
p=json.load(open('ports.json'))
assert o['ok'] and p['ok'] and o['program']==p['program']
[a]=[v for v in p['ports'] if v['abi_name']=='a']
q=o['port_display_rename']['request_template']
q['port_id']=a['port_identity']
q['name']='quantity'
with open('rename.edit.json','x') as f:json.dump(q,f)
PY
"$BIND" project source-local preview --locator "$APP/locator.json" \
  --local-pin "$PIN" --request-file rename.edit.json > rename.preview.json
```

预览中检查 `preview.change.checked_ir_unchanged`、`all_node_ids_preserved`、`ordered_call_edges_unchanged`、`reverse_display_labels_synchronized`，还有显示名、ABI name、真实静态调用数。预览仍没有提交或运行独立业务 Gate。只有你确认显示调整后才显式提交：

```bash
TOKEN="$(python3 -B -c 'import json;x=json.load(open("rename.preview.json"));assert x["ok"];print(x["preview"]["preview_token"])')"
"$BIND" project source-local commit --locator "$APP/locator.json" \
  --local-pin "$PIN" --request-file rename.edit.json \
  --preview-token "$TOKEN" --next-pin pin-next.json > rename.commit.json
```

确认 commit 成功、原独立规则通过后，才用新的 Pin：

```bash
export PIN="$(pwd -P)/pin-next.json"
query ports.request.json current-ports.json
query refs.request.json current-refs.json
"$BIND" project source-local text view --locator "$APP/locator.json" \
  --local-pin "$PIN" --definition "$DEF" --output current-sum-two.view.txt
"$BIND" project source-local text view --locator "$APP/locator.json" \
  --local-pin "$PIN" --definition "App.Local@1::remaining" --output current-remaining.view.txt
cat current-sum-two.view.txt
cat current-remaining.view.txt
```

实际练习中显示的是 `quantity‹port:35›`，函数签名还标明 `[ABI=a]`，调用图用同一 port:35。用户自己的工程 ID 可能不同。原源文件没有重新生成、搜索替换或手工改过；权威程序是已接受的图，text view 只是当前可读投影。

## 3. 哪些改名明确拒绝

* 只允许同 app 私有、闭合类型签名、完整 1..256 静态调用的选定端口。主入口、锁定库、外部迁移和动态调用不属于这里。
* 新显示名须符合原有短标识符规则（ASCII 字母、数字、下划线，不能数字开头，最多 64 字符）。现有另一端口的显示名或 ABI 别名不能占用；重复、非法类型/名称、同名无变更会拒绝。
* PortID 不属于选定函数，指纹或 Pin 过时，预览令牌错误，都不能更新原图。
* 实测原名字 a 改成 quantity 后，另一参数仍不可以抢原 ABI 别名 a。原绑定不是名字字符串。
* 本次比较了实际 checked IR 与 lowered transport，确证这一限定的显示改名没有改变程序机器语义；原独立业务 Gate 仍照常运行，不绕过，不自动批准任何业务规则。其他操作不因此获得全输入等价证明。

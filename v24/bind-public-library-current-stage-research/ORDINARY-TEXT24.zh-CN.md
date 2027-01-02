# 从文本草案新建普通项目：24项公开目录的真实完整路径

本例把 key=a,b,,c 拆为键和值列表。已有的两个纯库负责首次分隔和字段分隔。没有手写程序图JSON、没有自己计算依赖闭包、没有采用过期Pin。

## 1. 从零准备

准备好真实学习工具绝对路径 BIND、实际本地构建证明 ATT。选择事先不存在的新输出目录：

    REPO="$(pwd -P)"
    T="$REPO/v24/bind-public-library-current-stage-research"
    DEMO="$HOME/BindTextFields-Ordinary-New"
    export PYTHONDONTWRITEBYTECODE=1
    python3 -I -S -B "$T/public-libraries-current.py" --repo "$REPO" --manifest "$T/catalog-extended-text.json" --manifest-sha256 ea407a407c871524bd99c31ea32902a4f2879ca9431cb391febf7dfd739d7ff5 prepare --bind "$BIND" --attestation "$ATT" --attestation-sha256 "$(sha256sum "$ATT" | cut -d' ' -f1)" --text-source "$T/examples-extended-text/text-fields.bind" --rules-text "$T/examples-extended-text/rules.bind" --output "$DEMO" --package App.TextFields --entry parse --require-coordinate Bind.Text.Delimiter@1 --require-coordinate Bind.Text.Partition@1

文本是从零创建图的草案。独立规则是另一个文件。工具先按 use 自动发现真实依赖，再用同一精确锁重新检查。实际公开工具 commit a8753a9fa757642f61d8300d6ead77f734ec2d7e，原当前521 CLI、本地Core。两次真实plan的12项完全一致，只有两个精确公开库进入锁；6个原默认候选无使用，其它16可选项没有加载。独立8条业务规则实际读入并固定，预期与独立 Python partition/split参考一致。prepare尚未批准或执行程序。

## 2. 明确接受自己的业务规则并运行

阅读 DEMO/rules.bind 和实际 review。只有确实希望创建该新合成示例、同意其中8条业务规则时，才根据真实返回的 review SHA 完成原正常 start：

    REVIEW_SHA="$(sha256sum "$DEMO/review.json" | cut -d' ' -f1)"
    "$BIND" project source-local start --review "$DEMO/review.json"       --review-sha256 "$REVIEW_SHA" --accept-reviewed-rules --directory "$DEMO/accepted"

实际自己的项目会有新的程序图Store、locator和Pin；之后编辑主体是图，而不是把已经接受的草案当成可覆盖源码。运行：

    printf '%s\n' '{"text":"name=a,b,,c","max_fields":4}' > "$DEMO/args.json"
    "$BIND" project source-local run --locator "$DEMO/accepted/locator.json"       --local-pin "$DEMO/accepted/pin.json" --args-file "$DEMO/args.json"

结果为 Ok，key=name，values=["a","b","","c"]。真实原 start Gate 8条均通过（status=tested / not_all_inputs_proved）；同一新接受r1 Pin的8次原保存后 source-local run 和8次从真实接受图派生的独立 checked IR run 全部与原Gate、独立预期及步数完全一致，effect0。checked IR 9505eb0b17a50fa0eb8abc1db3f1fe45b82a863f06a2c72ef4373e2820ebb31e。没有官方安装等价或宿主权限，不是所有可能输入的证明。

## 3. AI 图节点编辑：门禁真的拒绝错误改动

下面仅用于你自己刚建立的这个示例；不要在真正生产项目试破坏性修改。先查询当前真实节点和端口：

    LOC="$DEMO/accepted/locator.json"
    PIN="$DEMO/accepted/pin.json"
    printf '%s\n' '{"relation":"standard-ports","definition_id":"App.TextFields@1::parse"}' > "$DEMO/ports.request.json"
    "$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file "$DEMO/ports.request.json"
    printf '%s\n' '{"relation":"standard-find-expression","definition_id":"App.TextFields@1::parse","match":{"op":"const","value":"="}}' > "$DEMO/find.request.json"
    "$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file "$DEMO/find.request.json" > "$DEMO/find.json"

读取实际返回的NodeID、旧摘要及唯一匹配，没有匹配或多匹配则不得猜测。生成只是一个新候选语义请求，不是重写程序图：

```bash
python3 - "$DEMO" <<'PY'
import json,sys,pathlib
d=pathlib.Path(sys.argv[1]);q=json.load(open(d/'find.json'))
assert q['ok'] and q['app_owned'] and q['total_matches']==1
n=q['matches'][0];assert n['value']=={'op':'const','value':'='}
with (d/'edit.request.json').open('x') as out:
    json.dump({'op':'standard_replace_leaf_v1','node_id':n['node_id'],'old_node_sha':n['node_sha'],'value':{'op':'const','value':':'}},out)
PY
"$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" --request-file "$DEMO/edit.request.json" > "$DEMO/preview.json"
```

原实际 preview 的状态是 checked_candidate_execution_pending，保留同一NodeID，并明确说 runtime_cases=not_run_in_preview；不能把静态预览说成已经通过业务规则。这个专门的错误负控制在本例中使用真实 preview token、当前Pin走原 commit，结果在正式提交前被实际独立 Gate 拒绝：

    TOKEN="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["preview"]["preview_token"])' "$DEMO/preview.json")"
    "$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN"       --request-file "$DEMO/edit.request.json" --preview-token "$TOKEN" --next-pin "$DEMO/should-not-exist.json"

本次真实结果 E_VALIDATOR，原因 mixed-empty-fields 的实际值不符合独立预期；没有新Pin，数据库、原Pin、locator、政策文件逐字节保持不变。不要因预期错误被拒就绕过门禁或修改规则；此例证明这个被原独立规则覆盖的具体绑定错误会被提交闸门拦下，不代表任何错误都能被发现。

通过错误拒绝控制后，请继续[真正的正向图小提交 r1→r2](POSITIVE-TEXT24.zh-CN.md)：对布尔条件进行等价结构重构，原 Gate 8/8，保存后 Source 与独立 IR 全部一致，旧 Pin 真实失效。

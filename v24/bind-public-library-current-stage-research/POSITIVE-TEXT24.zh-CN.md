# 真正的图小提交：由 r1 同义重构到 r2

继续自己按普通入口创建的 App.TextFields 合成示例（见 ORDINARY-TEXT24）。错误的等号分隔符负控制已由 E_VALIDATOR 拒绝；现在做合法的结构变化，而不是重新生成文本/图或提交完全相同的常量。

原条件是 not(get(partition,"found"))，把它换为 eq(get(partition,"found"),false)。原 Partition@1 成功返回的 found 是 bool；两个表达式对 true、false 完全同义，仍只求值同一纯取字段表达式一次，不改变后续调用或业务规则。这里的同义性来自这条具体布尔恒等式；原工具并没有声称能一般证明所有输入、总性、控制等价。

## 1. 查询实际当前图

LOC、PIN是你当前已接受合成示例的 locator 和 r1 Pin。先查真实 capability，再查唯一目标，不猜NodeID：

    printf '%s\n' '{"relation":"standard-development-capabilities"}' > "$DEMO/caps.request.json"
    "$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file "$DEMO/caps.request.json"
    printf '%s\n' '{"relation":"standard-find-expression","definition_id":"App.TextFields@1::parse","match":{"op":"prim","name":"not"}}' > "$DEMO/not.request.json"
    "$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file "$DEMO/not.request.json" > "$DEMO/not.json"

从真实目标节点获得ID，再向 standard-development-options 查询其编辑模板；确认 app_owned、source_result_type=bool，支持 replace_expression。下面以查询返回值构建局部请求而非猜测稳定身份。
```bash
python3 - "$DEMO" <<'PYREQ'
import json,sys,pathlib
d=pathlib.Path(sys.argv[1]);q=json.load(open(d/'not.json'))
assert q['ok'] and q['app_owned'] and q['total_matches']==1
with (d/'options.request.json').open('x') as o:
    json.dump({'relation':'standard-development-options','node_id':q['matches'][0]['node_id']},o)
PYREQ
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file "$DEMO/options.request.json" > "$DEMO/options.json"
python3 - "$DEMO" <<'PYEDIT'
import json,sys,pathlib
d=pathlib.Path(sys.argv[1]);q=json.load(open(d/'not.json'));o=json.load(open(d/'options.json'));n=q['matches'][0]
assert o['ok'] and o['app_owned'] and o['source_result_type']=='bool'
assert o['node_id']==n['node_id'] and o['node_sha']==n['node_sha'] and o['program']==q['program']
assert n['value']['name']=='not'
operand=n['value']['args'][0]
assert operand=={'op':'prim','name':'get','args':[{'op':'ref','id':'partition'},{'op':'const','value':'found'}]}
edit=dict(o['replace_expression']['request_template'])
edit['value']={'op':'prim','name':'eq','args':[operand,{'op':'const','value':False}]}
with (d/'positive.edit.json').open('x') as out:json.dump(edit,out)
PYEDIT
"$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" --request-file "$DEMO/positive.edit.json" > "$DEMO/positive-preview.json"
```

## 2. 真实提交与采用新 Pin

预览保留真实原根ID、同样的 bool 类型，原工具明确 runtime_cases=not_run_in_preview，并不是已经通过Gate。仅在你自己这份合成项目、明知上述布尔恒等式且同意修改时，才通过当前真实预览Token走原 commit：

    TOKEN="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["preview"]["preview_token"])' "$DEMO/positive-preview.json")"
    "$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" --request-file "$DEMO/positive.edit.json" --preview-token "$TOKEN" --next-pin "$DEMO/pin2.json"

实际原 commit rc0、Gate8/8，真实同一Store从r1进入r2，新Pin由原工具产生。旧Pin不覆盖、不可再当作当前Pin。将 PIN 指向新文件，后续仍使用同一 locator：

    PIN="$DEMO/pin2.json"
    "$BIND" project source-local run --locator "$LOC" --local-pin "$PIN" --args-file "$DEMO/args.json"

本次独立实际验证：
- 真实根 N17 保留，原3个后代退休、新4个后代分配；明确不是保留所有后代身份。
- 同一原根值由 not 真实改为 eq，类型仍bool。无关分隔符 N57 的摘要、max_fields/text两个原PortID完全相同。将旧实际 transport source 仅替换这一条件，逐结构等于新实际 transport source，说明其余整个降低图未变化。
- r2的8次真实保存后 Source运行与8次独立 checked IR运行、原新Gate均值与步数一致，8个结果也与旧r1完全相同。r2 IR SHA 494dc192d55553fa6f8f27c362a350253f6122e110cd69848a1898a812564970，effect0。
- 用旧r1 Pin再run，真实 E_STALE；查询已退休老子节点真实 E_ID_RETIRED；新r2 Pin查询和运行正常。验证后r2数据库/原政策/locator/旧Pin字节无额外变动。

这是一个可理解的小重构、真实检查和真实版本提交，不是把文本重写当成图操作；8条独立规则也不等于全部输入的普遍证明。

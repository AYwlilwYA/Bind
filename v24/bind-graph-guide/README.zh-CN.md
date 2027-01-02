# 图编辑：AI 的第一条命令

已有程序的主体是**带版本的图**。不要重新写导出文本、整张 JSON 或 SQLite；只查询目标节点和调用边。这个可选小工具省掉每次手写查询 JSON 的步骤。它直接运行原 Bind 的只读 query，把原结果完整输出；没有新编译器、编辑规则、权限或门禁，也不会提交。

## 从当前项目开始

如果正在使用根 `./bindlang`，按[统一第一课](../../LEARN.zh-CN.md)准备实际 context 后，可直接执行 `./bindlang --context "$CONTEXT" graph ops`、`graph defs` 等同一引导查询；CONTEXT 是你真实保存的项目配置。工具版本见[固定版本入口](../bind-toolsets/README.zh-CN.md)。

以下原 V180 示例路径适用于已成功按[旧 V180 学习路线](../../LEARN-LEGACY.zh-CN.md)建立的原工具。从完整仓库根运行：

```bash
LEARN="$HOME/BindLearn180"  # 改为你实际成功的学习目录
INFO="$(python3 -I -S -B learn.py --directory "$LEARN" tool-info)"
BIND="$(printf '%s' "$INFO" | python3 -B -c 'import json,sys; x=json.load(sys.stdin); assert x["ok"] and not x["official_install"] and not x["authority_granted"]; print(x["bind_executable"])')"
test -x "$BIND"
```

BIND 是工具真正的绝对路径（Bash 同名内建命令不是编译器）。LOC 是已接受项目的实际 locator.json；PIN 是它当前已接受的版本票据。**仅当你刚按第一课接受了 hello，且它还没有后继提交时**，可直接设置这两个实际初始路径：

```bash
LOC="$LEARN/hello/project/locator.json"
PIN="$LEARN/hello/project/pin.json"
```

其他已有项目或已经编辑过的 hello 必须从该项目的实际接受回执取得 locator 与最近一次成功发布的新 Pin，不照搬初始票据。没有项目先按第一课建立并独立审查规则。核验真实项目后再查图：

```bash
test -f "$LOC" && test -f "$PIN"
"$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
```

这只读检查实际项目与票据是否匹配；失败先看错误，不继续编辑。不能拿其他项目的 locator/Pin 混用，也不自动迁移正式工程至本机。

从仓库根目录调用：

```bash
guide() {
  python3 -I -S -B v24/bind-graph-guide/graph-guide.py \
    --bind "$BIND" --locator "$LOC" --pin "$PIN" "$@"
}
guide ops
guide defs
guide --max-bytes 8192 defs --cursor 0  # 下一页使用实际 next_cursor；null 是结束
```

`ops` 是当前工具原返回的实际操作清单，`defs` 给实际 DefID、应用/依赖归属、入口和分页。工具不自动选择项目或候选。

## 找到一个节点，比较或表达式修改

例如要查看原函数 invalid 中的小于比较。示例 DefID 来自合成练习；实际使用 `defs` 返回的真实值。

```bash
guide find 'App.Local@1::invalid' '{"op":"prim","name":"lt"}' > find.json
```

查看 total_matches、matches、next_cursor；若多个匹配，选择明确目标，不猜第一个。匹配给 node_id、node_sha、值和原操作数节点身份。NODE 是你选择的真实 NodeID：

```bash
guide node "$NODE"
guide operator "$NODE" > operator.json
guide expression "$NODE" > expression.json
guide ports 'App.Local@1::some_existing_function'
```

只在实际 `operator_edit_supported:true` 时使用其 `request_template`，填写 `new_operator`（实际 allowed_operators）。表达式使用真实 `replace_expression.request_template`，填写明确的 canonical expression value；同型根和真实 PortID 由原检查器验证。例子见[把比较改为函数调用](../bind-v168-public-source-learning/EXPRESSION.zh-CN.md)。没有模板就停止，不根据语法外观猜身份或权限。

## 新增参数并同步每个真实调用点

```bash
guide ports 'App.Local@1::sum_two'
guide refs 'App.Local@1::sum_two'
guide find 'App.Local@1::sum_two' '{"op":"ref","id":"ACTUAL_PORT_ID"}'
guide signature-add 'App.Local@1::sum_two' a1 i64 1 --body-node "$BODY_NODE" > signature.json
```

ACTUAL_PORT_ID 和 BODY_NODE 都必须替换为当前查询返回的真实值；display_index 从 0 开始，1 是第 2 个位置。不填 --body-node 时只提出新参数、不选择替换函数体的位置。这个查询用当前真实 DefID、定义哈希、可选节点哈希交给原 signature-draft。它不会自行猜取参数来源。

读取 `request_template` 和 `binding_choices`。对每个实际调用点，在返回的 bindings 元素中填入明确的 value：`{"op":"const","value":1}` 或 `{"op":"ref","id":"实际同类型调用者形参PortID"}`。不要把示例值当业务选择。必须保留全部原调用点和旧哈希；原工具拒绝缺失、不匹配、动态或范围外的编辑。详细示例见[逐调用点签名同步](../bind-v174-explicit-site-signature/README.zh-CN.md)。

## 规划局部影响（只限已验证支持此查询的后继源码工具）

```bash
guide affected --definition-id 'App.Local@1::leaf'
guide affected --node-id "$NODE" --definition-id 'App.Local@1::unrelated'
```

可重复传明确 NodeID/DefID，最多16项。此查询一次返回当前接受图的全部静态反向调用闭包、稳定调用身份、最短调用者跳数、可能受影响原规则入口。静态可达不是执行，不等同于独立业务或流程目标，不获得批准，不减少原完整 checker/Gate。原 V180 默认学习工具未支持；只在真实后继源码投影已核实支持时调用，原 E_SCOPE 等错误原样返回，不自动换工具。没有持久增量编译缓存或编译性能证明。

如果手头是 V183 的 reviewed order repair，局部影响查询不能继续使用旧工具生成但尚未提交的 review/token：源码工具版本已变，原审查绑定 CLI 及候选证据，须由新工具重新生成精确 review 并独立确认。已接受图的 Pin 不变，不重写旧 Store/规则。普通 flow、flow-commit、独立 static-contract 各走其现有入口；反向查询不能替代 checked IR 的独立前向边界检查。

## 提案、独立审查、提交、运行

把填写后的**小型请求**保存为新 edit.json，不重写程序：

```bash
"$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" \
  --request-file edit.json > preview.json
```

检查完整预览，原 Gate 并未因预览成功就已经通过。业务变化必须有独立预期，不能以程序自己的输出来证明。只有明确批准这一个实际候选后，才从实际 preview.preview_token 读取 TOKEN，执行原提交：

```bash
"$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" \
  --request-file edit.json --preview-token "$TOKEN" --next-pin pin-next.json > commit.json
```

若实际成功且新 pin-next.json 真正发布，使用新 Pin；预览、失败、未知提交不等于新版本。不要盲重试、猜测 Pin 或降低规则。后续查询和具体运行都用已确认新 Pin：

```bash
PIN="$PWD/pin-next.json"
"$BIND" project source-local run --locator "$LOC" --local-pin "$PIN" --args-text input.bind
```

参数文件也可用原明确 JSON 入口 `--args-file`，但输入数据不是程序主体。旧 Pin 得到 E_STALE 时，按[当前恢复规则](../../AI-START.md)重新确认实际 head。

## 真实边界

本工具只有只读查询，没有 plan/start、preview/commit、自动批准或文件编辑命令。历史统一公开 V178 本机 source-local 工具已支持本页所述有限范围，当前累计 V180 同一学习入口也已完成实际八个只读查询；实际项目的所有支持仍由原 query 决定。查询报错原样传播；不自动换身份。正式安装、source-local 分支、有限业务关系/因果观察均有自己的独立入口和范围。这个工具不证明任意编辑或全部输入正确。

已实际复验：独立五模块项目、一个真实 Data.Index@1 库，使用真实统一 V178 本机工具和既有真实构建的 V168 本机核心。原初始和三个后继 revision 各通过三条独立规则；错误比较候选静态预览通过但提交被原 Gate 以 E_VALIDATOR 拒绝（独立期望 10、候选 -1）。通过的比较改变、函数调用替换、两个调用点显式参数同步最终到 r4；实际保存运行结果 62，旧 Pin 被拒绝。比较改变的等号边界不在上述规则中，不能声称全域等价。另有六组快捷查询与直接原 CLI （包含不存在定义的 E_REFERENCE）逐字节相同；程序、规则、Pin 和 SQLite/WAL 原保护字节未变化。查询说明使用的是公开源码本机路径，不是新正式安装或新核心编译。

当前累计 V180 同一真实学习工具直接使用公开 helper 的八种只读查询（ops、defs、find、node、ports、refs、operator、expression）均实际通过；不把历史 V178 编辑测试算为 V180 新测试。

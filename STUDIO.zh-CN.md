# Bind 图工作台：使用你自己的项目

## 当前统一入口（建议先看）

从[第一课](LEARN.zh-CN.md)完成 setup 和实际接受的第一个程序。仓库根的 `./bindlang` 使用明确 context；旧 V180、当前源码和显式 current-flow 各使用自己的实际工具，不能把旧项目随意切到新工具。详细版本选择见[统一入口](v24/bind-toolsets/README.zh-CN.md)。

在同一终端内，使用你的**实际已接受项目**的 context。若你刚首次接受第一课的 Hello 且尚未修改它，可直接使用：

```bash
CONTEXT="$DEMO/project.json"
LOC="$PROJECT/locator.json"
PIN="$PROJECT/pin.json"
INFO="$(./bindlang --context "$CONTEXT" tool-info)"
field() {
  printf '%s' "$INFO" | python3 -B -c 'import json,sys; x=json.load(sys.stdin); assert x["ok"] and not x["official_install"] and not x["authority_granted"]; print(x[sys.argv[1]])' "$1"
}
BIND="$(field bind_executable)"
STUDIO_ENTRY="$(field source_local_studio)"
"$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
```

如果项目已经有后继修改，LOC、PIN 和 context 必须使用真实项目和已确认的当前新票据；不照搬上述初始路径。若工具信息不返回 source_local_studio，使用该实际原版本的旧工作台教程，不猜路径。新建一个从未存在的会话目录：

```bash
SESSION="$HOME/BindStudioSession-New"
python3 -B "$STUDIO_ENTRY" --bind "$BIND" --locator "$LOC"   --local-pin "$PIN" --session-dir "$SESSION" --port 0
```

复制终端打印的实际本机地址到同一电脑浏览器；结束时 Ctrl+C。默认只读/预览。只有原工具支持所需编辑、且你明确需要编辑真实项目时，另行启动明确允许的会话；独立业务 Gate 仍不变。

如需新流程工具，先按[固定版本注册表](v24/bind-toolsets/README.zh-CN.md)建立自己的 current-flow 学习根，在该根下建新项目并用其实际 context；可使用 tool-info 返回的独立只读 Studio 路径及[流程/WAL 说明](v24/bind-current-flow-merge/README.zh-CN.md)，不要用非相邻提案绕过原审批。新版工作台真实 HTTP/图查询及只读拒绝已验证；实际浏览器渲染仍未独立验证。

## 附：原 V180 实际工作台练习

下列完整旧例适用于已经通过[旧 V180 教程](LEARN-LEGACY.zh-CN.md)的学习根。它仍是原有合法路线，不要求新用户重复 setup 或为特性切换多个工具。

## 1. 只准备一次

从完整公开仓库按 [旧 V180 程序教程](LEARN-LEGACY.zh-CN.md) 完成新目录 setup（Linux x86-64 或合适的 WSL2，实际 GCC/G++ 14.2 及其原构建依赖）。不要覆盖旧学习目录或自己造安装证明。

进入仓库根目录，设好刚才真实的学习目录：

```bash
REPO="$(pwd -P)"
LEARN="$HOME/BindLearn180"  # 改为上一步真正成功的目录
python3 -I -S -B learn.py --directory "$LEARN" tool-info
```

这个只读命令会重新核验真实工具、核心证明和库，打印实际绝对路径。没有批准项目。**Bash 自带的 bind 不是 Bind 编译器。** 下面用原工具输出的路径，不直接运行不带路径的 bind。

将实际输出辅助变量保存到当前终端（不需要自己写 JSON，也不执行输出里的文本）：

```bash
INFO="$(python3 -I -S -B learn.py --directory "$LEARN" tool-info)"
field() {
  printf '%s' "$INFO" | python3 -B -c 'import json,sys; x=json.load(sys.stdin); assert x["ok"] and not x["official_install"] and not x["authority_granted"]; print(x[sys.argv[1]])' "$1"
}
BIND="$(field bind_executable)"
ATT="$(field attestation)"
ASHA="$(field attestation_sha256)"
LIB="$(field library_dir)"
test -x "$BIND"; test -f "$ATT"; test -d "$LIB"
STUDIO="$REPO/v24/bind-v181-source-local-flow-studio"
```

新开终端时再运行这段即可。若输出错误，先修复原学习工具，不猜旧版路径。

## 2. 普通图工作台：看已有程序

刚入门时按 [旧 V180 程序教程](LEARN-LEGACY.zh-CN.md) 完成新建 hello 和 plan，先阅读原独立规则。**如果还未接受这个练习**，只有确定认可原规则后才执行：

```bash
PROJECT="$(python3 -I -S -B learn.py --directory "$LEARN" accept hello --accept-reviewed-rules)"
printf '%s\n' "$PROJECT"
project_field() {
  printf '%s' "$PROJECT" | python3 -B -c 'import json,sys; x=json.load(sys.stdin); assert x["ok"]; print(x[sys.argv[1]])' "$1"
}
LOC="$(project_field locator)"
PIN="$(project_field pin)"
```

已经接受的项目不要再次运行 accept；从原实际回执取 locator 与当前 Pin，分别设置 LOC、PIN。旧 Pin 不可当当前。准备好这两个实际路径以后：

```bash
"$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
D="$LEARN/studio-view"
mkdir "$D"
python3 -B "$STUDIO/source_local_studio.py" \
  --bind "$BIND" --locator "$LOC" --local-pin "$PIN" \
  --session-dir "$D/session" --port 0
```

终端打印一个实际的本机地址。复制整个地址到同一台电脑的浏览器，终端保持运行。在左侧选函数，查看中间图的稳定节点、输入端口和调用。此会话是只读/预览，不会接受程序修改。

想修改自己已有的受支持应用图时，停止上次工作台，然后在新会话路径上**明确**加 `--allow-graph-commit`。不是默认给权限，更不是自动通过业务门禁。成功后工具显示实际新的后继 Pin 文件名，用它继续，而不是手工覆盖旧 Pin。

较大应用练习见 [逐调用签名编辑](v24/bind-v177-source-local-explicit-site-studio/README.zh-CN.md)、[语义复制和粘贴](v24/bind-v174-source-local-graph-clipboard/README.zh-CN.md)、[比较运算](v24/bind-v175-source-local-comparator-studio/README.zh-CN.md)、[静态调用定位](v24/bind-v176-source-local-call-navigation/README.zh-CN.md)。这些页面里的旧工具准备步骤不必重复：用本页已经真实核验的统一 BIND、ATT、LIB 与各自例子新建项目的步骤即可。

## 3. 同一个工具，严格只读分支观察

要体验分支功能，另建一份[六模块报价练习](v24/bind-v176-source-local-branch/README.zh-CN.md)。它使用现成公开草案，不需要手写图 JSON。用本页已准备的同一个 BIND：

```bash
EXAMPLE="$REPO/v24/bind-v176-source-local-branch/examples/checkout"
BRANCH="$LEARN/branch-practice"
mkdir "$BRANCH"
cat "$EXAMPLE/rules.bind"
"$BIND" project source-local graph-plan \
  --graph-source "$EXAMPLE/initial-graph.json" \
  --graph-policy "$EXAMPLE/independent-rules.json" \
  --attestation "$ATT" --attestation-sha256 "$ASHA" \
  --review "$BRANCH/review.json" --directory "$BRANCH/project" > "$BRANCH/plan.json"
H="$(python3 -B -c 'import json,sys; x=json.load(open(sys.argv[1])); assert x["ok"] and not x["approval_granted"] and not x["workspace_created"]; print(x["review_sha256"])' "$BRANCH/plan.json")"
test "$H" = "$(sha256sum "$BRANCH/review.json" | cut -d' ' -f1)"
```

确认这份合成练习原独立四条业务规则以后，才明确接受：

```bash
PROJECT="$("$BIND" project source-local start --graph-review \
  --review "$BRANCH/review.json" --review-sha256 "$H" \
  --accept-reviewed-rules --directory "$BRANCH/project")"
printf '%s\n' "$PROJECT"
project_field() {
  printf '%s' "$PROJECT" | python3 -B -c 'import json,sys; x=json.load(sys.stdin); assert x["ok"]; print(x[sys.argv[1]])' "$1"
}
LOC="$(project_field locator)"
PIN="$(project_field pin)"
```

使用相同 BIND 和 STUDIO；**仅 LOC、PIN 改为这份支持分支观察的真实图**：

```bash
"$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
READONLY="$LEARN/studio-branch-view"
mkdir "$READONLY"
python3 -B "$STUDIO/source_local_studio.py" \
  --bind "$BIND" --locator "$LOC" --local-pin "$PIN" \
  --session-dir "$READONLY/session" --branch-observation-only --port 0
```

不要添加任何图/便签写入权限。先点静态目录，不执行；自己明确输入范围后，选择只观察旧独立规则，或者明确勾选同意一次新见证后执行搜索。新输入不会自动批准。真实图仍不变。需要了解完整使用与报告的旧范围标记，请看 [分支面板教程](v24/bind-v178-source-local-branch-studio/README.zh-CN.md) 和 [范围变化说明](v24/bind-v179-source-local-branch-freshness/README.zh-CN.md)；同样跳过其中的历史工具安装步骤。

## 4. 同一个工具，独立流程对照

想检查“结果一样，但程序实际先后顺序是否有问题”，使用本页第 1 节取得的同一真实 BIND、ATT、LIB。先设置[七模块库存流程练习](v24/bind-v180-source-local-flow-reference/README.zh-CN.md#建立两个独立练习项目)使用的路径变量：

```bash
ROOT="$LEARN"
EXAMPLE="$REPO/v24/bind-v180-source-local-flow-reference/examples/warehouse"
LIBRARY_DIR="$LIB"
```

按该练习“建立两个独立练习项目”一节新建 good 与 bad，先计划并亲自确认原数值规则；无需再次投影工具，也无需手工拼流程请求。仅当两个练习首次接受成功、且未被后续编辑时，选择 good 的实际初始票据：

```bash
LOC="$ROOT/Bind-independent-flow-practice/good/project/locator.json"
PIN="$ROOT/Bind-independent-flow-practice/good/project/pin.json"
```

观察 bad 时停止前一会话、另选新的会话目录，并将两个路径都换成同目录下 bad/project 的实际 locator.json、pin.json。若任一图已发生后续提交，用该图真正的当前新 Pin。独立流程目标文件在 `$EXAMPLE/independent-flow-intent.json`。

使用要观察的实际本机锁定项目 locator/Pin，在新会话中启动严格只读流程模式：

```bash
"$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
FLOW="$LEARN/studio-flow-view"
mkdir "$FLOW"
python3 -B "$STUDIO/source_local_studio.py" \
  --bind "$BIND" --locator "$LOC" --local-pin "$PIN" \
  --session-dir "$FLOW/session" --flow-observation-only --port 0
```

先读取静态调用目录，不执行；选择预先独立写好的 intent 文件，明确把每个角色接到当前实际调用点。确认自己的目标与真实连接后，才明确执行只读对照。工作台显示原独立次数与顺序要求、实际调用树、冲突节点和真实启动/返回事件。没有独立目标不比较，证据不足就是 UNKNOWN，不自动修复、审批或提交。详细步骤见[图形独立流程对照](v24/bind-v181-source-local-flow-studio/README.zh-CN.md)。

当前只读分支只支持原工具实际接受的特定纯标量无环图；独立流程对照只支持原正常本机锁定图的同步 checked IR 范围；普通编辑也有原图能力范围。不能把一个项目不支持的操作误当新权限。三种模式使用同一个统一源码学习工具，但采用各自实际项目的真实身份，不混用。不会替用户批准规则或迁移旧工作区。

统一 V178 CLI 的签名修改、复制、比较、调用导航及只读分支已经实际回归，后继 V180 使用真实学习工具同一 `tool-info` 导出的 BIND 完成独立流程真实对照及普通/分支模式的实际启动与回归。只读观察保持原程序图、独立规则及 Pin，真正编辑必须原规则通过后产生实际后继 Pin。实际 HTTP/CLI 与 JavaScript 模拟 DOM 已验证；真实浏览器渲染尚未验证。这不是正式安装包。

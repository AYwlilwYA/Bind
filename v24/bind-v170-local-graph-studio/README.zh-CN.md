# Bind 本地图工作台：第一次用图开发
这是 V170 的本地图工作台源码使用说明。在独立十模块练习中，实际 HTTP 与原 Bind CLI 已完成静态预览、错误规则拒绝、正确签名和表达式提交，以及真实后继 Pin 文件名检查；实际 JavaScript 事件也已通过 Node 模拟 DOM 与同一真实 HTTP/CLI 合同。公开 V169 学习构建路线已独立验证，但本工作台尚未另做完整公开新克隆组合、真实浏览器渲染及正式安装验证。

## 1. 先理解一个概念
Bind 的程序是一张有稳定身份的图。函数有自己的 ID，参数是端口，计算是节点，调用是节点间的连接。不是一个文本文件需要到处查找和替换。创建程序时可用简单的 Bind 文本起步；接受后，从图上点函数、端口、表达式修改。工作台会把每一步保存成图提案，由真正的 Bind 工具检查。错误修改不能成为新的程序版本。

第一次使用四个动作：打开图 → 选一个函数或表达式 → 预览变化 → 如确认，运行独立规则并提交。

## 2. 让真正的 Bind 工具就绪
如果已经拥有 **source-local** 项目，直接跳到第 4 节。不能把旧正式安装的普通 ProgramPin、正式 GraphMove Pin 或其它工程的 locator 混进这里；它们不是本机认证项目定位信息。这个工作台不升级项目、不授予原生/宿主能力、不把本机构建冒充正式安装。

**如果你从 GitHub 开始**，先在自己的 Linux x86-64 或 WSL2 环境打开终端，准备完整 Git、Python 3.11+、GCC/G++ 14.2，编译分区空闲至少 2 GiB。不要用源码 ZIP 或浅克隆。选择一个可写、方便找回的目录，进入它，然后执行以下命令。它们来自已经实际通过的 [V169 公开工具学习路线](../bind-v169-local-signature-recipe/README.zh-CN.md)。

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
STUDIO="$REPO/v24/bind-v170-local-graph-studio"
```

如果已经做过真实的本机构建和 V169 投影，就不要再运行创建同名目录的命令。把 BIND、ATT、LIB 指到你现有的真实文件即可。已有私下正式工具包的用户也能用其提供的真实 source-local 路线，但必须取得自己的本机 attestation；正式安装 Pin 不能混用。选择工具见[当前工具](../../CURRENT-TOOLS.md)。

```bash
type -a bind
test -x "$BIND"
test -f "$ATT"
test -f "$STUDIO/source_local_studio.py"
test -f "$STUDIO/studio.html"
test -f "$STUDIO/studio.js"
test -f "$STUDIO/studio.css"
```

Bash 也有一个叫 bind 的内建命令，因此下面总用 "$BIND" 执行真实程序。如果任一检查失败，返回上述工具选择页，不自行捏造 attestation 或 Pin。工作台使用 Python 3 和同目录的三个静态页面文件，无需额外插件，不向公网监听。上面的构建来自公开 V168 核心真实构建与 V169 精确源码投影，工作台本身只是其外围本地图界面，非正式安装包或新权限。

## 3. 从零建立示例图
这是一份十模块库存小项目，有两份标准库、16 条已经独立写好的业务规则。会把库存扣减、修订号和额度分别交给三个模块。只用于学习，不会访问真实业务。

```bash
set -eu
D="$ROOT/Bind-studio-practice"
mkdir "$D"
cp "$TOOLS/examples/warehouse/"{app,arithmetic,catalog,errors,maths,modules,orders,permissions,reservation,revisions,rules,validation}.bind "$D/"
cd "$D"
cat arithmetic.bind maths.bind revisions.bind permissions.bind
less rules.bind
```

按 q 退出 less。这里的 sum_two(a,b) 只是 a+b+0，但三个不同模块都用它。先自己理解规则。构建项目提案：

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

plan 不创建已接受的程序，也没有批准你的业务规则。**阅读这些独立规则，确认是你要的练习后再继续**：

```bash
H="$(python3 -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project source-local start --module-review --review review.json \
 --review-sha256 "$H" --accept-reviewed-rules --directory "$D/project" > start.json
LOC="$D/project/locator.json"
PIN="$D/project/pin.json"
"$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
```

这两个文件是原 Bind 工具生成的真实 locator 和 Pin。locator 指向本项目，Pin 指向当前已经接受的程序版本。之后不要直接改 .bind 投影文件，也不要编辑 program.sqlite 或 Pin 内容。已经有自己的 source-local 项目时，LOC、PIN 要使用它本来的真实文件，并用上述 check 验证。

## 4. 第一次打开工作台：默认只允许查看与预览
下面命令会新建独占会话目录保存提案和原工具回执。此目录必须事先不存在，用户无需创建它。

```bash
python3 -B "$STUDIO/source_local_studio.py" \
 --bind "$BIND" --locator "$LOC" --local-pin "$PIN" \
 --session-dir "$D/studio-view" --port 0
```

它会在运行终端打印一个实际的 http://127.0.0.1:端口。把**它实际打印的整个地址**复制到同一台电脑的浏览器地址栏；不要使用固定猜测端口或公网地址。保留终端运行。打不开时先检查终端是否仍在运行、浏览器和工具是否同一台电脑，不要把服务改成公网监听。

左侧选 App.Local@1::sum_two（定义按实际图身份出现，库标为锁定）；中间显示两个端口 a、b 及真实节点；右侧显示三个调用点，点击调用可跳到调用者定义。回到 sum_two，再选计算表达式。选中的表达式会有父子节点卡和精确节点信息。不是读取/写回整张 JSON 图。

现在可以选参数或表达式做静态预览。预览提示“独立运行规则尚未执行”；此时程序不发生变化，审核/提交按钮不可用。这个行为已在真实 HTTP/原CLI 与 Node DOM 合同中验证。真正浏览器的像素和点击测试仍未完成，界面截图暂不提供。

## 5. 真正编辑：明确启用提交
只有自己准备修改该项目时，先用 Ctrl+C 停止只读会话，再启动新的明确编辑会话（使用同一真实 LOC 和当前 PIN 以及新目录）。

```bash
python3 -B "$STUDIO/source_local_studio.py" \
 --bind "$BIND" --locator "$LOC" --local-pin "$PIN" \
 --session-dir "$D/studio-edit" --port 0 --allow-graph-commit
```

重新打开终端实际打印的新地址。

**例一：给函数加一个参数，三个调用一起同步**
1. 选 sum_two，在实际节点列表点那个引用旧端口 a 的表达式；若不确定，查看“精确节点资料”，它是 ref 且 ID 等于上方 a 的 PortID。
2. 参数名称 a1、显示位置 1（从 0 开始）、来源“复制已有参数”，选择 a；勾选同时让选中叶节点绑定新参数。
3. 点预览签名，检查全部三个调用点、新参数配方和静态检查。新增端口的展示位置与原参数的求值顺序不同；旧参数求值不重排，不重复复杂表达式。此操作仅支持原约束允许的有限私有静态调用点。
4. 点“审核当前提案”，再次核对具体变动。最后明确点“提交并运行独立规则”。原 Gate 通过 16 条才会显示新版本 r2；若选择错误的常量 0，实际原规则会拒绝，并保留 r1。若真实业务程序自身规则不同，不保证同一修改能通过。

**例二：直接简化图上的计算**
r2 中选 sum_two 的外层 add，其两个子项为内部 add(a1,b) 和常量 0。选择既有子节点序号 0，点“保留选中的子表达式”，再预览、审核、确认。真正的根 NodeID 保持，不需要手改文字；旧子节点退役、新子节点分配。错误选择 sub 的候选也可静态通过，却会被原业务规则拒绝。正确版本在实际独立练习中成为 r3，原 Gate 16 条通过。此链路的 HTTP 与真实原CLI 已运行；Node DOM 合同实际验证了例一的点击/状态变化及新r2，尚未验证真实浏览器渲染。

注意：只要变更选项，以前的预览/审核就不再有效。票据一次性且有时限。不是任意代码更改都已支持：当前仅有限 i64 私有签名 recipe、既有表达式子树或有限子运算修改；锁定库、动态调用、宿主权限、完整图形IDE功能不在本次范围内。

## 6. 明天继续使用哪个 Pin？
成功提交后，顶部会同时显示新版本和真实后继 Pin 文件名。该名字来自原 Bind CLI 已经写入并由工作台核对过的独占新文件，位于你本次启动时指定的会话目录。你不需要寻找或猜测哪个 Pin 最新。用鼠标选择复制顶部显示的**整个文件名**；保留原 Pin，不覆盖它。若不成功，顶部不会冒出新 Pin。关闭后要继续，使用刚才的会话目录和复制的真实后继文件名。例如，本教程的编辑会话目录是 "$D/studio-edit"：

```bash
# 下面命令等待你粘贴刚才工作台实际显示的整个文件名，再按回车
read -r NEXT_PIN_FILENAME
PIN="$D/studio-edit/$NEXT_PIN_FILENAME"
test -f "$PIN"
"$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
```

请不要粘贴完整网络地址、猜测文件名或使用运行失败生成的文件。只有实际检查通过，才用于下一次会话的新目录。若报 E_STALE，旧 Pin 不能再用；若提示会话停止/发布不确定/do_not_retry，不要重试、手写 Pin、修改 sqlite 或重新审批，请保留该会话原回执并走原工具显式恢复流程。这些规则用来保护真实程序，而不是限制阅读。

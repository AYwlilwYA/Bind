# 第一次使用 Bind：从程序图到第一个程序

**先检查命令：Bash 的 `bind` 是系统内建命令，不是本工具。请用第 0 节设置的实际 `"$BIND"`，不要直接输入裸 `bind`。**

Bind 的程序是一个**带版本的对象图**，不是放在某个文件里的一大段文字。函数是节点，参数和调用之间有稳定连接，每处表达式也有自己的身份。你可以用文字写出最初的图，随后查看图、修改其中的一小处、核对结果，最后接受新版本。

~~~text
        a、b（输入）
             ↓
         判断 a < 0
          ↙     ↘
       返回 b    返回 a + b
             ↓
           结果

独立规则：给出几个输入与正确答案
修改节点 → 预览 → 核对规则 → 提交 → 新版本
~~~

这只是示意图，真正的节点号由 Bind 分配，不是自己写的。初始 .bind 文件是建立图的草案。建立后程序图保存在 program.sqlite 中；workspace.json 指向工程，pin.json 指定已接受的版本。**不要直接修改数据库、Pin 或整张导出的 JSON。** 文本视图是图的可读投影，不是另一个同步源码。

给 AI 的第一步也是如此：先取得真实当前 Pin，查定义 ID（DefID）、节点 ID（NodeID）、输入端口 ID（PortID）及调用关系，读取所需局部；只提出明确的小图修改，预览、核对独立规则，再提交并使用实际返回的新 Pin。不要按普通文件式语言重写整个文件。[AI 操作入口](../AI-START.md) · [机器可读路线](../AI-ROUTES.json)。

**新的本机图操作源码更新：** [函数发现和比较运算符小提交](bind-graph-first-workflow-v2-update/README.zh-CN.md) 已实际验证，使用源码学习入口后可以建立新的练习工程启用功能。原工具范围和新源码候选不同；不要拿新工具直接覆盖已有工程权威。

**新的普通图开发入口及源码学习路线：** [V154 图优先操作指南](bind-graph-first-workflow-v2-update/START-HERE-V154.zh-CN.md)。V154 普通候选已实际通过默认单包图查询、运算符小提交和严格边界规则拒绝；完整正式更新尚待交付核验。只有 GitHub 源码时先按第 6 节学习，再使用第二次源码更新。

[语言速查](../LANGUAGE-REFERENCE.md)：查看 div、mod、变量绑定、while、函数和集合的实际语义，不用猜运算符或查看源代码。

## 0. 先解决命令名冲突

**不要直接输入 bind。Bash 自带同名的 Readline 键盘绑定命令，它不是 Bind 编译器。** 打开 Linux 终端（就是输入命令的窗口），先执行：

~~~bash
type -a bind || true
~~~

如果出现 bind is a shell builtin，这是正常的 Bash 命令，不能用它运行 Bind 程序。下文始终使用实际 Bind 程序的绝对路径，保存为 BIND 变量，再写 "$BIND" 调用它。即使工具返回的 start_command / commit_command 以裸 bind 开头，也只把第一个 bind 替换为 "$BIND"，其余准确参数不动。不要复制裸 bind 命令。

先选择你实际拥有哪种材料：

- 有完整、已取得的 Linux x86-64 工具包：从第 1 节开始。
- 只有 GitHub 源码：直接去第 6 节。当前 GitHub 没有完整可执行安装包。源码 ZIP 不能当作工具包，源码学习路线不是正式安装。
- Windows 原生运行、Android 等其他平台不属于本教程已验证范围。

## 1. 有 V153 工具包：先核验，再运行 Hello

用文件管理器解压工具包，在**解压后的工具包根目录**打开 Bash 终端。以下整个代码块复制执行。若有任何错误，终端可能立即结束，请重新打开，先解决错误，不要继续后面的练习。

~~~bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v153-next/bind"
test -x "$BIND"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
~~~

V153 是工具实现号，语言标准是 Bind 0.1，不是第 153 种语言。核验与 doctor 必须成功，并明确显示你实际拥有的版本（这里应为 V153）。若手中是以前真正完整取得并核验的工具包，可以使用其对应的旧路径：

| 工具包 | BIND 相对 KIT 的路径 |
| --- | --- |
| V151 | bind-public-cli-release-v151-next/bind |
| V150 | bind-public-cli-release-v150-next/bind |
| V149 | bind-public-cli-release-v149-next/bind |
| V148 | bind-public-cli-release-v148-next/bind |
| V147 | bind-public-cli-release-v147-next/bind |
| V146 | bind-public-cli-release-v146-next/bind |

只有确实持有旧版本时才替换上方 BIND 行；如果 doctor 提示已有更新入口，不能倒退到旧入口。核验失败不要修改清单、拼接不同版本或绕过检查。

然后先看看电脑要怎样验证这个练习：

~~~bash
"$BIND" project new --standard bind-0.1 --template hello --describe
~~~

读完示范规则，若你认可它是自己的练习，就建立新的 Hello 工程并运行：

~~~bash
"$BIND" project new --standard bind-0.1 --template hello \
  --directory "$HOME/bind-first-hello" --demo-policy hello-exact-v1
cd "$HOME/bind-first-hello"
"$BIND" project run
~~~

结果中应出现 hello bind。目录若已存在，请换一个全新的名字（创建命令和 cd 同时换）。不要在创建失败后误运行旧工程。

## 2. 自己建立图：写一个小程序

现在另建一个练习目录，不要在工具包里写程序。

~~~bash
mkdir "$HOME/bind-my-first"
cd "$HOME/bind-my-first"
~~~

用普通文本编辑器（不是 Word）新建 main.bind，把下面的内容写进文件：

~~~bind
def main(a: i64, b: i64) -> i64:
    if a < 0:
        return b
    return a + b
~~~

假设 b 是已有数量，a 是新增数量。负数不增加，否则两数相加。main 是函数名，相当于程序图中一个可调用的小盒子；a、b 是输入，i64 表示整数，if 是判断，return 是给出结果。缩进按示例写。

再新建 rules.bind。这里必须独立写出你认为正确的结果，而不是抄程序计算后的答案：

~~~bind
case("negative", a=-2, b=5, expected=5)
case("zero", a=0, b=5, expected=5)
case("one", a=1, b=5, expected=6)
~~~

请 Bind 从草案构造候选程序图和审阅结果（还未接受任何版本）：

~~~bash
"$BIND" project plan --text-source main.bind --rules-text rules.bind \
  --review review.json > plan-result.json
python3 -c 'import json; d=json.load(open("plan-result.json")); print(d["independent_rules_readable"]); print(d["start_command"])'
~~~

上面的 Python 仅把工具原始回执中的规则和下一条命令显示出来，你不需要懂 Python 或修改回执。确认三个答案是自己希望得到的结果；如果不一致就停止。只有确认后才复制刚打印的完整 start_command，开头如为 bind 则换成 "$BIND"，其余参数一字不改。

规则都通过才创建当前程序图和 pin.json，不需要你手写任何图 JSON、库锁或计算审核令牌。初始 main.bind 仍在，但以后修改它不会自动改变已经接受的图。

新建 input.bind，写入：

~~~bind
args(a=1, b=5)
~~~

运行已接受的图：

~~~bash
"$BIND" project run --pin pin.json --args-text input.bind > run-result.json
python3 -c 'import json; print(json.load(open("run-result.json"))["core"]["value"])'
~~~

你应看到 6。至此完成第一个程序，而不是仅复制了一段展示代码。

## 3. 看真正的图，改一个节点，再运行

这一节不修改 main.bind，也不用人工构造编辑 JSON。仍在上一个练习目录中，查看同一个已接受版本的 main 函数：

~~~bash
"$BIND" project graph --pin pin.json
"$BIND" text view --workspace workspace.json --pin pin.json \
  --definition 'App.Local@1::main' --output current.bind
cat current.bind
~~~

App.Local@1::main 是这个练习初始 plan 的默认函数 ID；其他工程请用实际 plan 的 entry 或真实查询得到的函数 ID。current.bind 是图的投影，可以看到参数标记、语句标记。节点清单则会给每个表达式真实 NodeID 和位置：

~~~bash
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request '{"relation":"node-list","definition_id":"App.Local@1::main","max_bytes":65536}' > nodes.json
python3 -c 'import json; d=json.load(open("nodes.json")); print("NodeID    类型    在图中的位置"); [print(n["node_id"],n["kind"],n["path"]) for n in d["nodes"]]'
~~~

这里的 JSON 请求只是查询接口，不是源码。找出比较条件中第二个操作数（数字 0）的表达式。在这个固定小例子中，位置是 ["body",0,"cond","args",1]。下面的命令从刚才真实清单读取唯一对应的 NodeID，不猜造节点号；如果匹配不到唯一节点就停止：

~~~bash
NODE=$(python3 -c 'import json; d=json.load(open("nodes.json")); m=[n for n in d["nodes"] if n["kind"]=="expr" and n["path"]==["body",0,"cond","args",1]]; assert d["next_cursor"] is None and len(m)==1; print(m[0]["node_id"])')
"$BIND" text view --workspace workspace.json --pin pin.json \
  --node-id "$NODE"
~~~

确认这个节点显示的是 0。我们想把 0 改成 1：整数 a=0 时两种判断都返回 b，因此三条规则的答案不变。明确选择这个节点，生成一个修改提案：

~~~bash
"$BIND" text preview --workspace workspace.json --pin pin.json \
  --node-id "$NODE" --value-type i64 --value 1 \
  --request-output change-request.json --receipt compact \
  --full-receipt change-preview-full.json
~~~

预览不是提交：原图和 pin.json 仍然不变。新建的 change-request.json 是工具生成的提案，不用你手写。完整回执中可以查看旧值、新值、真实节点 ID 和 preview_token。确认旧值 0、新值 1 正确后，下面先从该回执取其真实令牌，再运行独立规则和提交（若回执不是成功的待执行候选将停止）。

~~~bash
TOKEN=$(python3 -c 'import json; d=json.load(open("change-preview-full.json")); assert d["ok"] and d["status"]=="checked_candidate_execution_pending"; print(d["preview_token"])')
"$BIND" project commit --pin pin.json --request-file change-request.json \
  --preview-token "$TOKEN" --next-pin pin2.json > commit-result.json
"$BIND" project run --pin pin2.json --args-text input.bind > run2-result.json
python3 -c 'import json; print(json.load(open("run2-result.json"))["core"]["value"])'
~~~

如果原独立规则全部通过并且当前版本没有被其他编辑改变，才会产生第二版 pin2.json，结果仍然是 6。**后续操作使用 pin2.json，旧 pin.json 保留作历史记录。** 不要把提交回执中的 program 字段想当然当成新版本；不同历史命令字段含义不同，使用工具写出的准确新 Pin 文件。

这是图节点查询和修改示例；过去 V144 实际验证过同一个算数程序与从 0 改成 1 的文本投影提交，同一机制的普通节点小提交亦有历史实际验证。本页的旧版组合并未完整重放；V154 新指南另有实际普通图操作验证，不将历史结果冒充该版本测试。

## 4. 文字投影可以怎样编辑？

如果更喜欢文本编辑器，可从当前 Pin 导出一个新文件。**只修改已有的一个相同类型的字面值**，例如把刚才整数常量 1 改回 0。保留文件中的其他字符、节点标记、缩进和末尾换行原样，不要自动格式化。普通投影并非自由源码编辑器。

~~~bash
"$BIND" text view --workspace workspace.json --pin pin2.json \
  --definition 'App.Local@1::main' --output edit.bind
~~~

改完这一处数字后，执行：

~~~bash
"$BIND" text preview --workspace workspace.json --pin pin2.json \
  --definition 'App.Local@1::main' --text-file edit.bind \
  --receipt compact --full-receipt edit-preview-full.json
~~~

核对完整回执和实际 preview_token，再用同一份 edit.bind、同一个 pin2.json、准确令牌提交，另存新文件 pin3.json：

~~~bash
TOKEN=$(python3 -c 'import json; d=json.load(open("edit-preview-full.json")); assert d["ok"]; print(d.get("preview_token") or d["preview"]["preview_token"])')
"$BIND" text commit --workspace workspace.json --pin pin2.json \
  --definition 'App.Local@1::main' --text-file edit.bind --preview-token "$TOKEN" \
  --next-pin pin3.json --receipt compact --full-receipt edit-commit-full.json
~~~

成功确认新 Pin 才运行 pin3.json；如果某个输出文件已存在，换全新的名字，不覆盖。原完整回执会保存起来，不必每次在终端看一大段 JSON。--receipt compact 只用于这些支持它的文本预览与提交命令，不是所有命令的通用参数。

当前普通和普通 source-local 文本投影不能自由改运算符（例如 < 改成 <=）、函数结构或多处文字；旧入口仅改变末尾换行也可能被拒绝；V145 第二次源码更新与 V154 候选允许末尾 LF 差异。遇到这种请求请停止，不要猜 JSON 或绕过检查。部分结构编辑有独立的图操作入口，[图形工作台](bind-v142-real-browser-graph-clipboard/README-GUI.zh-CN.md)展示了已验证的复制、连接和有界删除等路径；并不代表当前已支持任意运算符、任意结构修改。AI 在执行之前应查看真实当前能力：
~~~bash
"$BIND" project doctor --workspace workspace.json --pin pin3.json
~~~
如果没有生成 pin3.json，改用上次真实接受且当前的 Pin，不猜文件名或旧版本。

## 5. 失败怎么办？

| 屏幕显示 | 应该怎么做 |
| --- | --- |
| Bash 的 bind 帮助或 Readline 错误 | 不是 Bind 编译器。用第 0 节核验过的 "$BIND"。 |
| E_EDIT | 这次图修改超出入口允许范围，或文本其他字符变了。重新从当前版本导出；不能把任意结构编辑当成单值编辑。 |
| E_VALIDATOR | 候选未满足至少一条独立规则。查看实际出错案例，规则不应为迁就错误实现而改变。 |
| E_STALE | 当前版本、节点或预览已经变化；重新查询实际当前 Pin 后再准备提案，不重试旧提案。 |
| E_TYPE | 输入或修改类型不对，先查看实际端口与节点类型。 |
| UNKNOWN 或超时 | 尚无充分证据断定成败；超时也不意味着没有发生写操作。停止，检查实际当前状态，不盲重试。 |

如收到 E_PIN_PUBLISH_AFTER_COMMIT 且明确 committed:true，说明图已经提交，只是新 Pin 文件未能写出。保留原回执，不要再次提交。在同一普通安装工程中可以通过 "$BIND" project current-pin --output recovered-pin.json 读取**实际此刻**接受的 Pin（新文件，不覆盖），核对它是否就是刚才提交的版本；如果另有新提交，不把后来版本冒充这次。

[当前工具和路径](../CURRENT-TOOLS.md) · [AI 操作入口](../AI-START.md) · [开发记录与详细验证边界](../DEVELOPMENT-HISTORY.md)。

## 6. 只有 GitHub 源码：先走本机学习路线

当前公开仓库不提供完整的预编译安装包。这条独立路线只建立自己的源码学习项目，不能冒充 V153 正式安装，也不能拿它替换已有工作区的核心或 Pin。Linux x86-64、Python 3.11+、Git、GCC/G++、make、patch、sh、zlib 开发文件和静态库要事先准备好；编译过程建议另有至少 2 GiB 磁盘空间和 4 GiB RAM。不同系统的依赖安装不在此教程的实际验证范围内。

在 Linux 终端复制以下整块命令（bind-public 和 bind-learning 都必须是尚不存在的目录）：

~~~bash
set -eu
cd "$HOME"
git clone https://github.com/AYwlilwYA/Bind.git bind-public
cd "$HOME/bind-public/v24/bind-source-local-bootstrap-draft"
printf '%s  %s\n' \
  90377c487126c86c3defff1525c6d4efc125b27f44d81d2b2d59584f9ddfe000 bootstrap_bind.py \
  6f6d0693249c8e24951baf4c5a862905098c9504d1ff884354820b09b54a96ec BOOTSTRAP-SOURCES.json | sha256sum -c -
python3 -I -S -B bootstrap_bind.py \
  --checkout "$HOME/bind-public" --directory "$HOME/bind-learning" \
  --cc /usr/bin/gcc --cxx /usr/bin/g++
~~~

任何一步失败先停。脚本先核对精确公开源码，再构建本机核心；它会显示两条独立示范规则，只有你读完并输入 ACCEPT 才会建自己的新练习图并执行。成功后应看到 Hello, Bind!。这表示实际执行了返回文字的纯函数。不是安装了较新的正式工具包，也没有自动接受其他项目的规则。

如果只想取出和核验公共源码而**不编译和运行**，学习脚本可使用 --materialize-only（另选全新的输出目录）。它不会产生已接受项目。

如果完整学习脚本已经成功建立图，实际工具程序在 bind-learning/source/bind-public-cli-release-v145-next/bind，这个路径是学习投影内部的源文件版本，不等于当前正式 V153。它使用自己的本机 locator 和 Pin，不能用第 1 至 5 节的普通安装工作区命令直接替代。

继续使用真实本机图，先设定准确路径，再运行：

~~~bash
export LEARN="$HOME/bind-learning"
export BIND="$LEARN/source/bind-public-cli-release-v145-next/bind"
export LOCATOR="$LEARN/work/project/locator.json"
export PIN="$LEARN/work/project/pin.json"
export PYTHONDONTWRITEBYTECODE=1
cd "$LEARN/work"
"$BIND" project source-local run --locator "$LOCATOR" --local-pin "$PIN" \
  --args-text "$LEARN/work/args.bind"
~~~

本机图接下来的查询和小修改使用同一 locator / 当前 local-pin，见 [本机编辑教程](bind-v117-source-local-text-edit/README.md)（历史实测、将其中裸 bind 换成 "$BIND"）。普通本机文本投影的单值变化与任意结构变化必须区别。进一步的编译、库依赖条件及完整验证范围见 [公开源码学习说明](bind-source-local-bootstrap-draft/README.zh-CN.md)。已实际从全新公开完整 Git 克隆（cd265cb4）使用 GCC 14.2 运行上述源码脚本，明确审阅两条练习规则后返回 Hello, Bind!；已有精确对象库还验证过两库工程。并非正式 V153 安装。

### 用新建的本机图完成一次真正的节点提交

这不是上面的 Hello 工程（它没有可改的整数常量）。新建独立练习目录，复用刚刚得到的本机核心。先在新目录写第 2 节的 main.bind、rules.bind，再执行：

~~~bash
set -eu
export P="$LEARN/work/my-first-graph"
mkdir "$P"
cd "$P"
~~~

写好第 2 节的两个草案文件后，继续以下命令；原构建证明和库目录都来自实际成功的学习脚本。

~~~bash
A="$LEARN/work/local-core/attestation.json"
H=$(sha256sum "$A" | cut -d' ' -f1)
"$BIND" project source-local plan --text-source "$P/main.bind" --rules-text "$P/rules.bind" \
  --library-dir "$LEARN/work/libraries" --attestation "$A" --attestation-sha256 "$H" \
  --review "$P/review.json" --directory "$P/accepted" > "$P/plan.json"
python3 -c 'import json; d=json.load(open("plan.json")); print(d["entry"]); print(d["independent_rules_readable"])'
~~~

确认规则确实是第 2 节的三个独立答案后，以下才是接受该练习的命令。不要在未审阅的实际业务工程中照搬批准动作。

~~~bash
H=$(python3 -c 'import json; print(json.load(open("plan.json"))["review_sha256"])')
"$BIND" project source-local start --review "$P/review.json" --accept-reviewed-rules \
  --review-sha256 "$H" --directory "$P/accepted" > start.json
LOC="$P/accepted/locator.json"
PIN="$P/accepted/pin.json"
~~~

以后不再改 main.bind；向已接受图查当前函数和节点。下面程序从真实 plan 中读函数 ID，再请求其局部节点清单、查条件的常量节点（不预设节点编号）。

~~~bash
python3 - <<'PY'
import json
p=json.load(open("plan.json"))
with open("query.json","x") as f:
    json.dump({"relation":"node-list","definition_id":p["entry"],"cursor":0,"max_bytes":8192},f)
PY
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file query.json > nodes.json
python3 - <<'PY'
import json
p=json.load(open("nodes.json"))
n=[n for n in p["nodes"] if n["path"]==["body",0,"cond","args",1]]
assert p["next_cursor"] is None and len(n)==1
with open("node-query.json","x") as f:
    json.dump({"relation":"node","node_id":n[0]["node_id"],"max_bytes":8192},f)
PY
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" --request-file node-query.json > node.json
python3 - <<'PY'
import json
n=json.load(open("node.json"))["node"]
print(n["node_id"],n["value"])
assert n["value"]=={"op":"const","value":0}
with open("edit.json","x") as f:
    json.dump({"op":"standard_replace_leaf_v1","node_id":n["node_id"],"old_node_sha":n["node_sha"],"value":{"op":"const","value":1}},f)
PY
"$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" --request-file edit.json > preview.json
python3 -c 'import json; p=json.load(open("preview.json"))["preview"]; print(p["status"]); print(p["change"])'
~~~

这是修改一个真实节点的提案；没有重写文本或整张图。检查实际变化是 0→1，预览为待执行候选而非已接受版本。明确接受本次练习修改后：

~~~bash
T=$(python3 -c 'import json; print(json.load(open("preview.json"))["preview"]["preview_token"])')
"$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" --request-file edit.json \
  --preview-token "$T" --next-pin "$P/pin2.json" > commit.json
printf '%s\n' 'args(a=1, b=5)' > input.bind
"$BIND" project source-local run --locator "$LOC" --local-pin "$P/pin2.json" --args-text input.bind > run.json
python3 -c 'import json; print(json.load(open("run.json"))["core"]["value"])'
~~~

输出 6。已经接受新版本，后续使用 pin2.json 而非旧 PIN。以上核心操作在一次真正全新公开完整 Git 克隆的固定 V145 源码学习工具（GCC 14.2）上实际成功：12 个稳定节点、0→1 提交第 2 版、旧 Pin 被 E_STALE 拒绝；将同节点 1→2 会使 one 规则失败，原 commit 返回 E_VALIDATOR、没有生成 pin3，已接受第 2 版仍返回 6。此处只证明这个实际小例子，不是任意结构编辑或 V153 正式安装验收。

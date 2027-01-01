# 第一次使用 Bind：从零建立程序图

> Bind 0.1 · V159。程序本体是图，不是文件。**只有 GitHub 源码，请直接去[第6节](#6-只有-github-源码先走本机学习路线)**；有实际核验 V159 工具包，按第0节开始。延续普通图开发、静态流程和原 MapPatch 库；新增普通已接受有界 i64 图的直接 LLVM 优化目标；先以实际匹配收据核对。安装身份与本次实际验证范围请以匹配的版本收据为准，不是成熟通用语言承诺。

## 0. 先确认你使用的是真正的 Bind

**Bash 自带名为 bind 的键盘设置命令，它和 Bind 语言无关。** 在 Linux x86-64 终端执行：

~~~bash
type -a bind || true
~~~

看到 `bind is a shell builtin` 是正常的。从工具包根目录执行：

~~~bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v159-next/bind"
test -x "$BIND"
python3 -I -S -B "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
~~~

核验全部成功，doctor 明确显示对应版本后才继续。不要修改核验文件。始终用绝对路径或 `"$BIND"` 运行，不能用裸 bind。工具显示的 start_command / commit_command 若首词为裸 bind，只把首词换成 `"$BIND"`；如首词已经是绝对可执行路径，确认它是同一个 BIND 后原样使用。其余参数保持原样，决不把工具生成的字符串不经阅读直接 eval。

如果你只有 GitHub 源码，而非已核验的独立 Linux 工具包，请阅读[公开源码学习路线](bind-source-local-bootstrap-draft/README.zh-CN.md)。源码路线不是正式安装、不能替换安装核心。

## 1. 先认识图：不是给 AI 一堆文件

Bind 程序是由函数、输入端口、表达式节点、关系组成的对象图；程序被接受后保存为带版本的程序图。可读文字只是图的草案或投影。就像拼积木，结构已经存在，下一步查出具体积木，换一块，而不是重新抄整个程序。

~~~text
      x（整数输入）
             │
   ┌─────────▼─────────┐
   │ 判断 x < 0        │ 比较节点（自己的稳定身份）
   └─────────┬─────────┘
             ▼
         true / false
~~~

程序建立后，`program.sqlite` 保存权威图，`workspace.json` 定位工程，`pin.json` 指明当前已接受的版本。有了新版 Pin，就用新版查图、编辑和运行。**不要直接编辑数据库、Pin、整张 JSON，也不要通过重写初始文本来覆盖图。** AI 同样先查当前 Pin、DefID（定义身份）、NodeID（节点身份）、PortID（端口身份）和必要的局部调用关系，得到真实 ID 后才做增量修改。

每次修改按同一条路线：

~~~text
查询当前图 → 选择节点 → 建修改提案 → 预览 → 独立规则 → 提交 → 新 Pin
~~~

预览不会修改程序；只有原规则运行通过并且当前版本未被其他人更新，图才会被接受。规则是你独立给出的正确要求，不是根据代码实际输出反抄出来的测试。

## 2. 第一个程序：原样返回一句话

另外新建工程目录。若目录存在，请换全新名字。

~~~bash
mkdir "$HOME/bind-first"
cd "$HOME/bind-first"
cat > main.bind <<'EOF'
def main(message: text) -> text:
    return message
EOF
cat > rules.bind <<'EOF'
case("greeting", message="Hello, Bind!", expected="Hello, Bind!")
case("empty", message="", expected="")
EOF
"$BIND" project plan --text-source main.bind --rules-text rules.bind \
  --review review.json > plan-result.json
python3 -c 'import json; d=json.load(open("plan-result.json")); print(d["independent_rules_readable"]); print(d["start_command"])'
~~~

第一段程序表示：有一个叫 main 的函数，它接受一段 text（文字），再 return（返回）这段文字。缩进表示函数里的操作。第二段是独立正确答案：返回输入的问候语，输入空文字就返回空文字。

上面的 Python 只帮助打印工具回执，不要求你会 Python。读完实际显示的两条规则，确认它们就是你要的练习，才复制真实 start_command 执行。首词按第 0 节检查。

原独立规则全部通过才产生已接受的图和 pin.json。随后：

~~~bash
cat > input.bind <<'EOF'
args(message="Hello, Bind!")
EOF
"$BIND" project run --pin pin.json --args-text input.bind > run-result.json
python3 -c 'import json; print(json.load(open("run-result.json"))["core"]["value"])'
~~~

你应该得到 `Hello, Bind!`。这是实际执行的输入→返回程序，不是声称已经进行操作系统终端打印编程。

## 3. 自己做一个比较程序

在新目录中构造程序。这里不使用外部库，不选择专项编辑配置。

~~~bash
mkdir "$HOME/bind-compare"
cd "$HOME/bind-compare"
cat > main.bind <<'EOF'
def main(x: i64) -> bool:
    return x < 0
EOF
cat > rules.bind <<'EOF'
case("negative", x=-1, expected=True)
case("positive", x=1, expected=False)
EOF
"$BIND" project plan --text-source main.bind --rules-text rules.bind \
  --review review.json > plan-result.json
python3 -c 'import json; d=json.load(open("plan-result.json")); print(d["independent_rules_readable"]); print(d["start_command"])'
~~~

i64 表示整数，bool 表示真或假，< 表示小于。在可读草案和独立规则里，布尔字面值写为 True / False（JSON 回执显示 true / false）。独立规则只要求 -1 返回 true、1 返回 false。0 的结果没有在规则中确定；我们将特意在下一节探索这个边界。**在真正业务中要把有明确要求的边界提前写入独立规则。** 只有你认可这个练习的两条有限规则，才执行真实 start_command。

建立成功后，用 0 运行一次：

~~~bash
printf '%s\n' 'args(x=0)' > input.bind
"$BIND" project run --pin pin.json --args-text input.bind > before.json
python3 -c 'import json; print(json.load(open("before.json"))["core"]["value"])'
~~~

预期是 Python 打印的 False（即 Bind 的 false）。

## 4. 从图中找出比较节点，而不是编辑源码文件

> 以下为 V157 的普通图编辑入口。只在实际工具返回支持时使用；每一步以真实回执为准。

仍在 bind-compare 目录中，查当前图的定义列表，再展开真正的 main：

~~~bash
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request '{"relation":"standard-definitions","max_bytes":8192}' > defs.json
python3 -c 'import json; d=json.load(open("defs.json")); print(d["entry"]); print(d["definitions"])'
DEF=$(python3 -c 'import json; d=json.load(open("defs.json")); assert d["ok"] and d["next_cursor"] is None; print(d["entry"])')
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request "$(python3 -c 'import sys,json; print(json.dumps({"relation":"node-list","definition_id":sys.argv[1],"max_bytes":8192}))' "$DEF")" > nodes.json
python3 -c 'import json; d=json.load(open("nodes.json")); assert d["ok"] and d["next_cursor"] is None; [print(n["node_id"],n["kind"],n["path"]) for n in d["nodes"]]'
~~~

对于本例，比较表达式是 return 的 value，路径为 `["body",0,"value"]`；路径只是定位说明，最终修改必须使用查询得到的真实稳定 NodeID。下面只在返回唯一匹配时继续：

~~~bash
NODE=$(python3 -c 'import json; d=json.load(open("nodes.json")); m=[n for n in d["nodes"] if n["kind"]=="expr" and n["path"]==["body",0,"value"]]; assert len(m)==1; print(m[0]["node_id"])')
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request "$(python3 -c 'import sys,json; print(json.dumps({"relation":"node","node_id":sys.argv[1]}))' "$NODE")" > node.json
cat node.json
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request "$(python3 -c 'import sys,json; print(json.dumps({"relation":"standard-edit-options","node_id":sys.argv[1]}))' "$NODE")" > options.json
cat options.json
~~~

确认这个节点是你要改的 x < 0，而且 options.json 中 `operator_edit_supported` 是 true，当前运算符是 lt（<），允许改为 le（<=）。如果拒绝、没有找到唯一节点，或实际能力不支持，停下；不能靠猜 NodeID、修改 workspace 配置、拼装整图等绕过去。

## 5. 将小于改成小于等于：提案、预览、提交

本例只把实际返回的 request_template 中 new_operator 设为 le；其他字段（真实 NodeID、当前节点指纹等）不改。JSON 只是工具调用的局部指令，不是源码文件。

~~~bash
python3 -c 'import json; d=json.load(open("options.json")); assert d["ok"] and d["operator_edit_supported"] and d["current_operator"]=="lt" and "le" in d["allowed_operators"]; req=d["request_template"]; req["new_operator"]="le"; json.dump(req,open("change.json","x"),ensure_ascii=False)'
"$BIND" project preview --pin pin.json --request-file change.json > preview.json
python3 -c 'import json; d=json.load(open("preview.json")); print(d["preview"]["change"]); print(d["preview"]["status"])'
~~~

检查实际预览：旧运算符 lt、新运算符 le，节点身份和操作数顺序不变，没有新增或删除节点，状态为 checked_candidate_execution_pending。此时原图未变，业务规则还未运行，不能称修改通过。

仅当确认这次修改就是自己的意图时提交：

~~~bash
TOKEN=$(python3 -c 'import json; d=json.load(open("preview.json")); assert d["ok"] and d["preview"]["status"]=="checked_candidate_execution_pending"; c=d["preview"]["change"]; assert c["old_operator"]=="lt" and c["new_operator"]=="le" and c["preserved_node_identity"] and c["operand_order_unchanged"]; print(d["preview"]["preview_token"])')
"$BIND" project commit --pin pin.json --request-file change.json \
  --preview-token "$TOKEN" --next-pin pin2.json > commit-result.json
test -s pin2.json
"$BIND" project run --pin pin2.json --args-text input.bind > after.json
python3 -c 'import json; print(json.load(open("after.json"))["core"]["value"])'
~~~

预期应看到 True。真正成功才使用新的 pin2.json，旧 pin.json 只是历史记录。若规则拒绝或版本过期，绝不能伪造新 Pin；先查实际当前状态。这个例子只有两条规则，因此即使两条全通过也不表示所有输入被证明。

如果另建工程并预先把 0 应返回 false 写为第三条独立规则，同一次 < → <= 修改必须被拒绝，原图应保持不变。不要为迁就新代码而删改规则。

## 接下来怎么做

- 用真实 `"$BIND" project guide --topic start`、`--topic library` 和 `--topic graph` 查看当前工具实际提供的入口；若遇到错误不要猜命令。
- 要了解库及参数类型，先查工具可用库目录和签名，再决定怎么连图；参考[外部语言参考](../LANGUAGE-REFERENCE.md)。
- 文本投影的单个同型字面值编辑与图比较节点修改是两条不同入口。不能把新增入口想成任意代码块或运算符都能改。普通图运算修改的范围为单包自有定义（或已锁库工程的自有定义）中，操作数为有限直接 i64 形参/常量的二元比较；保持操作数及其它结构不变。
- AI 应阅读[图操作起点](../AI-START.md)，不自行扫描编译器源码来猜每个接口。

| 报错 | 怎么做 |
| --- | --- |
| Bash bind / Readline | 用真实绝对 BIND。 |
| E_EDIT / E_SCOPE | 当前入口不允许这个操作；查实际能力，停止越界修改。 |
| E_TYPE | 检查真实类型。 |
| E_STALE | 当前版本或指纹已变。查真实当前 Pin，重新准备提案。 |
| E_VALIDATOR | 独立规则未通过；修正提案，不篡改规则。 |
| UNKNOWN / 超时 | 尚不确定结果；查实际当前状态，不盲重试。 |

如果收到 E_PIN_PUBLISH_AFTER_COMMIT 且明确 committed:true，图已提交但新 Pin 文件未写出。保留回执，不再次提交；使用真实 `"$BIND" project current-pin --output recovered-pin.json` 查询此刻已接受 Pin，并核对是否确为此次提交，而不是后来别的版本。输出名称应当新建，不覆盖文件。

对本机源码学习工作区，V157 同源码的 source-local impact 可在提交前只读试验修改在未被现有规则覆盖的输入上的效果。独立参照由你提供，不能将差异自动当成错误。详见[AI 操作指引](../AI-START.md)。普通运行、可选原生编译、源代码转换和研究功能不是同一能力。本教程不承诺任意系统、任意 C 库、任意图结构修改、完整编译器优化或所有业务正确。

## 进阶：普通图开发

普通工程的已接受图上，可以查询工具实际提供的开发操作，不需要打开整个 SQLite 或 JSON，也不需要猜编辑命令。仍用真实 `"$BIND"`、正处于当前版本的 Pin。以下请求需要当前普通默认 GraphMove 单包范围：

```bash
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin2.json \
  --request '{"relation":"standard-development-capabilities","max_bytes":12288}'
```

列表是原实际规划器的有限操作与适用范围，不是所有操作均对当前节点合法。查到实际 NodeID 后，把它填写到请求的 node_id 字段：

```json
{"relation":"standard-development-options","node_id":"<实际NodeID>","max_bytes":12288}
```

使用该查询真正返回的 request template，按当前操作明确提供新的合法表达式或语句、原节点指纹。通用表达式替换会保留被选根节点身份、明确退休被替换子树原后代 ID，给新后代分配新 ID；不根据相同文字猜旧节点关系。原类型检查和 Gate/CAS 仍必须通过。不能任意修改外部定义、绕过版本或者伪造新 Pin。

已有图的语句插入、删除、函数及签名操作也从该能力查询找到真实请求与范围。预览不执行业务用例，实际提交需原验证。查看工具返回的实际字段，不盲目复制占位符。

## 进阶：提交前查影响

在已接受的当前普通默认纯同步静态标量单包工程，选择一个支持的同型常量或比较运算符修改，先生成真实 edit.json，再执行：

```bash
"$BIND" project impact --pin pin2.json --request-file edit.json --cases-file cases.json > impact.json
```

cases.json 由你提供实际端口与独立预期，例如一个独立报价规则认为40件档位2应为3720，则可以这样表达：

```json
{"cases":[{"args":{"qty":40,"tier":2},"expected":3720,"reference":"independent quotation rule"},{"args":{"qty":20,"tier":2}}]}
```

没有独立参照的变化只能标记 UNKNOWN，不自动当成错误。原已批准有限规则可能未覆盖该输入；影响分析不会修改程序、规则、Pin 或批准，不证明全部输入，也不自动提交。该入口范围有限，不是任意表达式或者多包工程的普适观测。以实际结果与支持信息为准。

首次新建时，如果真实独立 Gate 拒绝，工具只有确认本次私有数据库未接受、清理实际成功，才提示安全重新审阅及同目录重试。原文件、已接受数据库和不确定结果保留；状态不确定则停止，不盲重试。

## 进阶：自动静态流程图

当前普通默认 GraphMove 已接受的工程，按实际当前 Pin 使用：

```bash
"$BIND" project flow --pin pin2.json
```

这是原实际 checker 和独立 checked IR 推导的**静态可能路径**，不是现场执行轨迹，不会自动批准目标。若要展开某个真正的定义，从普通查询得到实际 DefID，替换下方占位符：

```bash
"$BIND" project flow --pin pin2.json --definition "$DEF" --output flow.dot
```

查看返回的静态 outline，或使用 Graphviz 打开刚生成的 flow.dot。输出必须是新文件；SVG 需要实际本机渲染器，支持时可选新的 flow.svg。稳定调用 NodeID/PortID 来自原图真正的调用来源，分支可能路径不能凭此冒充实际因果顺序。实际业务流程目标由独立规则/目标另行定义和批准，不从实现反抄。

## 进阶：批量不可变 Map 更新

标准库的新 MapPatch 目录项沿用原 Bind.Data.MapPatch@1 泛型 apply[T]，不新增语言原语或另造专用库存库。使用当前实际库查找入口核对目录和精确签名。单键更新仍可直接用 put。泛型库的单文件可读 use 支持明确闭合类型参数，按下一节实际用法；多文件入口仍不声称支持泛型 use。库操作不改变原 Map，比较旧值不符时整批错误不产生部分值；独立业务规则仍须指定。

## 进阶：使用泛型库

原 MapPatch 同一个公共库已安装。不要为每一种数据结构复制一个公共库。明确告诉原泛型函数本次 T 的类型，再使用其真实端口：

```python
use("Bind.Data.MapPatch@1::apply", "patch", {"T": "i64"})

def main(base: Param("patch", "base"), changes: Param("patch", "changes")) -> Returns("patch"):
    return patch(base=base, changes=changes)
```

这是新建单文件应用草案；工具从准确锁定的原公共库签名生成应用内部的真实私有适配函数，将实际命名输入连接到原泛型 apply。它不是新的标准库、伪造签名或编译器内建指令。原检查器必须实际验证具体类型，独立 Gate 仍必需。T 必须完整、闭合且在输入类型中出现，不允许 Any、错名、漏名或仅返回类型泛型；多文件泛型 use 仍不在本路线承诺范围。

## 进阶：分支探索和自动修复不是自动批准

独立目标与实际代码隔离。当前特定 typed-match 路线能在明确有限输入域、已有独立规则和显式探索预算的条件下寻找额外输入见证；不探索是默认，每次探索均有明确上限。新见证只说明实际观察，未提供独立预期的结果 UNKNOWN，不能自动写入业务规则。

原有限相邻调用顺序修复器可在严格已支持的同一被调用函数、两个相邻绑定调用、独立批准顺序目标条件下，提出唯一候选稳定移动请求，重新执行原全部独立规则并验证实际 Source/IR 生命周期。无法区分时不提出修复。修复是新提案，不是自动提交，也不是任意逻辑错误自动修复。用实际 goal analyze / repair 的能力导航选择适用范围；实际目标须由独立意图定义，而非从实现反抄。 


## 6. 只有 GitHub 源码：先走本机学习路线

当前公开仓库不提供完整的预编译安装包。这条独立路线只建立自己的源码学习项目，不能冒充 V157 正式安装，也不能拿它替换已有工作区的核心或 Pin。Linux x86-64、Python 3.11+、Git、GCC/G++、make、patch、sh、zlib 开发文件和静态库要事先准备好；编译过程建议另有至少 2 GiB 磁盘空间和 4 GiB RAM。不同系统的依赖安装不在此教程的实际验证范围内。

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

如果完整学习脚本已经成功建立图，实际工具程序在 bind-learning/source/bind-public-cli-release-v145-next/bind，这个路径是学习投影内部的源文件版本，不等于当前正式 V157。它使用自己的本机 locator 和 Pin，不能用前文普通安装工作区命令直接替代。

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

本机图接下来的查询和小修改使用同一 locator / 当前 local-pin，见 [本机编辑教程](bind-v117-source-local-text-edit/README.md)（历史实测、将其中裸 bind 换成 "$BIND"）。普通本机文本投影的单值变化与任意结构变化必须区别。进一步的编译、库依赖条件及完整验证范围见 [公开源码学习说明](bind-source-local-bootstrap-draft/README.zh-CN.md)。已实际从全新公开完整 Git 克隆（cd265cb4）使用 GCC 14.2 运行上述源码脚本，明确审阅两条练习规则后返回 Hello, Bind!；已有精确对象库还验证过两库工程。并非正式 V157 安装。

### 用新建的本机图完成一次真正的节点提交

这不是上面的 Hello 工程（它没有可改的整数常量）。新建独立练习目录，复用刚刚得到的本机核心。先安装已验证的图优先源码更新，再用新 CLI 建自己的练习（不覆盖旧工程）：

~~~bash
cd "$HOME/bind-public/v24/bind-graph-first-workflow-v2-update"
python3 -I -S -B apply_source_update.py --source "$LEARN/source" --output "$LEARN/source-graph-first-v2"
export BIND="$LEARN/source-graph-first-v2/bind-public-cli-release-v145-next/bind"
~~~

接着：

~~~bash
set -eu
export P="$LEARN/work/my-first-graph"
mkdir "$P"
cd "$P"
~~~

先写两个小草案。main 接受 a 和 b 两个整数：如果 a 小于 0 返回 b，否则返回 a+b；三条独立规则是手工提供的正确答案。

~~~bash
cat > main.bind <<'EOF'
def main(a: i64, b: i64) -> i64:
    if a < 0:
        return b
    return a + b
EOF
cat > rules.bind <<'EOF'
case("negative", a=-2, b=5, expected=5)
case("zero", a=0, b=5, expected=5)
case("one", a=1, b=5, expected=6)
EOF
~~~

原构建证明和库目录来自实际成功的学习脚本。继续：

~~~bash
A="$LEARN/work/local-core/attestation.json"
H=$(sha256sum "$A" | cut -d' ' -f1)
"$BIND" project source-local plan --text-source "$P/main.bind" --rules-text "$P/rules.bind" \
  --library-dir "$LEARN/work/libraries" --attestation "$A" --attestation-sha256 "$H" \
  --review "$P/review.json" --directory "$P/accepted" > "$P/plan.json"
python3 -c 'import json; d=json.load(open("plan.json")); print(d["entry"]); print(d["independent_rules_readable"])'
~~~

确认规则确实是以上三个独立答案后，以下才是接受该练习的命令。不要在未审阅的实际业务工程中照搬批准动作。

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

输出 6。已经接受新版本，后续使用 pin2.json 而非旧 PIN。以上核心操作在一次真正全新公开完整 Git 克隆的固定 V145 源码学习工具（GCC 14.2）上实际成功：12 个稳定节点、0→1 提交第 2 版、旧 Pin 被 E_STALE 拒绝；将同节点 1→2 会使 one 规则失败，原 commit 返回 E_VALIDATOR、没有生成 pin3，已接受第 2 版仍返回 6。此处只证明这个实际小例子，不是任意结构编辑或 V157 正式安装验收。

## 13. 已接受程序图直接编译供 C 使用

已有真实 V158 工具包时，[从已接受图直接生成原生库](bind-v158-accepted-native-product/README.zh-CN.md)；完整步骤和限制见 [V158 用户教程](bind-v158-accepted-native-product/START-HERE-V158.zh-CN.md)。不导出/重写整张图，不生成业务 C 源码。

## 14. 已接受普通图的五级 LLVM 优化

实际所持 V159 工具包可按 [普通图真实优化用法](bind-v159-ordinary-llvm-update/README.zh-CN.md) 使用；不改程序图，不生成业务 C 源码。原支持范围以实际匹配收据为准。

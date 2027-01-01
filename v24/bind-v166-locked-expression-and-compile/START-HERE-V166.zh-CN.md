# 第一次使用 Bind：从零建立程序图

> Bind 0.1 · V166。程序本体是图，不是文件。只有 GitHub 源码，请先走[公开本机构建学习](https://github.com/AYwlilwYA/Bind/blob/main/v24/bind-v165-public-source-learning/README.zh-CN.md)；有实际核验的 V166 工具包，从第0节开始。当前能力仍有限，以匹配的收据和实际工具为准。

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
export BIND="$KIT/bind-public-cli-release-v166-next/bind"
test -x "$BIND"
python3 -I -S -B "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
~~~

核验全部成功，doctor 明确显示对应版本后才继续。不要修改核验文件。始终用绝对路径或 `"$BIND"` 运行，不能用裸 bind。工具显示的 start_command / commit_command 若首词为裸 bind，只把首词换成 `"$BIND"`；如首词已经是绝对可执行路径，确认它是同一个 BIND 后原样使用。其余参数保持原样，决不把工具生成的字符串不经阅读直接 eval。

如果你只有 GitHub 源码，而非已核验的独立 Linux 工具包，请阅读[公开源码学习路线](https://github.com/AYwlilwYA/Bind/blob/main/v24/bind-v165-public-source-learning/README.zh-CN.md)。源码路线不是正式安装、不能替换安装核心。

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

> 以下为 V166 中保留的普通图编辑入口。只在实际工具返回支持时使用；每一步以真实回执为准。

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

## 6. 接下来怎么做

- 用真实 `"$BIND" project guide --topic start`、`--topic library` 和 `--topic graph` 查看当前工具实际提供的入口；若遇到错误不要猜命令。
- 要了解库及参数类型，先查工具可用库目录和签名，再决定怎么连图；参考[外部语言参考](https://github.com/AYwlilwYA/Bind/blob/main/LANGUAGE-REFERENCE.md)。
- 文本投影的单个同型字面值编辑与图比较节点修改是两条不同入口。不能把新增入口想成任意代码块或运算符都能改。普通图运算修改的范围为单包自有定义（或已锁库工程的自有定义）中，操作数为有限直接 i64 形参/常量的二元比较；保持操作数及其它结构不变。
- AI 应阅读[图操作起点](https://github.com/AYwlilwYA/Bind/blob/main/AI-START.md)，不自行扫描编译器源码来猜每个接口。

| 报错 | 怎么做 |
| --- | --- |
| Bash bind / Readline | 用真实绝对 BIND。 |
| E_EDIT / E_SCOPE | 当前入口不允许这个操作；查实际能力，停止越界修改。 |
| E_TYPE | 检查真实类型。 |
| E_STALE | 当前版本或指纹已变。查真实当前 Pin，重新准备提案。 |
| E_VALIDATOR | 独立规则未通过；修正提案，不篡改规则。 |
| UNKNOWN / 超时 | 尚不确定结果；查实际当前状态，不盲重试。 |

如果收到 E_PIN_PUBLISH_AFTER_COMMIT 且明确 committed:true，图已提交但新 Pin 文件未写出。保留回执，不再次提交；使用真实 `"$BIND" project current-pin --output recovered-pin.json` 查询此刻已接受 Pin，并核对是否确为此次提交，而不是后来别的版本。输出名称应当新建，不覆盖文件。

对支持 source-local impact 的本机源码学习工作区，先查实际工具能力，再在提交前只读试验修改在未被现有规则覆盖的输入上的效果；不要把这一能力默认归于每一种公开学习版。独立参照由你提供，不能将差异自动当成错误。详见[AI 操作指引](https://github.com/AYwlilwYA/Bind/blob/main/AI-START.md)。普通运行、可选原生编译、源代码转换和研究功能不是同一能力。本教程不承诺任意系统、任意 C 库、任意图结构修改、完整编译器优化或所有业务正确。

## 7. 从一个判断发展成日常图开发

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

## 8. 测试通过还是可能错：提交前查影响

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

## 9. 图如何生成：从真正的程序图查看静态可能路径

当前普通默认 GraphMove 已接受的工程，按实际当前 Pin 使用：

```bash
"$BIND" project flow --pin pin2.json
```

这是原实际 checker 和独立 checked IR 推导的**静态可能路径**，不是现场执行轨迹，不会自动批准目标。若要展开某个真正的定义，从普通查询得到实际 DefID，替换下方占位符：

```bash
"$BIND" project flow --pin pin2.json --definition "$DEF" --output flow.dot
```

查看返回的静态 outline，或使用 Graphviz 打开刚生成的 flow.dot。输出必须是新文件；SVG 需要实际本机渲染器，支持时可选新的 flow.svg。稳定调用 NodeID/PortID 来自原图真正的调用来源，分支可能路径不能凭此冒充实际因果顺序。实际业务流程目标由独立规则/目标另行定义和批准，不从实现反抄。

## 10. 批量不可变 Map 更新

标准库的新 MapPatch 目录项沿用原 Bind.Data.MapPatch@1 泛型 apply[T]，不新增语言原语或另造专用库存库。使用当前实际库查找入口核对目录和精确签名。单键更新仍可直接用 put。泛型库的单文件可读 use 支持明确闭合类型参数，按下一节实际用法；多文件入口仍不声称支持泛型 use。库操作不改变原 Map，比较旧值不符时整批错误不产生部分值；独立业务规则仍须指定。

## 11. 从可读草案使用泛型库

原 MapPatch 同一个公共库已安装。不要为每一种数据结构复制一个公共库。明确告诉原泛型函数本次 T 的类型，再使用其真实端口：

```python
use("Bind.Data.MapPatch@1::apply", "patch", {"T": "i64"})

def main(base: Param("patch", "base"), changes: Param("patch", "changes")) -> Returns("patch"):
    return patch(base=base, changes=changes)
```

这是新建单文件应用草案；工具从准确锁定的原公共库签名生成应用内部的真实私有适配函数，将实际命名输入连接到原泛型 apply。它不是新的标准库、伪造签名或编译器内建指令。原检查器必须实际验证具体类型，独立 Gate 仍必需。T 必须完整、闭合且在输入类型中出现，不允许 Any、错名、漏名或仅返回类型泛型；多文件泛型 use 仍不在本路线承诺范围。

## 12. 分支探索和自动修复不是自动批准

独立目标与实际代码隔离。当前特定 typed-match 路线能在明确有限输入域、已有独立规则和显式探索预算的条件下寻找额外输入见证；不探索是默认，每次探索均有明确上限。新见证只说明实际观察，未提供独立预期的结果 UNKNOWN，不能自动写入业务规则。

原有限相邻调用顺序修复器可在严格已支持的同一被调用函数、两个相邻绑定调用、独立批准顺序目标条件下，提出唯一候选稳定移动请求，重新执行原全部独立规则并验证实际 Source/IR 生命周期。无法区分时不提出修复。修复是新提案，不是自动提交，也不是任意逻辑错误自动修复。用实际 goal analyze / repair 的能力导航选择适用范围；实际目标须由独立意图定义，而非从实现反抄。 


## 13. 已接受的 Bind 图直接供 C 程序调用（有界 Linux x86-64 原生路线）

这不是把 Bind 业务程序翻译成 C 源码，再调用 C 编译器。已接受的图及当前 Pin 是唯一程序来源；工具检查同一个图、生成实际机器码库和 C 头文件，供已有 C 程序链接。

当前路线限普通单包纯同步图、一个明确入口、固定 i64/Bool 与受支持的嵌套记录。其中状态错误、数据布局和输入输出边界由生成的头文件声明。先通过前面的建图、独立规则和接受流程；查询当前真实定义 ID，在 Linux x86-64 上使用实际当前 Pin：

```bash
mkdir native
"$BIND" project compile --pin pin2.json --target c-abi-native-product   --cabi-export bind_inventory=App.Local@1::main --output native/libinventory.so
```

将示例中的 pin2.json 和 App.Local@1::main 替换为实际当前票据路径与定义 ID。native 为新输出目录，库文件、同名静态库及对象文件、头文件和清单均不得覆盖已有文件。C 调用者须遵循实际生成的头文件与状态/布局约定；这不是可任意传递 C 指针的接口。已批准规则覆盖范围之外仍不证明所有输入正确。编译不修改已接受程序，也不扩大宿主权限；Pin 过期则停止并重新查询。若工具报告发布结果不确定，先核查目的文件，不盲目重试。

本路线是一条有限的直接原生兼容出口，不代表任意 C ABI、C++、Android、Linux 内核或全部语言优化已完成。查看该安装实际匹配收据和 native/interop guide 确认范围。


## 14. 对已经接受的程序使用 LLVM 优化

这不是先把程序变成 C 源码再让 GCC 优化。确切当前 Bind 图通过原独立规则，工具直接将原 checked IR 转成 LLVM IR，再由 LLVM 生成实际 x86-64 ELF 对象。使用实际当前普通项目 Pin：

```bash
mkdir optimized
"$BIND" project compile --pin pin.json --target freestanding-object -O2 --output optimized/app.o
```

-O0、-O1、-O2、-O3、-Os 明确选择优化级别。0 常用于观察未优化编译，2 通常作为速度与编译时间的折中，3 优先尝试更积极优化，s 优先体积。某一程序的 -O3 不保证比 -O2 快。省略 -O 沿用原已有编译路线。输出必须为新 .o 文件和清单，不覆盖原文件；过期 Pin 或不支持的图形会拒绝，不自动降级。C 调用者必须遵循实际返回的 ABI 入口及燃料/状态规则，这不是前一节嵌套记录产品 ABI。

本次仅明确有界纯 signed i64 计算、支持的 比较分支、函数调用及加减乘；不声称支持任意函数、容器、指针、宿主操作或其他平台。保留原编译器溢出错误、燃料与独立规则语义，未观测输入不保证正确。实际匹配收据和真实运行结果决定当前支持范围。


## 15. 一个参数改动，统一修改所有静态调用

已有函数 add(a,b)，希望变成 add(a,a1,b)。首先通过实际 standard-definitions、standard-ports、standard-refs 查到真实 DefID、旧 PortID、完整调用点和对应指纹。新参数展示位置与求值顺序不是一回事；旧参数身份及旧求值顺序保持。

普通独立项目内连接的私有标量函数，可明确统一的类型正确常量，或复制某个旧被调用函数稳定 PortID 对应的实际原参数。例如配方（并非完整请求）：

~~~json
{"kind":"copy_argument","source_port_id":"实际查询获得的旧端口ID"}
~~~

按真实 standard-signature-draft 的 design，再查询 standard-signature-recipe，得到完整 standard_signature_add_recipe_v1 请求。把实际返回请求交给原 preview、独立规则及 commit，最后使用新 Pin。工具不猜参数值、不复制未知副作用或复杂表达式。范围外保留逐个调用明确绑定的原路线。原函数体要使用新参数，可明确选定原 body leaf 重绑。类型、旧指纹、入口/导出 ABI 或不支持的调用拒绝；错误业务值阻止提交。

## 16. 多文件仍是一个图：明确泛型库

模块清单：

~~~text
module("stock", "stock.bind")
module("catalog", "catalog.bind")
~~~

stock 模块可声明 use("Bind.Data.MapPatch@1::apply", "patch_count", {"T":"i64"})，catalog 模块可声明 use("Bind.Data.MapPatch@1::apply", "patch_label", {"T":"text"})。每个别名在整个应用中唯一，真实私有具体适配定义属于声明模块，原库身份和一份精确锁不变。普通创建入口：

~~~bash
"$BIND" project plan --text-source modules.bind --rules-text rules.bind --library-lock lock.json --library-dir libraries --review review.json
~~~

锁和目录来自原真实库准备入口；不要伪造锁。独立 Gate 仍必须接受。不闭合类型参数、冲突别名或错误具体类型在接受前拒绝；不声称任意泛型跨模块作用域。

## 17. 普通程序的分支观察

指定当前真实 Pin 和全新外部证据目录（在已接受程序数据库目录及工具包之外）：

~~~bash
"$BIND" project branch --pin pin.json --output /绝对路径/新证据目录
~~~

默认生成原 checker 和独立 IR 的稳定分支目录，不执行。提供明确有限 domain 和独立参考案例时，使用真实目录返回的节点 ID、指纹、定义 ID、checked PC 和路径构造请求：

~~~bash
"$BIND" project branch --pin pin.json --request-file request.json --output /绝对路径/新观察目录
~~~

默认不搜索新输入；显式加入 --searches 1 才寻找最多一个明确缺失的目标。实际源和独立 IR 分支事件对应；未独立给定预期的见证保持 UNKNOWN，不能自动补写成业务规则，不自动批准、提交或改独立目标。范围是实际支持的普通纯标量有界无环函数图，不是任意路径预测或证明。


## 18. Studio 图形签名配方（已实际验证后端；新 UI 浏览器操作未验证）

使用真实 Studio 当前图工作台，选择普通图中的私有标量函数，显示稳定 DefID、参数 PortID 与所有调用点。新参数需要明确输入名称、类型与展示位置；统一来源必须选原稳定端口复制，或输入精确标量文字，不从代码推断。所有现有调用均在板中显示；旧求值顺序不得被展示顺序覆盖。先产生原实际预览（尚未接受），检查所有受影响的调用和规则，使用原两阶段确认后才能 Gate/CAS 提交；只读 Studio 不能提交。不支持的计算引用、错误类型和失效票据拒绝，原手动逐个调用绑定仍可用。

## 19. 泛型唯一索引库

从文本草案明确原包的闭合类型：use("Bind.Data.Index@1::build", "make_index", {"T":"i64"}) 和 use("Bind.Data.Index@1::lookup", "read_index", {"T":"i64"})。

build 接受 list<Record(key:text,value:T)>，生成不可变 map<T>；重复键明确返回 Error（首个重复位置），不会返回部分索引。lookup 接受实际生成的 index 和 key，成功返回 Ok 值，缺失返回 Missing。输入条数上限1024、键长度上限128；精确实际返回结构由库签名和独立规则确认。原 Map 是持久 AVL，查询为有界对数次键比较，非哈希表 O(1) 声称。记录或嵌套值可按实际闭合参数使用，同一原库锁，独立 Gate 保留。

## 20. 已有 C 多文件转换：受限 LP64 C11 结构体和固定数组

这里恢复原来已有的真正 C AST 编译转换路由，既不是把全部 C 当黑箱挂进图，也不表示可以转换任意指针、C++ 或 Linux 内核。需要适配的 Linux x86-64 环境、原 pycparser、GCC/libclang 等实际依赖。一个清单声明一个共同头文件、2–8 个相邻 C 文件的精确 SHA256 和入口符号；支持原验证的固定 long 数组结构、闭合多 TU 调用与有限非逃逸借用、原检查的数组下标保护。

~~~bash
"$BIND" translate-language --from c --to bind --standard bind-0.1 --profile c-lp64-embedded-array-project --source-dialect c11 --source-abi lp64-signed-char --source project.json --target-package App.Inventory --target-version 1 --output imported.json
~~~

实际清单 schema 为 bind-c-embedded-array-project-v1，header、units 包含 path 与实际文件 SHA256，entry 指定 unit 与 symbol。转换输出原身份映射/来源收据，独立规则另行提供，不能从导入结果生成假业务预期。返回 C 时明确原 imported 源、原身份映射与其 canonical SHA，并使用全新输出目录；只在原真实可支持编辑范围内追踪同一稳定身份。导入仅分析和编译 C，不运行导入程序，不授予宿主权限。实际依赖、边界与原运算语义以真实工具和匹配收据为准。


## 21. 多文件工程直接使用已安装的标准库

仍然从普通 Bind 草案和独立规则开始。把不同业务功能拆到多个模块，例如目录、订单、库存修改、主程序：

~~~bind
module("catalog", "catalog.bind")
module("orders", "orders.bind")
module("reservation", "reservation.bind")
module("app", "app.bind")
~~~

每个模块通过明确 `use(...)` 声明实际库及闭合泛型参数。所有模块内别名全应用唯一；仅实际主函数导出。不要自行拼 JSON 或依赖锁。已安装纯库目录且精确有此库时，普通命令直接解析：

~~~bash
"$BIND" project plan --text-source modules.bind --rules-text rules.bind --review review.json --text-package App.Warehouse
~~~

检查真正显示的独立规则和实际精确锁；根据实际回执审阅后执行 start_command（首词按第0节，其他参数不改）。原 Gate 通过才建立图。原显式 --library-lock 与 --library-dir 同时提供的路线仍可用；只给其中一项或错误/未使用的库声明会拒绝。不依靠库锁授予宿主权限。

## 22. 有独立流程目标时，定位有序阈值错误

例如实际流程应先执行某个步骤，随后执行另一项，即使最终数字相同也不能把顺序错误当成功。先使用本工程真实独立目标、签名目标回执和当前 Pin，不倒推规则或使用别人的批准。

原 ordinary goal-diagnose repair 支持显式 incoming-literal-ordered-guard-v1 家族，针对已验证的普通私有标量函数内 i64 与常量的 lt/le/gt/ge 比较。工具只试原真实调用的现有字面值及当前阈值，不从输出生成规则；必须满足原 Gate 和独立目标。唯一候选才给实际稳定节点的请求，仍未批准；检查并原 preview/commit 后使用真实新 Pin。预算不足、不适用或多个候选就返回 UNKNOWN，不自动提交、不迁移旧签名目标。具体允许范围以实际配套收据为准；不承诺任意流程、跨模块动态调用或通用自动纠错。


## 23. 已接受图直接查找精确表达式

已有真实当前 Pin 与 DefID 时，明确要找的表达式结构，不必遍历整张图或逐个查其节点。例：寻找某个函数中的 new_qty < 0。

~~~bash
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json  --request '{"relation":"standard-find-expression","definition_id":"App.Warehouse@1::reserve","match":{"op":"prim","name":"lt","args":[{"op":"ref","id":"new_qty"},{"op":"const","value":0}]},"limit":16,"max_bytes":8192}'
~~~

上面 DefID 必须从实际工程查到。结果是当前同一 Pin 下的真实 NodeID、规范值和节点指纹，直接原参数的 stable IDs 可用于局部导航；匹配不唯一、没有匹配、预算不足、旧 Pin 都不得猜。查找不等于编辑资格；仍查看实际编辑能力，再提交原 preview/Gate/CAS。原两次局部查询方案仍可用。

## 24. 可读文件工程

现有文件工程的有限 CSV/文本流路线提供可读的程序草案和独立文件规则入口。用明确的 .bind 文件、独立的输入文件/预期输出及预算规则、原文件范围支持的属性模板审核。

~~~bash
"$BIND" project file review-text --text-source filter.bind --rules-text rules.bind   --property-template property-template.json --package Example.InventoryFilterFile --entry filter
~~~

属性模板必须匹配原支持的文件类型/规则契约，真实返回的 review 和 spec SHA 仅用于后续明确审核；review 不运行 Gate，不授予 live 文件权限。检查独立规则完整内容后，按实际回执的相同输入和显式两个原 SHA 执行 start-text。文件模块与原精确文件 ABI 及独立 Gate 使用同一原验证；实际运行仍要单独提供已批准约束、明确 grant 与真实输入/新输出路径。拒绝覆盖原文件，不自动授予目录/网络或任意外部 C 权限。不是所有普通纯库组合已支持。

## 25. 跨模块的真实流程

对于原已接受的锁定多模块项目，通过当前支持的 standard-locked-workflow-goal-review 原入口，读取真实稳定调用点、模块与原始 checked lifecycle。独立参考可以要求某个模块调用先返回后另一模块进入，或在特定已批准输入下某个调用不得发生。参考由业务方提供，不从实际数值反抄。只在原真实已批准的 Gate case 输入以及完整实际源/独立 IR 生命周期下比较；相同业务数字但顺序违背参考仍可报告 CONFLICT。缺证据或截断为 UNKNOWN，不自动授权、修复或改变原图。实际入口、request schema 和限制以真实工具帮助和匹配收据为准。


## 26. 已接受的 CSV 文件工程日常运行

沿用原 project file run / cases 命令，不改变调用接口或业务规则。当前工具减少部分重复的工作区核验调用，真正的子工具仍在运行前核验实际文件 Pin、原独立规则与显式宿主权限；原机器码执行、独立文件属性、重新校验及新输出原子发布均保留。实际性能仅以当前可复现实测为准，不代表通用编译优化，也不是缓存或绕过 Gate。

## 27. 锁定多模块流程修复

在支持的纯 app 根函数中，如果独立目标要求某个实际稳定调用发生一次，而程序在特定独立 Gate 例中因简单 i64 >= 常量守卫而遗漏该调用，有限修复家族可以对原已批准输入中的现有阈值比较。必须给出独立真实流程参考，候选值仅来自原实际输入及当前阈值，原 Gate 所有案例及实际选定流程必须重新通过。只提供唯一未批准候选，原预览和明示提交保持，不能从数值输出推导业务规则，也不自动重排复杂有副作用调用。实际可支持范围以匹配收据为准。

## 28. 当前文件工程：一次完整图读取

仍然使用原 project standard 命令和明确当前真实 Pin。原完整验证、独立规则、锁和当前版本身份不可跳过。对于普通当前非冷冻文件图，工具从本次刚完整验证的图取得同一元数据；历史与冻结工程仍走原入口，不缓存审批、不改变原已接受工程。实测时间以本版收据或实际对照为准。

## 29. 复用稳定语句移动修复调用顺序

对于当前锁定多模块图，若两个相邻纯调用的实际顺序违背独立流程参考但现有数值结果相同，可在已支持的有限总纯标量函数/不可变输入范围内尝试原 standard_statement_move_v1。使用当前 BlockID、StatementID、原块指纹和原相邻锚点；原 Gate 和独立实际 Source/IR 参考完整重验，只保留唯一未批准候选。非相邻、异常可能、依赖或证据不足不得猜测，仍需由原预览/提交入口和明确批准进行后续修改。不是任意多模块调度、所有输入燃料等价或通用自动纠错。

## 30. 使用标准库的多模块程序，也应能修改表达式图

普通已有锁定应用中，可以按实际 capability 查询原有 standard_replace_expression_v1。先明确当前 Pin、app-owned stable NodeID、节点指纹和原/新表达式，原 checker 的完整 checked IR 重新证明相同根类型，然后检查原独立 Gate，明确确认再走原 CAS。一处替换可能保留根节点，原后代按原分配规则退休/新建。不得直接修改已锁定库，不新增隐式跨库调用、宿主、状态或动态能力；这一有限入口拒绝未知根类型、Any/attempt、过期、跨所有者端口及其它不支持的候选，不能把检查当作全程序/所有输入等价证明。

## 31. 编译当前文件工程

仍使用原 compile 命令、真实当前 Pin 与明确的新输出文件。减少重复的构造时读取，开始完整原权威核验、原独立 Gate 和 Source/IR/native验证以及发布前完整再次读取均保留。历史/冻结路径仍按原入口。实际性能以同工程真实对照为准。

[九模块实际图表达式修改练习](LOCKED-EXPRESSION.zh-CN.md)。

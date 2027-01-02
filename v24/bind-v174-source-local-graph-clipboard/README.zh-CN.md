# Bind 图复制和粘贴：复制计算，不是复制代码文件

Bind 的程序主体是图。复制一个计算时，复制的是它怎样使用数据，而不是一段文件文本、原来的节点编号或它旁边的便签。

例如已有函数 `difference(a,b)` 中的 `a-b`，你可以复制这个计算，选另一函数的计算位置，明确告诉工具：原来的 a 接现在的 stock，原来的 b 接现在的 demand。得到的是 `stock-demand`。目标原有根节点的身份不变，里面替换的计算节点会有自己的新身份。原函数不会因复制本身而改变。

## 先打开真实图

**Bash 的 `bind` 是内置命令，不是 Bind 编译器。** 请用编译工具的实际绝对路径 `"$BIND"`，不要直接运行不带路径的 bind。

图剪贴板这次实际验证的是 **V173 公开源码学习工具与真实本机构建的 V168 核心**。初次使用请先按 [V173 未用参数删除教程的起步部分](../bind-v173-unused-formal-retirement/README.zh-CN.md) 重建 V172 来源，再运行该页 V173 projector，继续使用原已验证的本机核心 ATT；只完成环境搭建，不必执行该页的删除参数练习。使用该页实际的 V173 目录与公开源码提交，不要把旧 V172 工具当成已验证的剪贴板入口。图工作台的函数、参数与节点选择见 [连接图工作台入门](../bind-v171-connected-graph-studio/README.zh-CN.md)，便签见 [图便签](../bind-v173-source-local-sticky-notes/README.zh-CN.md)。

使用 V173 工具，从 [十模块库存练习第 1 节](../bind-v169-local-signature-recipe/README.zh-CN.md) 复制原始例子并完成初始 plan/start 和原规则检查即可。不要运行老 V169 页面前面的旧工具构建，不要执行任何后续签名修改。开始第 1 节时，使用这些已实际准备的变量（ROOT、REPO、V173 和 ATT 来自上述真实环境）：

```bash
export BIND="$V173/source/bind-public-cli-release-v169-next/bind"
export LIB="$V173/work/libraries"
export TOOLS="$REPO/v24/bind-v169-local-signature-recipe"
test -x "$BIND"; test -f "$ATT"
```

练习的初始 start 成功后，APP 指向实际项目目录，使用 `LOC="$APP/locator.json"` 和 `PIN="$APP/pin.json"`；如果已有后续接受版本，则使用原工具实际显示的新 Pin。

下面假定你已有练习项目的实际 LOC（定位文件）、当前 PIN（当前已接受程序版本）和原工具 BIND。REPO 是包含本页的公共源码仓库绝对路径。先确认：

```bash
test -x "$BIND"
"$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
STUDIO="$REPO/v24/bind-v174-source-local-graph-clipboard"
test -f "$STUDIO/source_local_studio.py"
test -f "$STUDIO/source_local_graph_clipboard.py"
test -f "$STUDIO/source_local_sticky_notes.py"
test -f "$STUDIO/studio.html"
test -f "$STUDIO/studio.js"
test -f "$STUDIO/studio.css"
```

不要自己拼 LOC、PIN，也不要手动改程序数据库。如果 check 失败，先找回原工具实际显示的当前版本。

第一次只看图和预览。在你自己的可写目录中新建一个独立工作目录（若已经存在，改用另一个未使用的名称）：

```bash
D="$(pwd -P)/Bind-clipboard-practice"
mkdir "$D"
python3 -B "$STUDIO/source_local_studio.py" \
    --bind "$BIND" --locator "$LOC" --local-pin "$PIN" \
    --session-dir "$D/view-session" --port 0
```

终端会输出真实的本机地址 `http://127.0.0.1:实际端口`。复制完整地址到同一台电脑的浏览器，终端保持运行。不对公网开放。这个会话允许选择、复制和预览，但不能接受修改。

想实际修改自己的练习程序时，停止上一个工作台（终端中 Ctrl+C），明确开启程序提交权限，并使用新的会话目录：

```bash
python3 -B "$STUDIO/source_local_studio.py" \
    --bind "$BIND" --locator "$LOC" --local-pin "$PIN" \
    --session-dir "$D/edit-session" --allow-graph-commit --port 0
```

若你的项目已有 V173 独立便签目录，启动时另带实际 `--notes-dir "$NOTES"`。只有确实需要修改便签才额外加 `--allow-note-edit`。复制计算不需要便签权限，不会复制或改写便签。

## 第一次复制计算

以一个已经存在两个同类型计算的练习项目为例：函数有 a、b 两个整数输入，计算为 `(a+b)+0`。今天想简化外层计算，不是重写文件。

1. 左侧研究定义树，选实际函数（如果使用库存示例，函数名是 sum_two）。
2. 在连接图选择内部的 a+b 计算卡片。
3. 点“复制选中表达式”，或者在图选择中按 Ctrl+C。看到实际源 NodeID 和外部端口。
4. 选择外部的 `(a+b)+0` 计算卡片。
5. 点“选中目标，准备粘贴”或在图中按 Ctrl+V。它不会立即修改已接受图；会打开参数连接选择。
6. 将源 a 映射到当前 a 端口，源 b 映射到当前 b 端口。即使同名也应明确确认连接。工具显示真实稳定端口身份，不猜参数。
7. 点“预览图粘贴”，查看目标稳定节点与替换计算以及规则状态。此时原程序仍是当前版本，便签仍归原对象。
8. 如果这是自己的练习项目且意图准确，点原“审核当前提案”，再点“明确提交并运行独立规则”。独立规则必须通过才能成为新版本。若不通过，旧图保持原样。工具显示真正的新后继 Pin，之后使用它继续工作。

在其它函数里做相同操作，也可以使用不同名字但同类型的真实参数端口，例如 a→stock、b→demand。不能把整数 a 连到允许/禁止这样的布尔端口；不能漏掉映射。即使都是整数，把 stock 和 demand 交换也可能违反业务规则。原独立规则会在提交时检查；预览成功不能代替批准和真实规则。

## 这次复制什么，不复制什么？

- 支持当前同一个 workspace、同一 ProgramPin 上应用自己拥有的闭合标量表达式，包括标量常量、实际形式参数、受支持的基本算术/比较/布尔运算，以及符合明确条件的应用静态调用。
- 目标只能是已有且结果同类型、当前原工具实际允许替换的应用表达式。每个源外部形式参数必须显式接到目标函数的真实同型形式参数。
- 原根节点保持稳定身份；替换掉的子节点退休，新子节点重新分配。原源处身份不会被复制到目标。
- 便签、原业务规则、批准票、已有节点身份不会被复制。一张贴在被替换子节点的旧便签仍保留历史，不会偷偷贴到新节点。
- 在当前会话内部保留语义剪贴板。新程序版本接受后，应重新从当前图复制；旧剪贴板拒绝，不能自动修补。
- 在输入框、文本区和可编辑文本或普通文本选择里，Ctrl+C/V 仍是普通系统文本操作。图剪贴板不是任意操作系统文本/JSON 导入。
- 不是任意语句范围、循环块、局部变量捕获、跨库/跨项目复制，也不是全语言图形编辑或正式安装版能力。锁定库节点不能作为本路线的来源或目标。需要的类型、连接或身份无法确认时就停止，不偷偷修改源文件或数据库。

这是一项当前 source-local 的本地图工作台外围功能。原项目的图操作、独立业务规则、并发版本检查和正式安装权限都不改变。十模块、两库的合成库存图中，跨函数复制减法、明确映射不同名称的端口，以及复制应用静态调用均已实际通过原独立业务规则；交换两个同型参数的错误候选被原规则拒绝，旧图仍保持。两个正确提交后原剪贴板失效，原便签历史与独立版本不变。当前还实际验证 Node JavaScript 事件、真实本机 HTTP 和原 CLI 的程序更新；不把模拟 DOM 当成真实浏览器渲染。浏览器自动点击和正式安装验证仍未完成。

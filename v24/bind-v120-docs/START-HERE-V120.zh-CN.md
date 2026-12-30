# 从零写第一个 Bind 程序（Bind 0.1 / V120）

假设你完全没有编程基础。先跑两个小练习，再根据需要打开具体教程。只写普通 Bind 程序，不必学习内部 JSON、节点哈希、机器码或其他语言。安装还没有弄好时，先返回[安装首页](../START-HERE.zh-CN.md)。以下是在 Linux x86-64 的真实命令。

进阶：已明确授权的规则时期内，可[原子提交多节点草案](../bind-v120-structural-epoch/README.md)，原独立 Gate 不被跳过。

进阶：大工程可使用[批量节点草案](../bind-v119-typed-structural-batch/README.md)和[实际嵌套目标流程核对](../bind-v119-nested-goal/README.md)；它们不自动提交业务版本。

本地源码文本预览与提交也有[精简回执](../bind-v118-local-compact/README.md)，独立规则版本的普通修改请见[同一工程]( ../bind-v118-epoch-ordinary/README.md)。

自己编译的核心完成冷启动后，可以[直接查看和修改文本](../bind-v117-source-local-text-edit/README.md)。

## 用文本直接从零建立项目

如果你要编写自己的第一个函数（不只是练习模板），先读[直接从文本创建本地和双库工程](../bind-v150-text-bootstrap/START.zh-CN.md)。不手写源程序 JSON，不手算规则摘要，不选择十八种内部编辑器。独立规则仍要实际审阅。

自己从源码编译核心时，按[本地源码双库入门](../bind-v116-source-local-text/README.md)从文字起步。普通工程的 AI 编辑可选[精简回执](../bind-v116-compact-receipt/README.md)。

## 第一次开发：显示一句话

**程序**是一组让计算机完成的操作。第一个程序只产生一句文字。

在安装根目录打开终端，一次粘贴一行：

```sh
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v120-next/bind"
python3 verify-scoped-kit.py
"$BIND" project doctor
"$BIND" project new --standard bind-0.1 --template hello --describe
```

最后一行会向你展示这个练习的独立业务规则，而不是替你决定业务。确认这个练习就是要显示 hello bind 后，继续：

```sh
"$BIND" project new --standard bind-0.1 --template hello --directory "$HOME/bind-hello-v120" --demo-policy hello-exact-v1
cd "$HOME/bind-hello-v120"
"$BIND" project run
```

现在你已创建并运行第一个真正的程序。结果字段里出现 `hello bind`。如果已有同名目录，先换个不同的目录名；不能覆盖原工程。

## 现在写一个可修改的程序

下一个练习是把两个数字相加。这里的 **函数** 就像一个已定义的功能盒子：输入 a、b，返回两者的和。**参数**是这个盒子的输入；**变量**可以绑定保存一个值；**类型**限定这个值是什么（例如整数或文字）。图上的连接代表值如何传进下一个操作，而不是复制一份函数代码。

```sh
"$BIND" project new --standard bind-0.1 --template graph --describe
"$BIND" project new --standard bind-0.1 --template graph --directory "$HOME/bind-graph-v120" --demo-policy graph-four-cases-v1
cd "$HOME/bind-graph-v120"
"$BIND" project run --args '{"a":2,"b":3}'
```

结果是5。最后一行只提供输入数据，不要求你用 JSON 写程序。

接着试着把同一程序编译成可以独立执行的文件：

```sh
"$BIND" project compile --output add.elf
./add.elf --args '{"a":2,"b":3}'
```

得到相同结果5。解释运行和编译执行使用同一程序权威；编译产物不是第二份源码。只有原独立检查通过且原生工具确切支持才会生成。

## 可选：不手写参数 JSON，在 IDE 首页创建、运行并编辑练习

如果你更习惯在界面操作，可以使用**同一套 Bind 工具链的本机网页欢迎页**，不用先了解工作区、内部版本文件或节点哈希。先选一个自己已经存在的项目父目录（不要选安装目录）。例如，创建一个专门放自己练习的目录，再启动：

```sh
mkdir -p "$HOME/bind-practice"
python3 "$(dirname "$BIND")/ide.py" --welcome --parent-directory "$HOME/bind-practice" --allow-create --allow-run --allow-graph-edit
```

打开终端显示的本机地址（不要对公网开放）。创建、运行、图编辑三个本机许可彼此独立；不加某个许可就不会开放对应操作，编译还需另外明确许可。本练习选普通 Graph，输入尚不存在的名字，先读四个独立练习规则，确认后创建。填写 a=2、b=3 并明确运行，实际结果为5。打开同一版本的原图编辑，按预览、复核、确认操作；只有原独立 Gate 与版本比较成功才接受。不要将程序算出的结果抄入独立业务规则。

如果原门禁接受了一次新修改，回到首页点击接收**那一次真实新版本回执**，工具将确切新 Pin 另存，不覆盖旧版本；以后选择项目并点击「查看已保存版本」，明确选该版本再打开。同一实际版本才能继续运行和查看图，不自动猜当前最新版本。保存失败也不需要重复提交；详见[首屏图编辑和精确版本保存](../bind-v93-ide-graph-edit/README.zh-CN.md)。这项真实本机服务、原 CLI、返回页面脚本与 Node DOM 操作已验证；尚未在真实浏览器窗口完成绘制/点击验收。它不是已验证的独立 Tk 桌面画面，也不是任意程序的通用图形编辑器。

## 打开图、看函数、修改内容

```sh
python3 "$(dirname "$BIND")/studio.py" --workspace workspace.json
```

复制终端打印的本机网页地址，在浏览器打开。先只读查看 add 函数、输入和返回。展开调用会回到同一函数定义，而不是复制函数本体。

上面的欢迎页是初学者首选，因为它可接收真实新版本回执。下面是直接打开原 Studio 的方式；直接的图编辑会话不会自动把后来终端 `project run` 的默认 `pin.json` 改成新接受版本。需要继续操作确切新版本，请使用已明确保存、选择的原版本记录，不猜最新版本。

如果你要修改**自己的这个练习**，按 Ctrl+C 停止服务器，使用相同命令加上 `--allow-graph-commit`。只有实际界面允许的积木才可以修改。选择待修改节点，再点预览。确认你确实希望改变的内容，并阅读原业务规则结果；通过原独立门禁和版本比较交换（CAS）才接受新版本。错误类型、未接参数、旧版本或不满足原业务规则均会拒绝，不会覆盖旧版本。

为什么需要业务规则？例如「输入购物金额，输出总价正确」。仅仅数据是整数不代表价格正确。原规则必须独立于实现；工具不能为了让程序通过就代改规则。

## 下一步按需求选择

- **修改参数与共享函数**：[一处定义和三个调用点](../bind-v129-multisite-capture/README.md)，新增参数由业务负责人明确给值，系统同步实际关系。
- **不手写旧指纹**：[多点草案](../bind-v131-atomic-leaf-draft/README.md)自动读取真实原值和身份，明确填写新的值，再按独立规则确认。
- **图形批量编辑**：[实际2–8处整数积木](../bind-v103-batch-studio/README.zh-CN.md)，逐一选择、填新值和预览，不能自动批准。
- **多处协调改动**：[四处原子小提交](../bind-v130-atomic-leaf-batch/example/README.md)，当只改生产方或消费方会违反原业务规则时，将确切关联修改一起验收。
- **做真实图形浮点编辑**：[从零创建校准例，试一次错误及一次合法修改](../bind-v102-float-commit-studio/START-HERE.zh-CN.md)。
- **多入口实例**：[三入口真实样例诊断](../bind-v135-unified-multi-data-goal/START-HERE.zh-CN.md)选择原已批准结果标签样例，未验证的路径仍未知。
- **核对程序是否真的按业务流程运行**：[统一诊断入口](../bind-v134-unified-goal-repair/START-HERE.zh-CN.md)。只用已接受的工程和真实当前版本，案例/规则必须独立明确。未知就是未知，修复只是草案。
- **把自己的库加入实际项目**：使用 `bind project library find` 查询普通已安装库；[EnvText纯配置文本解析](../bind-v102-stdlib-envtext/README.zh-CN.md) 和 [Base64URL](../bind-v101-stdlib-base64url/README.zh-CN.md) 可先练习。库不自动授予文件、网络或系统权限。
- **二进制记录**：[DelimiterStream](../bind-v103-stdlib-delimiter-stream/README.zh-CN.md)按明确分隔符跨分块恢复记录，不访问宿主。
- **兼容现有代码**：[C do…while](../bind-c-structured-control-project-v126/README.md)、[Python 循环控制](../bind-python-keyword-project-v125/README.md)、[C字节变换](../bind-v124-c-byte-transform/README.md)。明确支持的外语 AST 子集，先转换成 Bind 图，再检查、修改和输出兼容产物。
- **具体高阶原生执行**：[Float闭包独立编译例](../bind-v103-closed-float-native-candidate/README.zh-CN.md)，使用明确的实际候选和验证输入，生成实际ELF。
- **处理实际文件**、**大型工程维护**、实际原生底层对象、Java/C++ 等高级能力：见[进阶操作索引](OPERATIONS-V120.zh-CN.md)。

在任意项目里，可以运行 `"$BIND" project guide --topic graph`、`--topic library`、`--topic goal` 或 `--topic interop` 获取当前精确命令及能力边界。AI 也应先用这个入口和原 per-Pin 能力卡，不要盲目翻整份源码或猜接口。

本版仍是持续开发中的语言。完整多平台工具链、任意外语转换、一般混合语义、普遍自动业务证明和大型 IDE 尚未全部完成。你可以查看[实际本版边界](../bind-public-cli-release-v120-next/RELEASE-V120.md)，不要把设计稿或测试数当成成熟度。

### 更大的图：先浏览，再决定是否修改
本版候选增加经过原版本完整认证的只读导航。它只是让同一个图的目录、稳定节点和字段局部读取更快。编辑仍需要原业务规则通过、原版本正确；缓存失效时需显式重新选择当前版本，不能自动将旧草案发布。

### 比较两份文本，不直接改文件
本地普通库 `Bind.Text.LineDiff@1` 提供有限的最短行插入/删除及严格核对后应用。它只返回新文本或明确拒绝，不会帮你写磁盘。操作例见[LineDiff](../bind-v104-stdlib-line-diff/README.zh-CN.md)。

### 兼容普通 Python 循环和实际局部流程
[Python while 转换](../bind-python-keyword-project-v127/README.md)只支持已经说明并实测的闭合语义；惯常动态Python功能并非全部可转换。[可证局部数据路径](../bind-v136-multi-data-prefix-coverage/MULTI-DATA-PREFIX-COVERAGE.zh-CN.md)以原批准具体样例为依据，未确定的之后路线标为UNKNOWN，不替你确定业务。

### 大型工程：只看必要的函数和依赖
在显式只读固定版本的普通锁库工作台，可展开应用与依赖的函数、查看原稳定端口类型和显示顺序；不会因此获得运行或提交权。详见[普通锁库导航](../bind-v134-locked-signature-session/README.md)。

### 普通依赖图库
[Dependency](../bind-v105-stdlib-dependency-graph/README.zh-CN.md) 用明确的节点和依赖边生成有界顺序及受影响范围。它只返回数据，不会编译或自动替你改程序。

### Java兼容与可证泛型流程
[Java三元表达式](../bind-java-record-project-v128/README.md)的限定转换保留选中分支的语义。对于已有独立checker证明及原批准具体样例，[局部泛型见证](../bind-v138-generic-concrete-witness/MULTI-DATA-GENERIC-WITNESS.zh-CN.md) 可以观察实际流程与静态预测是否一致，仍不会生成独立业务批准。

### 当 AI 提出的修改不符合你的规则
先明确业务规则和当前版本。对于明确的有限连接候选，[有限纠错](../bind-v140-concrete-leaf-repair/MULTI-DATA-LEAF-REPAIR.zh-CN.md) 能利用已有独立规则找到唯一候选；无法区分时显示 UNKNOWN。它只返回可复核草案，不自动提交。

### 看懂 C 库的函数指针
[数据指针与回调声明](../bind-c-data-pointer-types-v129/BEGINNER.zh-CN.md) 用参数盒子表示 `void*`、`const`、回调输入和返回。看懂声明并不表示已获得调用权限。

### 审阅一组模块变化
[普通模块变更审阅示例](../bind-v106-module-change-review/README.zh-CN.md) 将已有文本差异和依赖规划普通库组合；只返回文本规则检查和规划，不访问实际文件或执行构建。

## 继续练习：看调用关系、把已有能力接入程序

[谁在调用函数](../bind-v136-locked-reference-session/BEGINNER.zh-CN.md) · [多处小提交](../bind-v107-reviewed-atomic-confirm/README.zh-CN.md) · [按 JSON 路径取值](../bind-v107-stdlib-json-pointer/README.zh-CN.md) · [读懂并导入已有 C CRC32 调用](../bind-c-zlib-import-v131/WORKFLOW.md)。最后一个属于兼容进阶练习，不是写 Bind 新程序的必经步骤。

## 进一步：选择有限测试，让同一函数处理多种数据

[已有业务目录的全根分支预测与自动选例](../bind-v141-generic-catalog-coverage/MULTI-DATA-GENERIC-CATALOG.zh-CN.md) · [JSON 配置层叠加](../bind-v108-stdlib-json-merge-patch/README.zh-CN.md) · [同一个泛型函数解释运行多种具体数据](../bind-v108-generic-data-interpreted-candidate/README.zh-CN.md)（V108 历史解释候选；V109 可明确选择新可信原生运行时，不是写第一个 Bind 程序的步骤）。

[图形界面的函数调用关系表](../bind-v108-reference-table/README.zh-CN.md)：选择函数，查看谁调用谁；动态目标未知不会猜。

[实际 C CRC32 兼容运行复核](../bind-v132-crc32-runtime-comparison/README.zh-CN.md)：明确测试授权下已实际运行原图与改图，不是新通用 FFI 或原生支持。

## 进阶：一个函数既可解释也可原生

[具体泛型数据辅助函数原生编译](../bind-v109-generic-data-native-candidate/README.zh-CN.md) · [CSV 按名字选择列](../bind-v109-stdlib-csv-header/README.zh-CN.md)。不需要重复维护同一泛型函数的三个具体版本。仍不能把这项有限验证理解成任意泛型高阶或任意宿主能力。

[真实文件资源生命周期时间线](../bind-v138-file-lifecycle-observation/FILE-LIFECYCLE.zh-CN.md)：受限候选明确记录实际打开、关闭结果；离线凭证仍未验证。

[共享函数参数同步与对齐板](../bind-v109-signature-alignment/README.zh-CN.md)：add(a,b) 改为 add(a,a1,b)，原连接不重接，新值明确提供。

[真实 C 比较回调和结构化排序](../bind-c-closed-callback-project-v133/examples/SCOPE.zh-CN.md)：现有 C 函数指针有限目标，保留程序图，独立原语言实际验证。

[独立目标流程对齐](../bind-v142-multi-data-workflow-goal-alignment/README.zh-CN.md)：最终值相同也可能流程错误；实际顺序与独立规则比较。

## 进阶：检查独立流程，再修改

[有限流程修复建议](../bind-v143-workflow-goal-repair/MULTI-DATA-WORKFLOW-GOAL-REPAIR.zh-CN.md) · [包版本兼容审阅](../bind-v110-stdlib-package-compatibility/README.zh-CN.md) · [Python 多变量同时赋值](../bind-python-keyword-project-v134/REFERENCE.zh-CN.md)。结果相同不代表流程正确；没有独立业务目标时保持未知，不自动修改。

[具体高阶泛型解释候选](../bind-v110-generic-callable-interpreted-candidate/README.zh-CN.md)：同一函数可调用多种具体闭包，明确解释候选，未支持本组合原生。

[在原文件项目查看真实资源时间线](../bind-v139-file-diagnostic-workflow/README.zh-CN.md)：明确已批准用例、输入和权限；不会发布业务文件。

## V111 新增能力
- [有限高阶泛型闭包原生](../bind-v111-generic-callable-native-candidate/README.zh-CN.md)：先看如何运行同一冻结标准下明确候选的例子。
- [Python 官方AST双向短路/条件表达式](../bind-python-keyword-project-v135/README.md)：真实有界Python适配。
- [Excel UTF-8 CSV BOM说明](../bind-v111-csv-bom-supplement/README.zh-CN.md)：已有库支持，不新增适配。
- [实际文件变更前资源/业务对照](../bind-v140-file-edit-diagnostic/FILE-DIAGNOSE-EDIT.zh-CN.md)：选择明确原用例、明确新值、私有证据，不正式提交。

- [固定版本局部节点细节](../bind-v111-node-detail/README.zh-CN.md)：每次真实核验原权威，局部展开更快。
- [两个必需调用的独立流程错序修正](../bind-v144-graph-order-goal-repair/GRAPH-ORDER-GOAL-REPAIR.zh-CN.md)：只建议、不自动提交。

- [CSV 列契约](../bind-v111-stdlib-csv-contract/README.zh-CN.md)：声明供应商数据列的类型与范围，完整报告每个错误，无猜测。

## V112 新增能力
- [最小区分案例](../bind-v145-multi-data-distinguishing-witness/MULTI-DATA-DISTINGUISHING-WITNESS.zh-CN.md)：原有限独立批准目录中的一个额外复查建议，不自动修复。
- [C复合赋值双向](../bind-c-structured-control-project-v136/README.md)：原官方AST范围和真实C行为边界。

- [同一具体泛型闭包重复原生](../bind-v112-repeated-generic-callable-native-candidate/README.zh-CN.md)：显式同一冻结标准候选，真实验证。
- [复合键/外键完整性审阅](../bind-v112-stdlib-table-key-integrity/README.zh-CN.md)：明确字段键，先做列契约检查，再报告重复、缺失和歧义。

- [同一标准源码可用性查询](../bind-v141-source-engine-compatibility/SOURCE-COMPATIBILITY.zh-CN.md)：先用原命令查真实静态兼容，未知不猜。

- [一次性旧图接入与检查](../bind-v112-detached-canonical-import/README.zh-CN.md)：仅已有历史旧图需要显式一次接入；正常新程序本体直接编辑。

## V113 新增能力
- [业务规则对照](../bind-v142-policy-transition-review/POLICY-TRANSITION-REVIEW.zh-CN.md)：明确旧和新独立规则的差异，旧批准不自动迁移。

- [同一版本的带类型结构草案](../bind-v113-typed-structural-batch-draft/README.zh-CN.md)：多个明确步骤一次预览，不会发布半改动，原权威不变。
- [同源引用解析](../bind-v113-stdlib-url-reference/README.zh-CN.md)：严格有限的纯URL文本处理，不访问网络。

- [普通已接受大工程原生编译](../bind-v113-large-native-route/README.zh-CN.md)：当前实际检查IR决定现有后端，不改底层标准或旧批准。

- [明确更改业务规则后的独立新工程](../bind-v143-independent-policy-branch/INDEPENDENT-POLICY-BRANCH.zh-CN.md)：完整原新Gate才建立独立新Store，旧工程不被覆盖。

## V114 新增操作

- [批量执行](../bind-v137-detached-pure-batch/README.zh-CN.md)：独立源/IR实际批量验证，与完整原门禁区分。
- [同一工程的独立规则版本](../bind-v144-policy-epochs/POLICY-EPOCHS.zh-CN.md)：明确规则审批、全部原Gate及事务历史，不自动迁移。
- [普通库完整依赖锁](../bind-v114-url-reference-complete-lock/README.zh-CN.md)：原项目明确提供全部静态依赖。
- [真实定点流程观察](../bind-v148-fixed-int-trace-witness/FIXED-INT-TRACE-WITNESS.zh-CN.md)：同值不同流程，缺证据保持未知；内部可信 API。

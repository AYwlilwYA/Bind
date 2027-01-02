# Bind

**Bind 是一门以程序图为主体的编程语言：人可以用易读的文字表达程序，AI 可以按稳定身份查询和修改图，独立业务规则决定修改能否被接受。**

~~~text
程序图（函数、输入端口、节点、连接）
    ↓ 查当前版本，选一处节点
修改提案 → 预览 / 检查 → 独立规则 → 提交 → 新 Pin
~~~

图是程序主体，文本是投影。程序建立后，修改初始文本文件不会自动覆盖图；也不要直接编辑数据库或重写整张 JSON。普通文件编程与 Bind 图操作不是同一套工作方式。

## 开始使用

**[零编程基础：写出你的第一个程序](LEARN.zh-CN.md)**：一个学习入口，从 Hello 到自己输入两个数算出结果，再体验图编辑与门禁；不用先了解历史版本。学习入口固定于已实测的公开 V172 源码路线，更多高级能力见当前工具指南。

**第一次运行请注意：Bash 自带名为 bind 的命令，它不是 Bind 编译器。** 统一使用实际可执行程序的绝对路径 "$BIND"。生成的 start_command 或 commit_command 若以裸 bind 开头，也要换为同一个真实入口。

- **[第一次使用 Bind（零基础）](v24/START-HERE.zh-CN.md)**：安装核验、Hello、自己写程序、查节点、提交一次修改并运行。
- **[已有项目：直接按稳定节点修改图（V168 公开源码）](v24/bind-v168-public-source-learning/EXPRESSION.zh-CN.md)**：查询表达式和端口、提交结构操作，类型正确但业务错误的候选被独立规则拒绝；公开 V168 全新本机构建并实际复验，非正式安装。
- **[删除未使用参数，同步所有调用（V173 公开源码）](v24/bind-v173-unused-formal-retirement/README.zh-CN.md)**：真实公开源码46次操作通过，保留剩余调用身份与求值顺序。
- **[改一次私有函数签名，同步跨模块调用（V169 公开图工具）](v24/bind-v169-local-signature-recipe/README.zh-CN.md)**：精确参数配方、稳定调用身份、独立规则；公开投影复用真实 V168 新构建核心，不是正式 V169。
- **[在稳定对象上贴便签（V173）](v24/bind-v173-source-local-sticky-notes/README.zh-CN.md)**：函数、端口、节点可备注，独立历史及回读，修改图之后仍保留历史；实际 HTTP/CLI 和模拟 DOM 已通过。
- **[图形工作台：打开图、选节点、预览和提交](v24/bind-v171-connected-graph-studio/README.zh-CN.md)**：本机源码扩展，真实 HTTP/CLI 图操作、端口与调用关系和独立新版本检查通过；模拟 DOM 已验证，真实浏览器渲染和正式安装待验证。
- **[可选简洁回执工具](v24/bind-brief/README.zh-CN.md)**：原 CLI 完整回执原样保存，日常 plan/preview/commit 摘要更短。
- **[独立业务边界探查](v24/bind-v171-independent-boundary-probes/README.zh-CN.md)**：可选生成有限边界输入与独立预期，找出旧规则未覆盖的候选错误，不自动批准。
- **[从已有对象图继续开发（V172 公开源码）](v24/bind-v172-multifile-typed-locals/OWN-GRAPH.zh-CN.md)**：实际公开母编译器五包、118 个定义独立验证三版图维护。
- **[多模块明确变量类型（V172 公开源码）](v24/bind-v172-multifile-typed-locals/README.zh-CN.md)**：实际公开源码投影及四模块报价复验通过。
- **[AI 从这里开始](AI-START.md)**：图查询、稳定身份、小提交、准确新 Pin。机器可读入口：[AI-ROUTES.json](AI-ROUTES.json)。
- **[公开源码多模块教程（V167 源码学习路径）](v24/bind-v167-public-source-learning/README.zh-CN.md)**：实际公开源码投影、四模块双标准库、稳定节点编辑，从完整公开 Git 全新本机构建及实际单/多模块复验通过；非正式 V167 全工具包。
- **[从 GitHub 自己构建并写第一个程序（零基础）](v24/bind-v165-public-source-learning/README.zh-CN.md)**：当前已实际本机构建验证的 V165 公开源码、本机编译、Hello、两数相加和真实双库图编辑。不冒充正式安装。
- **[公开源码学习进阶：实际两库库存练习](v24/bind-public-two-library-learning/README.zh-CN.md)**：使用已本机构建的 V158 学习工具与后续公开的两库，实际原规则和稳定图编辑；不冒充正式 V166。
- **[当前工具与使用路线](CURRENT-TOOLS.md)**：如何选择真实工具包，只有公开源码时怎样本机构建。
- **[开发记录与验证范围](DEVELOPMENT-HISTORY.md)**：版本演进、真实工程和研究证据，与用户教程分开。

- **[语言速查](LANGUAGE-REFERENCE.md)**：实际支持的类型、运算、函数、循环、容器和边界规则。

## 当前版本与示例

- **[用 Bind 维护自己的编译器](v24/bind-mother-compiler-maintenance/MAINTENANCE.md)**：五包 118 定义的历史母编译器真实图编辑，原 19,731 个节点身份保留，两个类型检查错判修复。仅源图示例，不是全自举或新工具包。

- [金额精确权重分摊](v24/bind-decimal-allocation-library-research/README.zh-CN.md)：纯固定尺度整数值、精确保留总额、稳定余数排序，真实两路验证；未收录正式目录。
- [不可变 Map 的差异、更新与撤销](v24/bind-map-patch-plan-library-research/README.zh-CN.md)：@2 独立纯值库源码，显式锁或本机源码实际复验，未收录到正式目录。
- [母编译器生成的四个目标实际原生运行](v24/bind-mother-compiler-maintenance/NATIVE-TARGETS.md)：生成 C++ 再经 GCC 14.2 运行 Linux AMD64 ELF，有限目标，不是完整自举。

- [C 惰性嵌套条件与局部赋值（源代码预览）](v24/bind-v173-c-conditional-tree/README.zh-CN.md)：118 个独立定义域输入的真实有限双向验证。
- [现有原生缓存的实际测量](v24/bind-v172-native-cache-measurement/README.zh-CN.md)：25/27 区域复用；热编更快，但本次修改后缓存没有加速。

- [V167：C 结构体/数组补零双向转换、公开源码多模块开发](v24/bind-v167-c-partial-initializers/README.zh-CN.md)。

- [V166：直接改图、将重复计算替换为已有函数调用](v24/bind-v166-locked-expression-and-compile/LOCKED-EXPRESSION.zh-CN.md)。

- [V165：既有图移动和更快的当前图读取](v24/bind-v165-locked-order-and-read/README.zh-CN.md)，单轮真实工程读取11.09→4.46秒；原规则与稳定身份保留。

- [V164：五模块流程纠错](v24/bind-v164-locked-flow-repair/README.zh-CN.md)，程序返回相同数字，仍能识别漏掉的呼叫。
- [真实文件程序 CSV](v24/bind-v163-file-and-locked-flow/FILE-WORKFLOW.zh-CN.md)。
- [十四项目标实际进度](v24/bind-v169-local-signature-recipe/GOAL-MATRIX.zh-CN.md)；[历代开发记录](DEVELOPMENT-HISTORY.md)。

## 一个小程序

~~~bind
def main(a: i64, b: i64) -> i64:
    if a < 0:
        return b
    return a + b
~~~

如果 a 为负数就返回 b，否则相加。另写独立规则，例如 a=1、b=5 应得到 6。Bind 可以把文字草案建立为程序图；此后以当前图和 Pin 为准，通过明确的局部修改形成新版本，不能从程序结果反推规则或自动接受。

## 当前使用边界

Bind 0.1 是稳定设计方向；现有工具仍为实验语言，当前 V169 为 Linux x86-64 有限实际核验工具。已实际独立安装 23,022 文件；GitHub 仅公开源码和例子，并非完整机器安装包。公开源码学习路线也不是正式最新工具包。

文本投影的可编辑范围有限；一般开发以稳定程序图、当前 Pin、局部结构操作和独立规则为准。现有兼容、原生优化、跨平台和自动纠错都有限，规则通过不代表全部程序正确。详见 [当前工具](CURRENT-TOOLS.md) 和 [十四项目标](v24/bind-v169-local-signature-recipe/GOAL-MATRIX.zh-CN.md)。

## English quickstart

Bind is an object-graph programming language. The accepted graph, not an exported text file, is the source of truth. Query the actual current Pin and stable identities, propose a local graph edit, preview, check independent rules, and use the exact returned new Pin only after acceptance.

Bash has a built-in command called bind. Always invoke the actual executable via its absolute path or "$BIND". Replace only the first bare bind token in generated commands.

- [First-program guide (Chinese)](v24/START-HERE.zh-CN.md)
- [AI graph-first entry](AI-START.md) and [machine-readable routes](AI-ROUTES.json)
- [Public source learning route (build from GitHub)](v24/bind-v168-public-source-learning/README.zh-CN.md)
- [Development history and evidence](DEVELOPMENT-HISTORY.md)

Current public source is experimental, not a mature cross-platform installation. See [LICENSE](LICENSE).

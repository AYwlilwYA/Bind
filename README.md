# Bind

**Bind 是一门以程序图为主体的编程语言：人可以用易读的文字表达程序，AI 可以按稳定身份查询和修改图，独立业务规则决定修改能否被接受。**

~~~text
程序图（函数、输入端口、节点、连接）
    ↓ 查当前版本，选一处节点
修改提案 → 预览 / 检查 → 独立规则 → 提交 → 新 Pin
~~~

图是程序主体，文本是投影。程序建立后，修改初始文本文件不会自动覆盖图；也不要直接编辑数据库或重写整张 JSON。普通文件编程与 Bind 图操作不是同一套工作方式。

## 开始使用

**第一次运行请注意：Bash 自带名为 bind 的命令，它不是 Bind 编译器。** 统一使用实际可执行程序的绝对路径 "$BIND"。生成的 start_command 或 commit_command 若以裸 bind 开头，也要换为同一个真实入口。

- **[第一次使用 Bind（零基础）](v24/START-HERE.zh-CN.md)**：安装核验、Hello、自己写程序、查节点、提交一次修改并运行。
- **[AI 从这里开始](AI-START.md)**：图查询、稳定身份、小提交、准确新 Pin。机器可读入口：[AI-ROUTES.json](AI-ROUTES.json)。
- **[从 GitHub 自己构建并运行（零基础）](v24/bind-v158-public-source-learning/README.zh-CN.md)**：真实公开 V158 对应学习版、本机编译、Hello、图节点小提交和公开泛型库。
- **[公开源码学习进阶：实际两库库存练习](v24/bind-public-two-library-learning/README.zh-CN.md)**：使用已本机构建的 V158 学习工具与后续公开的两库，实际原规则和稳定图编辑；不冒充正式 V163。
- **[当前工具与使用路线](CURRENT-TOOLS.md)**：如何选择真实工具包，只有公开源码时怎样本机构建。
- **[开发记录与验证范围](DEVELOPMENT-HISTORY.md)**：版本演进、真实工程和研究证据，与用户教程分开。

- **[语言速查](LANGUAGE-REFERENCE.md)**：实际支持的类型、运算、函数、循环、容器和边界规则。

**最新源码改进：** [图优先工作流第二次合并（真实源码学习路线）](v24/bind-graph-first-workflow-v2-update/README.zh-CN.md) · [V154 既有普通图开发入口](v24/bind-graph-first-workflow-v2-update/START-HERE-V154.zh-CN.md)。

**普通开发增强：** [V155 稳定表达式编辑、规则覆盖影响、初次创建恢复](v24/bind-v155-ordinary-development-update/README.zh-CN.md) · [V155 历史目标状态](v24/bind-v155-ordinary-development-update/GOAL-STATUS.md)。

**自动流程与标准库：** [V156 普通静态流程、独立流程诊断、原 MapPatch](v24/bind-v156-flow-mappatch-update/README.zh-CN.md) · [V156 历史目标状态](v24/bind-v156-flow-mappatch-update/GOAL-STATUS.md)。

**可读泛型与有限语义自动化：** [V157 泛型库、分支探索与可验证修复](v24/bind-v157-generic-goal-update/README.zh-CN.md) · [历史目标状态](v24/bind-v157-generic-goal-update/GOAL-STATUS.md)。

**已接受程序图原生兼容：** [V158 直接 C ABI 原生库](v24/bind-v158-accepted-native-product/README.zh-CN.md) · [历史目标状态](v24/bind-v158-accepted-native-product/GOAL-STATUS.md)。

**实际普通图优化：** [V159 LLVM O0/O1/O2/O3/Os](v24/bind-v159-ordinary-llvm-update/README.zh-CN.md) · [历史目标状态](v24/bind-v159-ordinary-llvm-update/GOAL-STATUS.md)。

**正常图开发升级：** [V160 多文件泛型、签名配方、普通分支观察](v24/bind-v160-ordinary-graph-workflow/README.zh-CN.md) · [V160 历史目标状态](v24/bind-v160-ordinary-graph-workflow/GOAL-STATUS.md)。

**最新普通开发增强：** [V161 图签名同步、唯一索引库与 C 多文件互转](v24/bind-v161-index-studio-c-roundtrip/README.zh-CN.md) · [V161 历史目标状态](v24/bind-v161-index-studio-c-roundtrip/GOAL-STATUS.md)。

**最新普通开发增强：** [V162 多模块库存应用、标准库自动锁、独立有序流程修复](v24/bind-v162-multimodule-catalogue-ordered-goal/README.zh-CN.md) · [V162 历史目标状态](v24/bind-v162-multimodule-catalogue-ordered-goal/GOAL-STATUS.md) · [简洁审核与稳定图查询](v24/bind-v162-multimodule-catalogue-ordered-goal/GRAPH-REVIEW-WORKFLOW.zh-CN.md)。

**最新普通开发增强：** [V163 文件程序、跨模块流程与局部结构查找](v24/bind-v163-file-and-locked-flow/README.zh-CN.md) · [真实 CSV 示例](v24/bind-v163-file-and-locked-flow/FILE-WORKFLOW.zh-CN.md) · [十四项目标实际进度](v24/bind-v163-file-and-locked-flow/GOAL-STATUS.md)。

## 一个小程序

~~~bind
def main(a: i64, b: i64) -> i64:
    if a < 0:
        return b
    return a + b
~~~

如果 a 为负数就返回 b，否则相加。另写独立规则，例如 a=1、b=5 应得到 6。Bind 可以把文字草案建立为程序图；此后以当前图和 Pin 为准，通过明确的局部修改形成新版本，不能从程序结果反推规则或自动接受。

## 最新图优先源码更新

[函数发现、节点能力查询、比较运算符小提交及 Bash 命令修复](v24/bind-graph-first-workflow-v2-update/README.zh-CN.md) 已在全新公开克隆后的本机源码学习路线实际运行验证。提供可复制的来源更新器；V154 正式选定工具链已整合并完成独立全新更新安装。

## 当前使用边界

- 语言标准 Bind 0.1。当前实际有限核验工具链为 V160，Linux x86-64；私下相邻更新已完成全新目录实际应用，17,655 个文件，匹配导览及 Hello 再次核验。
- GitHub 当前仅公开源码和研究说明，并没有可直接下载的完整机器安装包。公开源码可按独立 Linux 本机构建学习入口运行有限练习，不等于正式安装。
- 现有普通文本投影只支持严格限定的单处同型字面值修改；其他图操作视实际工程能力而定。不是通用文本编辑器或任意结构编辑，也不承诺完整跨平台、任意 C 兼容或全语言原生优化。
- 运行结果、类型检查和实际独立规则是不同的证据。个别通过的测试不代表所有输入或业务过程都正确。

## English quickstart

Bind is an object-graph programming language. The accepted graph, not an exported text file, is the source of truth. Query the actual current Pin and stable identities, propose a local graph edit, preview, check independent rules, and use the exact returned new Pin only after acceptance.

Bash has a built-in command called bind. Always invoke the actual executable via its absolute path or "$BIND". Replace only the first bare bind token in generated commands.

- [First-program guide (Chinese)](v24/START-HERE.zh-CN.md)
- [AI graph-first entry](AI-START.md) and [machine-readable routes](AI-ROUTES.json)
- [Public source learning route (build from GitHub)](v24/bind-v158-public-source-learning/README.zh-CN.md)
- [Development history and evidence](DEVELOPMENT-HISTORY.md)

Current public source is experimental, not a mature cross-platform installation. See [LICENSE](LICENSE).

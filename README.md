# Bind

**为 AI 和人共同开发设计的图编程语言。** 写下程序和独立业务规则；建立程序图之后，AI 按稳定对象身份只修改需要的部分，而不是反复重写整个文件。

## 第一次使用

**[现在能做什么、还差什么](BIND-STATUS.zh-CN.md)**

**[零编程基础：写出你的第一个程序](LEARN.zh-CN.md)** · [会 Hello 以后：用一个库写实用程序](SECOND-PROGRAM.zh-CN.md)

[一键准备当前图开发工具（独立源码路线）](v24/bind-current-learning/README.zh-CN.md)：现有 V180 学习环境可直接复用，无需手动串联后继源码版本。

1. 按教程准备本地工具。
2. 写出程序，独立写下正确结果应该是什么。
3. 检查、接受并运行。以后改变程序时，直接修改当前图，而不是改旧的文本草案。

**统一日常命令：`./bindlang`**。不要裸用 Bash 的内建 `bind`。Linux x86-64（或合适 WSL2）从完整 Git 仓库根目录、按[构建依赖说明](LEARN.zh-CN.md)准备真实 GCC/G++ 14.2 后，选择从未存在的新学习目录与 context 文件，下面命令逐条成功后再继续：

```bash
LEARN="$HOME/BindCurrent-New"
./bindlang setup --directory "$LEARN" --cc /usr/bin/gcc-14 --cxx /usr/bin/g++-14
(set -C; ./bindlang context --repo "$(pwd -P)" --learning "$LEARN" > "$HOME/bind-tools-new.json")
./bindlang --context "$HOME/bind-tools-new.json" tool-info
```

已有成功的旧 V180 学习环境时，可用 `./bindlang setup --directory "$LEARN" --legacy-learning "$HOME/BindLearn180"` **替代**上面第一条 setup，复用实际原核心，不改旧工程。随后按[图优先操作教程](v24/bind-current-wrapper/README.zh-CN.md)运行 `./bindlang` 的 plan/start、run、graph affected、preview/commit；把教程中的 WRAPPER 设置为当前仓库根目录的 bindlang 绝对路径即可。原根 `learn.py` 与旧项目的原 context 仍可独立使用；不自动迁移、批准或选择当前 Pin。

已实际核验复用真实旧核心的新目录 setup、首个 Hello 程序和局部图修改。固定默认仍为 `current`（521 源码）；想使用新的流程纠错与只读工作台源码，可在已有真实 current 学习根上明确选择 `./bindlang setup --version current-flow --directory NEW --base-learning OLD`。同一套 context/命令，旧工程不升级。详见[统一版本选择](v24/bind-toolsets/README.zh-CN.md)。两个公开路线都不是正式安装。

## 一个小程序

~~~bind
def main(a: i64, b: i64) -> i64:
    return a + b
~~~

独立指定一条规则：输入 2 和 3，应得到 5。程序返回值不是规则的来源。

~~~text
当前程序图 → 查目标节点、端口、调用关系
                   ↓
            提出局部修改
                   ↓
            预览 / 静态检查
                   ↓
            独立规则检查
                   ↓
              接受新版本
~~~

程序本体只有一份：已接受的对象图。可读文本是新建草案或图的投影。节点、函数和端口拥有稳定身份；改一个函数的签名时，可以在受支持范围内同步真实调用点。一项业务规则失败时，原版本保留。有限规则通过不等于证明所有输入正确。

## 根据你的任务选择文档

| 我想做什么 | 入口 |
| --- | --- |
| 第一次写程序 | [零基础教程](LEARN.zh-CN.md) · [简短统一命令（可选）](v24/bind-current-wrapper/README.zh-CN.md) |
| 让 AI 维护现有程序图 | [AI 图优先指南](AI-START.md) · [快速查图](v24/bind-graph-guide/AI-QUICK.json) · [机器可读路线](AI-ROUTES.json) |
| 多个 AI 同时维护同一程序 | [同图小提交与冲突处理](v24/bind-g03-same-graph/README.zh-CN.md)：两个不同节点依次接受、同节点冲突拒绝 |
| 直接查节点、改表达式、同步函数调用 | [真实图操作练习](EXAMPLES.zh-CN.md) |
| 一次查清节点、端口、调用、业务目标（当前521源码工具） | [AI 局部查询](v24/bind-intent-text/README-FOCUS.zh-CN.md) · [独立便签](v24/bind-intent-text/README-NOTES.zh-CN.md) |
| 写独立业务目标、发现未覆盖分支 | [可读目标与只读观察](v24/bind-intent-text/README-GOAL.zh-CN.md) · [目标工作台候选](v24/bind-intent-text/README-STUDIO.zh-CN.md) · [按稳定节点自动反推](v24/bind-root-prediction/GRAPH-PREDICT.zh-CN.md) |
| 图形工作台：查看、编辑、只读分支与流程 | [同一工具的图工作台](STUDIO.zh-CN.md) |
| 建真实可编辑的文件图，处理 JSON、文本或 CSV | [文件图入门](v24/bind-local-file-project/README.zh-CN.md) · [明确授权的只读文件入口](v24/bind-toolsets/READONLY-FILE-ENTRY.zh-CN.md) |
| 从公开源码实际读写 JSON 文件 | [独立有界文件执行教程](v24/bind-public-local-file-core/README.zh-CN.md) |
| 查类型、运算、循环、库 | [语言速查](LANGUAGE-REFERENCE.md) |
| 选择正确工具、安装或编译 | [当前工具与使用路线](CURRENT-TOOLS.md) · [实际编译命令和边界](COMPILE.zh-CN.md) |
| 使用更多标准库（可选源码目录，不是正式安装） | [从零建立两库普通工程](v24/bind-public-library-current-stage-research/ORDINARY-TEXT24.zh-CN.md) · [明确选择 17/21/22/24/25/26/27 项库目录](v24/bind-public-library-current-stage-research/CATALOG-ENTRY.zh-CN.md) · [Unicode @2](v24/bind-public-library-current-stage-research/UNICODE-CATALOG.zh-CN.md) |
| 试验 C 双向转换、LLVM 原生优化 | [七条明确兼容路线](v24/bind-v188-static-typed-leaf/hosted-research/C-ENTRY-V2.zh-CN.md) · [两个限定 C 示例](v24/bind-v188-static-typed-leaf/hosted-research/START-C-ROUNDTRIP.zh-CN.md) · [独立 LLVM 源码构建](v24/bind-llvm-source-524-research/README.zh-CN.md) · [真实优化证据](v24/bind-llvm-optimization-evidence/README.zh-CN.md) |

## 当前使用边界

Bind 0.1 是稳定设计方向，当前仍是实验语言。能实际编写和维护有限的多模块软件，也有本机编译、图编辑和有限原生执行能力。GitHub 目前公开源码，并无完整正式二进制安装包。文本投影可编辑范围、跨平台、生态、原生优化和自动纠错仍有明确边界。

**[十四项目标与当前实际进度](v24/bind-v186-cli-studio-guard-repair/GOAL-MATRIX.zh-CN.md)** · [内部开发记录](DEVELOPMENT-HISTORY.md) · [License](LICENSE)

## English

Bind is an object-graph programming language for collaborative human and AI development. The accepted program graph, not an exported source file, is authoritative. Query stable node and port identities, propose a local edit, preview, validate independent business rules, and use the returned new Pin after acceptance.

- [First program (Chinese)](LEARN.zh-CN.md)
- [AI graph-first guide](AI-START.md) · [Machine-readable routes](AI-ROUTES.json)
- [Practical examples](EXAMPLES.zh-CN.md) · [Current tools](CURRENT-TOOLS.md) · [Studio (Chinese)](STUDIO.zh-CN.md)

Use the root `./bindlang` entry with an explicitly selected learning context; Bash has a built-in command named `bind`. The public source is experimental, not a mature cross-platform installation.

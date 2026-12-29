# Bind

**最新原创源码预览：V65 / 冻结语言标准 Bind 0.1。** [零基础图形练习、源码构建、当前能力与限制](v24/docs/V65-SOURCE-PREVIEW.zh-CN.md)。此版可从公开源码构建精确历史核心并安装纯值入门子集；不含完整安装包或原生 kit。

**第一次使用请先运行一个真正的程序。** 实测 Debian Linux x86-64（WSL 尚未独立验证），先按 [工具链准备](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)核对确切 GCC/G++ 与 zlib。

```sh
python3 v24/install-pure-starter-v65.py "$HOME/bind-learn" --pure-libraries
```

[零基础安装与 Hello/Add/Graph](v24/docs/PURE-SOURCE-STARTER-V65.zh-CN.md) · [实际标准库四个练习](v24/docs/PURE-LIBRARY-STARTER-V64.zh-CN.md) · [标准库目录](v24/bind-v82-library-catalog/标准库目录.zh-CN.md)。可另加 `--native-scalars` 或 `--cpp-projects`，分别学习[真正限定原生 ELF](v24/docs/NATIVE-SOURCE-STARTER-V65.zh-CN.md)及[C++20 多文件往返](v24/docs/CPP-SOURCE-STARTER-V65.zh-CN.md)。默认不是完整 native kit，普通库不授予宿主权限。**V65 新增图形私有函数和独立目标工作台，同时实际完整/精简工具链可使用普通文件工程；源码入门范围仍是纯值。详见 [文件工程入门](v24/docs/V65-FILE-WORKFLOW.zh-CN.md)。**

## 中文新手入口（第一次使用 Bind）

没学过编程，也可以先从实际运行第一个程序开始。

- [独立入门工具包：获取渠道、校验和直接运行](v24/docs/STARTER-KIT.zh-CN.md)
- [从零开始：安装、运行、看懂和编辑第一个程序](v24/docs/START-HERE.zh-CN.md)
- [语言入门：数据、函数、分支、循环、库与兼容](v24/docs/LANGUAGE-GUIDE.zh-CN.md)
- [操作手册：按任务查找命令](v24/docs/OPERATIONS.zh-CN.md)
- [给 AI 开发者的操作指南](v24/docs/AI-GUIDE.md)
- [机器可查询语言能力字典（V26/V27 基础，附 V28 明确新增能力）](v24/docs/reference/README.zh-CN.md)
- [V31 新手实际操作（完整 kit）](v24/docs/START-HERE-V31.md)
- [V31 开发：多出口、精确局部读、真实因果、标准库](v24/docs/V31-OPERATIONS.zh-CN.md)
- [原14项目标逐项核对的 V31 地图](v24/docs/GOAL-MAP-V31.zh-CN.md)
- [V30 新手实际操作（完整 kit）](v24/docs/START-HERE-V30.md)
- [V30 开发：持久集合、稀疏索引、目标修复和C++反译](v24/docs/V30-OPERATIONS.zh-CN.md)
- [V29 新手实际操作（完整 kit）](v24/docs/START-HERE-V29.md)
- [V29 操作：命名编译、局部图、跨包签名、C++ 导入](v24/docs/V29-OPERATIONS.zh-CN.md)
- [V28 新手三步操作（完整 kit）](v24/docs/START-HERE-V28.md)
- [V28 稳定节点：图形编辑与局部查询](v24/docs/NODE-WORKSPACE.zh-CN.md)
- [V28 语言优先项进展与实测限制](v24/docs/P0-LANGUAGE-PROGRESS.zh-CN.md)
- [配套可运行示例](v24/docs/examples)

**直接使用与源码预览不同。** 推荐新手先用上方公开源码纯值入门安装器（不需历史更新链）；需要完整 native 时使用验证过的独立 Linux/WSL Starter 或完整 kit。[获取渠道与校验](v24/docs/STARTER-KIT.zh-CN.md)：本仓库当前尚无公开二进制 Release 附件，已有维护者提供的入门包可直接解压运行。本 GitHub 仓库是源码预览；只需上方安装器即可获得限定纯值解释/Studio，其他精确运行时和目标编译配置仍需相应 kit。请按教程选择，不要使用下方历史 V1.1 快速开始作为当前入门。

## Start here

The [Chinese beginner guide](v24/docs/START-HERE.zh-CN.md) explains installation and the first runnable program. The current V65 source preview is [documented here](v24/docs/V65-SOURCE-PREVIEW.zh-CN.md); it is not a complete installed runtime kit.

**An AI-native object-graph programming language for semantic constraints and native compilation.**

Bind represents a program as structured definitions, stable references, typed ports, local operations, and activation relationships. The graph is the program body; text, dependency maps, and future visual views are projections.

## Why Bind?

- **Stable definitions and ports**: callers connect to a definition rather than relying on positional argument order or repeated source snippets.
- **One checked program**: the reference bytecode executor and native compiler consume the same checked intermediate representation.
- **Explicit behavior**: typed values, execution contexts, activation, asynchronous work, transactional shared state, and errors.
- **Business constraints**: a separately supplied validation policy can reject a structurally valid change before publication.
- **Host capabilities**: typed C ABI providers and callbacks are explicitly granted; library compatibility is separate from program semantics.

## Historical source preview record: V31

The [V31 incremental source preview](v24/README.md) adds typed exhaustive exits, precise authenticated semantic read, explicit interpreted cross-call causal evidence and repair, visual stable-node signature editing, bounded C++ control import/projection, pure UTC and Args libraries, and a separately bounded large-native experiment. It is not the full historical V31 runtime kit; exact-pinned optional profiles require separately installed verified artifacts. The original V1.1 quickstart below is unchanged.

## Historical initial implementation: V1.1 (experimental)

The initial native implementation targets Linux x86-64. It is implemented in C++20/C11, with a frozen Python reference implementation for differential testing. The full self-hosted compiler, broader standard library, graphical editor, and platform adapters are being developed separately. This is not yet a production-ready replacement for established languages.

## Historical V1.1 quickstart (not current version)

Requirements: Linux x86-64, a C++20 compiler (GCC), C11 compiler, make, Python 3 for tests, and the SQLite shared library.

```sh
cd native
make -j3 all
./build/bind check examples/add.json
./build/bind run examples/add.json --args '{"a":2,"b":3}'
./build/bind compile examples/add.json ./build/add
./build/add --args '{"a":2,"b":3}'
```

Expected result: 5. The native compiler emits an independent ELF on the supported platform; the graph is not interpreted by that executable. The VM separately translates the graph before executing it.

```sh
make -j3 test
make bootstrap BOOTSTRAP_FLAGS=--try-aot
```

The bootstrap target demonstrates a small self-compiling subset; it is not full self-hosting.

See [native result report](native/RESULT.md), [native tools](native/docs/TOOLS-V11.md), [behavior matrix](native/VR95-MATRIX.csv), and the [reference model](bind-vr-frozen-1241/README.md). The V1.1 freeze had 88 unique passing command-line tests and additional native C++ assertions, with two independent 100,000-task compiled workload checks. The original 95 behaviors map to 90 direct equivalents and five intentional safety-interface differences.

## License

Bind is distributed under the [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE). This is a source-available license with MIT-style permissions for non-excluded parties and explicit exclusions for parties defined in the license. It is not OSI-approved open source. See the [original frozen license text](https://github.com/the-shop/mitnc/blob/v1.1/versions/MITNC-1.0/LICENSE).

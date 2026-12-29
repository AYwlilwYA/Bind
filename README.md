# Bind

**一门面向 AI 和人的对象图语言。** 当前实现 V79，统一冻结语言标准 Bind 0.1。函数、端口、调用各有稳定身份；改函数签名时不会自动猜新参数，原独立业务门禁通过后才能更新。

## 第一次使用：从零运行一个程序

实测 Debian Linux x86-64（WSL、Windows、macOS 未独立验证）。按[工具链准备](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)核对原 GCC/G++、zlib，再在本源码仓库终端依次运行：

```sh
python3 v24/install-pure-starter-v79.py "$HOME/bind-learn" --pure-libraries
B="$HOME/bind-learn/bind-public-cli-release-v24-next/bind"
"$B" new-project --standard bind-0.1 --template hello --describe
"$B" new-project --standard bind-0.1 --template hello --directory "$HOME/hello-bind" --demo-policy hello-exact-v1
cd "$HOME/hello-bind"
"$B" run --standard bind-0.1 --workspace workspace.json --pin pin.json --args-file input.json
```

看到 `hello bind` 就成功。若已有目录，换一个新名字；describe 只展示独立合成演示规则，明确接受该练习才建真实工程。重新开终端需重新设置 B。无需手写 JSON 语言源码。[完整入门：Hello、Add、Graph、源安装与操作](v24/docs/PURE-SOURCE-STARTER-V79.zh-CN.md)。

## 下一步：看图、编辑、自己的库、输出程序

- [图形练习与语言说明](v24/docs/PURE-SOURCE-STARTER-V79.zh-CN.md)：运行 Graph 后启动本机 Studio，默认静态预览、真实小提交需明确授权及复核；不会自动批准业务。
- **V79 新增** [月度收货汇总普通应用：从 CSV 到实际报告](v24/docs/RECEIVING-SOURCE-STARTER-V79.zh-CN.md)；六个精确已有库、39可达定义。统一 project library 当前版需要对应精确安装清单，源码入门使用直接原普通 package-lock/check/run；[原本地库工作流](v24/bind-v107-current-library-workflow/README.zh-CN.md)。[实验桌面创建函数](v24/bind-v79-desktop-function/README.zh-CN.md) · [长操作后台工作线程](v24/bind-v80-desktop-worker/README.zh-CN.md)，无实际Tk窗口绘制或点击验收。
- [普通标准库四个真实练习](v24/docs/PURE-LIBRARY-STARTER-V64.zh-CN.md) · [库目录](v24/bind-v82-library-catalog/标准库目录.zh-CN.md) · [自己的本地库与精确升级](v24/bind-v89-project-library/README.zh-CN.md)。自家库统一工作流需相应精确完整或精简工具链。
- [已审查 C 库](v24/bind-c-library-workflow-v87/README.md) · [已审查 JDK 对象库](v24/bind-java-library-workflow-v86/README.md) · [显式授权的有限本机HTTP](v24/bind-v90-http-loopback/README.zh-CN.md)。仅对应确切安装范围，默认无宿主grant，不提供任意DSO/JAR执行或网络权限。
- [受限原生本机HTTP](v24/bind-v91-http-loopback-native/README.zh-CN.md) · [已有封闭SQLite能力](v24/bind-c-library-catalog-v88/README.md) · [多入口目标图形工作台](v24/bind-v99-affected-goal-studio/README.zh-CN.md)。使用当前准确精简或完整安装；公开源入门不含这些独立宿主/目标所需全部资产。
- [明确授权的单连接本机服务器](v24/bind-v92-http-loopback-server/README.zh-CN.md) · [暖认证图导航](v24/bind-v100-warm-studio/README.zh-CN.md)。权限和真实首次权威校验保持。
- [直接机器 C ABI](v24/bind-native-cabi-v90/README.md) · [最多32个顺序本机连接](v24/bind-v93-http-loopback-sequential/README.zh-CN.md) · [SQLite内存会话+HTTP](v24/bind-v94-http-sqlite-session/README.zh-CN.md)。须对应准确精简/完整安装；源入门器的 `--c-abi-target` 仍为GCC派生库，不冒称直接机器目标或宿主运行时可从公开源直接重建。
- [固定 POD 直接原生 ABI](v24/bind-product-cabi-v91/README.md) · [Graph 冲突后重新提案](v24/bind-v102-graph-reproposal/README.md) · [SQLite 快照会话](v24/bind-v95-http-sqlite-snapshot/README.zh-CN.md)。这些新能力需要对应准确精简或完整安装；源入门器未含历史检查器/宿主闭包。
- **V72 已有直接原生标量 C ABI 源安装** [使用新源构建独立checker](v24/docs/CABI-NATIVE-SOURCE-STARTER-V73.zh-CN.md)：新可选 `--c-abi-native-source`，原Wave1校验源+精确本机hash锁，不使用历史checker binary。旧直接目标/POD仍需原精确闭包。 [目录元数据](v24/bind-v96-fs-directory/README.zh-CN.md) · [Graph重新提案](v24/bind-v103-studio-reproposal/README.md)，须对应准确组件与独立授权。
- **V78 已有** [Java21 不可变名义记录遍历、纯 SemVer、实验性原生 Tk 工作台](v24/docs/V79-SOURCE-PREVIEW.zh-CN.md)：源码可选准确本机JDK的受限Java双向，SemVer不安装/升级包。桌面已实测原CLI控制器，但本环境无显示，未验真实窗口或点击。[大型真实结构目标修复](v24/bind-v110-structured-mother-goal/README.md) 仅明确独立目标和原Gate，不自动发布。
- **V77 新增** [普通新工程计划、排序/区间库、可选本机TypeScript兼容源依赖](v24/docs/V77-SOURCE-PREVIEW.zh-CN.md)：新工程先独立规则、只读检查，准确完整/精简工具链可以选择已实现的普通纯范围，业务仍原Gate。TypeScript官方归档须用户自己明确提供，源码不包含编译器。[多入口独立阈值修复](v24/bind-v109-multi-threshold-goal/README.md) 仅原明确独立目标，不自动批准或提交。
- **V76 新增** [C++常量结构体数组成员遍历、Python原生负下标与Unicode标量库](v24/docs/V76-SOURCE-PREVIEW.zh-CN.md)：旧路线保留，源码双向只承诺已实际闭合范围。[多入口独立消费者连接修复](v24/bind-v108-multi-connection-goal/README.md) 需明确本机独立目标、输入和全部原Gate，唯一候选仍不自动发布。
- **V75 新增** [名义角色与普通局部控制、定点乘除和有界分帧](v24/docs/V75-SOURCE-PREVIEW.zh-CN.md)：精确旧默认不改变；新角色源需明确 `--role-control`，两个普通纯库显式锁版本。[普通图独立消费者连接修复](v24/bind-v106-ordinary-connection-goal/README.md) 需明确私有原目标/输入/候选，不自动批准或提交。
- **V74 新增** [普通Python字典、C++固定数组range-for及JSON/Regex库](v24/docs/V74-SOURCE-PREVIEW.zh-CN.md)：原闭合源双向，不自动批准工程；纯库显式锁定原依赖。 [认证局部图导航](v24/bind-v105-ordinary-cached-nav/README.md) 需本机准确私有索引和当前Pin，不授新权限。
- **V73 [普通Python类型列表与for](v24/docs/PYTHON-LIST-STARTER-V73.zh-CN.md)** 可选 `--python-projects`，原AST双向/独立CPython对照；[Glob纯库](v24/docs/PURE-LIBRARY-GLOB-V73.zh-CN.md) 第七个 `--pure-libraries` 包；[普通Graph紧凑编辑](v24/bind-v104-live-graph-compact/README.md) 保原Gate/确认。目录宿主另需精确组件和显式授权。
- 可选 `--native-scalars` [限定真实 ELF](v24/docs/NATIVE-SOURCE-STARTER-V73.zh-CN.md)、`--cpp-projects` [受限 C++20 多文件往返](v24/docs/CPP-SOURCE-STARTER-V73.zh-CN.md)、`--java-target` [实际 Java JAR](v24/docs/JAVA-SOURCE-STARTER-V73.zh-CN.md)、`--c-abi-target` [真正 GCC C ABI `.so`/`.a`](v24/docs/CABI-SOURCE-STARTER-V73.zh-CN.md)。Java 仅受检普通标量与实际 OpenJDK21 模块，classfile52，不承诺 Java8/Android。
- [独立文件工程](v24/docs/V65-FILE-WORKFLOW.zh-CN.md) · [当前能力与边界](v24/docs/V79-SOURCE-PREVIEW.zh-CN.md) · [当前公开源码安装](v24/docs/PURE-SOURCE-STARTER-V79.zh-CN.md) · [V26 历史工具包资料（非当前下载或校验值）](v24/docs/STARTER-KIT.zh-CN.md)。本仓库是**原创源码预览**，目前无公开二进制 Release 附件；源入门不是完整历史安装，也不包含独立文件/目标观察宿主组件或完整 native kit。所有原 pin 与独立门禁保持。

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


## 历史版本与参考资料

以下历史文档保留原版本的操作与边界，不作为当前安装入口。

- [V26 历史独立入门工具包说明（含旧归档校验值，不适用于 V79）](v24/docs/STARTER-KIT.zh-CN.md)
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


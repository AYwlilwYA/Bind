# bindlang：统一的本机开发入口（小型源码预览）

**Bind 程序本体是图，不是导出的文本。** 新程序可以用可读草案开始；已有程序先查实际图、选节点、发小请求、看预览、独立审查再提交。旧 Pin 不等于当前版本，Gate 通过仅表示已列独立规则通过。

这个可选入口消除 Bash 自带 `bind` 的命名冲突和反复设置工具、证明、项目定位、Pin 等变量。它不发明另一套语言、编译器、图操作、Gate、包管理或权限。它只转发现有公开 V180 的真实源码工具，并保留原成功与错误的输出及退出值。

## 1. 准备一次

先按仓库根目录 [LEARN.zh-CN.md](../../LEARN.zh-CN.md) 完成真实 V180 源码学习工具 setup（首次构建要求不变）。使用自己的可信完整 Git 克隆和成功的学习目录。**不得用本工具打开正式安装版，或者向旧学习目录安装新版本。** 本工具不会安装任何东西。

在完整仓库根目录使用以下命令（目录和实际路径按你的情况替换）。可直接执行本目录中的 `bindlang`；或由你自己明确复制到一个新的、可执行文件路径，例如个人 PATH 目录中的 `bindlang`。不要覆盖原有程序。示例假定已从 PATH 找到这个文件，先执行 `type bindlang` 核实它是外部工具，而非 shell 别名。没有配置 PATH 时，把示例中的 `bindlang` 换为这个脚本的实际绝对路径。

```bash
bindlang --help
bindlang context --repo "$PWD" --learning "$HOME/BindLearn180" > my-tools.json
bindlang --context my-tools.json tool-info
```

只在目标 JSON **不存在**时重定向。JSON 只存路径，不是票据、批准或安装证明。每次运行都调用真实 `learn.py tool-info` 校验原工具、原本机核心及其实际证明，不自行猜测路径或从其他版本找工具。这会执行你明确选择的仓库本机工具，仅选择自己的可信仓库。官方安装与本机源码证明不会混用。

## 2. 创建工程（新草案）

准备自己的 `main.bind` 和独立业务规则 `rules.bind`，在仓库、学习及核心目录之外选一个新的项目目录。例子见零基础教程。先规划：

```bash
bindlang --context my-tools.json plan --text-source main.bind --rules-text rules.bind \
  --review review.json --directory /actual/new/project
```

先阅读规则与实际 review。只有真的接受这份规则才从原 plan 输出复制 `review_sha256`，替换下面的 ACTUAL_SHA：

```bash
bindlang --context my-tools.json start --review review.json --review-sha256 ACTUAL_SHA \
  --accept-reviewed-rules --directory /actual/new/project
```

而不是直接执行旧输出中的 `start_command`（其 `bind` 可能仍为 Bash 内建命令）。输出保留原样，不改写回执。计划没有审批，start 是独立、明确的接受操作。已有库目录仍可给 plan 传 `--library-dir` 或 `--library-lock`；多模块项目使用原 `--module-manifest` 和适用的 `start --module-review`。不是图编译工作的另一种入口。

## 3. 已有已接受工程：查图，再改小节点

从实际成功的接受/提交回执，取得真实 locator、当前已接受 Pin 的文件绝对路径。仅示例新工程的初始路径如下；有后继版本则应使用对应新 Pin：

```bash
bindlang --locator /actual/new/project/locator.json --pin /actual/new/project/pin.json \
  context --repo "$PWD" --learning "$HOME/BindLearn180" > my-project.json

bindlang --context my-project.json check
bindlang --context my-project.json graph ops
bindlang --context my-project.json graph defs
```

这三个命令不编辑。先依据 ops、defs 的返回选择实际定义和支持的操作，例如：

```bash
bindlang --context my-project.json graph find 'App.Local@1::main' '{"op":"const","value":17}'
bindlang --context my-project.json graph node ACTUAL_NODE
bindlang --context my-project.json graph expression ACTUAL_NODE
```

从实际返回的结构、身份、支持范围及模板得到小请求。真实查图的完整参数、比较修改、调用签名同步见 [图快捷引导](../bind-graph-guide/README.zh-CN.md)，这里不重复实现。图助手 `--max-bytes` 放在操作前，`graph --max-bytes 8192 defs --cursor 0`。直接结构查询仍可使用 `query --request-file QUERY.json`。

编写明确的 `edit.json` 请求之后：

```bash
bindlang --context my-project.json preview --request-file edit.json > preview.json
```

阅读真实预览，核对业务规则，只有你明确同意具体候选时，从 `preview.preview_token` 取实际 TOKEN（不要猜），执行：

```bash
bindlang --context my-project.json commit --request-file edit.json \
  --preview-token ACTUAL_TOKEN --next-pin pin-next.json --accept-reviewed-edit
```

`--accept-reviewed-edit` 只是此小入口要求的显式决定，不是签名或授权凭证，不代替真实 Gate、CAS 或权限。原 CLI 才决定是否提交。确认成功和新 Pin 已真实发布之后，继续使用新 Pin：

```bash
bindlang --context my-project.json --pin pin-next.json check
bindlang --context my-project.json --pin pin-next.json run --args-text input.bind
```

不要自动覆盖原 context，不把失败、未知、预览当成当前版本。可以明确创建另一份只含新 Pin 路径的 context，或一直传 `--pin`。修改 locator 时同时明确提供相匹配的 Pin。旧 Pin 仍由原 CLI 拒绝。未知提交后不要盲目重试，遵循 [AI-START.md](../../AI-START.md) 的恢复说明。原运行输入格式可见工具帮助。

## 4. 挑选公开候选库（新项目）

```bash
bindlang --context my-tools.json libraries find csv
bindlang --context my-tools.json libraries prepare \
  --text-source main.bind --rules-text rules.bind \
  --require-coordinate Bind.CSV.Batch.Portable@2 --output /actual/new/prepared
```

本入口固定使用已发布的六候选清单及其 SHA-256，原公开库助手执行原真实规划两次并锁定实际依赖。没有自动下载、猜最新版本、自动接受或新 Store。该清单不是全标准库或正式安装目录。详见[公开候选库准备](../bind-public-library-stage-research/README.zh-CN.md)。明确接受最终独立规则之后才可用第 2 节 start（使用最终 prepared.json 的 review_file/review_sha256/destination，不是发现阶段的中间回执）。

## 真实验证与边界

实际公开 Git 0474351532c8eed6c60bd91d4168f18a005533cc，已核验的现有 V180 本机核心/CLI。隔离小合成工程三条独立加法规则通过，查定义、找到稳定节点 N5、把只影响 `0 * 17` 的 17 改成 18、真实预览、明确合成接受、成功 r2，输入 a=12,b=-2 运行得到 10。旧 Pin E_STALE 与直接原 CLI 的错误逐字节一致（rc=2）；未知操作 E_SCOPE；不提供显式接受不能启动 commit；伪造 context 权限字段被本入口拒绝。真实公开 CSV 示例由原助手精确选择五库、两次 plan 一致，不产生 Store 或审批。没有自动调用工具输出中的命令。该小入口没有进行新正式安装、核心编译、完整语言覆盖或任何真实业务变更。未测试整体正式工具或本入口的所有高级选项。

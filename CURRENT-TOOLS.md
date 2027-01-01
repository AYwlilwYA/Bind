# 当前工具：从你的实际任务开始

Bind 0.1 的程序主体是已接受的对象图。不同工具包版本和本机源码构建身份不能混用，文本投影不能当成另一份权威源码。

**首先检查命令名：Bash 自带 bind，并不是 Bind 编译器。** 运行 type -a bind 查看；实际使用始终写 "$BIND"，BIND 指向真正的工具程序绝对路径。生成的裸 bind 命令只替换第一个词。

| 如果你要做什么 | 从哪里开始 |
| --- | --- |
| 第一次写程序或修改一个节点 | [零基础教程](v24/START-HERE.zh-CN.md) |
| AI 了解图、定位节点、提出小提交 | [AI 操作入口](AI-START.md) / [机器可读路线](AI-ROUTES.json) |
| 只取得 GitHub 源码 | [真实公开 V167 源码学习、本机构建](v24/bind-v167-public-source-learning/README.zh-CN.md)（非正式安装）；[V165 从零入门](v24/bind-v165-public-source-learning/README.zh-CN.md) |
| 已有工具包，需要查看自己工程支持什么 | 使用实际版本的 "$BIND" project doctor，再查当前 workspace 和 Pin 的能力；入门教程含步骤 |
| 查现有库 / 运行或编辑当前工程 / 编译 | 通过实际工具包的 project guide 查询对应主题，再按返回的实际参数操作 |
| 查看图形复制粘贴及有界小提交 | [已实际验证的图形工作台示例](v24/bind-v142-real-browser-graph-clipboard/README-GUI.zh-CN.md) |

V167 是当前实际有限核验的 Linux x86-64 工具实现，语言标准仍是 Bind 0.1；真正持有 V167 工具包时，在解压根目录执行：

~~~bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v167-next/bind"
test -x "$BIND"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
"$BIND" project guide --topic start
~~~

任何一步失败就停，不修改验证文件或选错版本。旧工具包用其真实路径（见入门教程），不自动迁移现有工程。

当前没有公开完整机器安装包；公开 V167 源码学习已经从完整公开 Git 对象真实本机 GCC14.2 重新构建，单文件及四模块双库流程实际复验通过。V165 入门也保持原来的已验证能力。没有正式安装身份，原正式功能范围不可自动推定。[V160 普通图工作流](v24/bind-v160-ordinary-graph-workflow/README.zh-CN.md)。[V159 普通图直接 LLVM 五档优化](v24/bind-v159-ordinary-llvm-update/README.zh-CN.md)。[V158 已接受图直接 C ABI 原生库](v24/bind-v158-accepted-native-product/README.zh-CN.md)。[V157 泛型与语义自动化](v24/bind-v157-generic-goal-update/README.zh-CN.md)。[V156 普通流程与原 MapPatch 更新](v24/bind-v156-flow-mappatch-update/README.zh-CN.md)。[V155 普通图开发更新](v24/bind-v155-ordinary-development-update/README.zh-CN.md)。[最新源码改进与实际候选范围](v24/bind-graph-first-workflow-v2-update/README.zh-CN.md)。V165→V166 实际全新安装 21,214 文件；[九模块表达式重构](v24/bind-v166-locked-expression-and-compile/LOCKED-EXPRESSION.zh-CN.md)。此前 V164→V165 私下更新实际全新安装 20,617 文件；[V165 更快读取和既有图移动修复](v24/bind-v165-locked-order-and-read/README.zh-CN.md)。此前 [V164 实际有限跨模块流程纠错](v24/bind-v164-locked-flow-repair/README.zh-CN.md)。此前 [V163 文件/跨模块流程及结构查询](v24/bind-v163-file-and-locked-flow/README.zh-CN.md)。此前 [V162 多模块目录依赖与实际有限有序流程修复](v24/bind-v162-multimodule-catalogue-ordered-goal/README.zh-CN.md)。此前 [V161 当前能力](v24/bind-v161-index-studio-c-roundtrip/README.zh-CN.md)：泛型唯一索引、三个 C 文件受限互转、Studio 真实 HTTP 后端（真实新界面浏览器验证尚待完成）。此前 V159/V158 原生能力仍按各自范围使用。详尽版本演进、历史测试、优化与研究边界，移至 [开发历史](DEVELOPMENT-HISTORY.md) 和 [历史工具能力路线](DEVELOPMENT-TOOLS-HISTORY.md)。先使用实际当前能力，不把研究源码等同正式安装。

[十四项原始目标逐一现状与缺口](v24/bind-v167-c-partial-initializers/GOAL-MATRIX.zh-CN.md)。不根据测试通过数虚构成熟度。

[公开源码多模块开发学习入口（V167 源码投影）](v24/bind-v167-public-source-learning/README.zh-CN.md)：全新公开 Git 投影、真实本机重新构建和实际路径均通过，正式 V167 为当前已实测全新安装工具包。

[V167 正式更新的实际范围](v24/bind-v167-c-partial-initializers/README.zh-CN.md)：受限 C11 结构体/固定数组初始化往返；公开源码学习仍为单独的本机认证核心路线。

**最新公开源码开发入口**：[V168 稳定图表达式编辑](v24/bind-v168-public-source-learning/README.zh-CN.md)。实际 23 条查询相关操作和 31 条结构编辑操作已复验，使用真实公开 Git 投影及原 V167 全新本机构建核心；正式工具仍按上面的 V167 使用。

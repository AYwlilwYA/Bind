# 今天该用哪个 Bind？（V130 源码附加能力，标准 Bind 0.1）

**第一次开发就从自己已收到、完整核验的 V116 工具包开始。** GitHub 基础 CLI 源码仍为 V122，后来新增 V123–V130 特定源码附加能力；V130 是保留 V128/V129 本机功能并增加普通可读运行的七模块累计源码投影，不是新核心或完整安装。它们不是新语言版本，也不是可直接替换 V116 的完整安装包。

| 你想做什么 | 先用哪个入口 | 接下来读哪里 |
|---|---|---|
| 从零创建、运行自己的程序 | 已核验 V116 工具包的普通 CLI：`project guide --topic start` | [新手文本双库入门](v24/bind-v150-text-bootstrap/START.zh-CN.md)，[零基础练习](v24/bind-v116-docs/START-HERE-V116.zh-CN.md) |
| 编辑已有工程、找函数/调用者、维护稳定节点 | 原 V116 普通 `text view/preview/commit`，原图形工作台按确切 Pin 打开；不同权限单独授权 | [V116 详细操作](v24/bind-v116-docs/OPERATIONS-V116.zh-CN.md)，[精简回执](v24/bind-v116-compact-receipt/README.md) |
| 查库、添加库、运行普通多库项目 | `project library find`，`project guide --topic library` | [新手双库](v24/bind-v150-text-bootstrap/START.zh-CN.md)，[实际库用法](v24/bind-v116-docs/OPERATIONS-V116.zh-CN.md) |
| 只有源码，自己编译原核心并开发 | 原明确本机源码入口 `project source-local`；精确原构建证明，不能用来替换旧官方 Pin | [本地源码构建](v24/bind-v115-source-local/README.md)，[文本冷启动](v24/bind-v116-source-local-text/README.md)，[本地文字编辑 V117](v24/bind-v117-source-local-text-edit/README.md)，[V118 精简回执](v24/bind-v118-local-compact/README.md)，[V128 可读运行参数](v24/bind-v128-source-local-readable-args/README.zh-CN.md) · [V129 限定新增条件返回](v24/bind-v129-source-local-statement-authoring/README.zh-CN.md)（累计源码投影，非旧官方 Pin；明确当前Pin选择工具，原独立 Gate/CAS） |
| 想开独立桌面而不是网页 | V121 原生 Tk 附加入口，配原 V121 精确源码 CLI，并选择已接受的本机源码 locator/Pin | [桌面操作](v24/bind-v121-source-local-desktop/README.zh-CN.md)。实际无窗口控制器通过双库修改/原 Gate/CAS；真实 Tk 显示点击尚未验收 |
| 问独立业务目标是否正确、哪里不符 | 既有 V116 `project guide --topic goal` / 原精确诊断工具；普通诊断 V124 及明确实际覆盖 V127 使用同一普通命令，需真实新 CLI 安装 | [V124 目录/目标对齐/有限纠错](v24/bind-v124-ordinary-goal-diagnose/README.zh-CN.md) · [V127 有限预测与实际覆盖](v24/bind-v127-ordinary-goal-coverage/README.zh-CN.md)，默认不执行，明确选执行才运行；不自动批准、编辑或提交 |
| 大工程独立业务规则更新并加速全部门禁 | V122 显式采用、规则时期完整批量门禁，**需真实完整的新正式安装与原精确组件，未作为完整安装交付** | [V122 范围及操作](v24/bind-v122-fresh-batch-epoch/README.zh-CN.md) |
| 将具体 C 的两段只读字节算法导入 Bind，直接生成机器目标 | V123 独立脚本；原确切已核验工具链（可用实际测试的 V116）及固定 GCC14/cc1，另外需要原独立 V37 核 | [正向 C/AMD64 说明](v24/bind-v123-readonly-span5/README.zh-CN.md) |
| 将自编图的已核验变更导出可读 C，再导入 | V125 独立脚本；固定原 V116 CLI SHA、原 V37 核和 V123 admission 源模块，附精确合成候选与 origin | [反向 C 说明](v24/bind-v125-readonly-span-reverse/README.zh-CN.md)，目前仅准确的两份自编图，不是任意 C/指针/图 |
| 将满足有限逐路径证明的无环图生成 C，再导入 | V126 独立脚本；原精确 V116/V37、V123 admission 与 V125 结构解码；不需要旧 origin 白名单 | [无环反向说明](v24/bind-v126-readonly-acyclic-reverse/README.zh-CN.md)，最大32可达块、最多一条件分支，非任意 C/循环 |
| 普通已接受锁定纯值工程使用可读输入 | V130 累计独立源码投影的原顶层 run --args-text；实际仅原 V37 当前默认单入口 | [V130 普通可读参数](v24/bind-v130-ordinary-readable-run/README.zh-CN.md)。project run 委托仅源码注册，未实装运行验收；旧 JSON 与本机源码路线保留 |

## 有已核验工具包时：只需先问三个问题

在已有真实工具包根目录，`BIND` 指实际 CLI 入口绝对路径。先按该包自己的说明执行完整身份校验，再执行：

```sh
"$BIND" project doctor
"$BIND" project guide
"$BIND" project guide --topic start
```

若医生检查失败，不要改哈希或做原位置覆盖。仅有源码时，guide 可提供指令导航，但并不代表运行时、当前项目或原生编译已具备。可先看[精确 V122 源清单](v24/SOURCE-LOCK-V122.json)和 `python3 v24/verify-v122-source.py`；这只校验该清单的源码身份，**不等于核验完整安装或 V123–130 附加包**。

## 给 AI：先问现有程序，不要翻完整源码

[机器可读能力路线表](CAPABILITY-ROUTES.json)只是导航，不是新权限或当前工程的实际结果。按实际 CLI 读：

```sh
"$BIND" project guide --topic graph
"$BIND" project guide --route project/library/prepare --limit 4
"$BIND" project guide --workspace workspace.json --pin pin.json --topic graph
"$BIND" project guide --workspace workspace.json --pin pin.json --feature native_compile
```

每次一个主题、一页实际参数或一个明确 feature；超字节预算就缩小查询。带工作区的真实能力以实际选中 Pin 返回的 status、original_route、required_explicit_inputs 为准；旧 Pin/未知能力拒绝，不猜当前版本、下一条命令或权限。source-local 项目使用自己的 locator/local-pin 路线，不直接将上述官方 workspace 能力查询套在不同来源 Pin 上。

编辑流程始终是 **读取同一图 → 只做明确允许的修改 → preview → 独立复核 → 明确 commit → 原 Gate/CAS 接受 → 仅使用已确认的 head_program 对应 Pin**。原 `program`/`new_program` 字段保留各自已有含义；没有已确认的 head 不得猜新版本。短回执需显式选择；原完整原始证据可另存至全新文件。失败若已知实际接受但迟到保存错误，按原恢复回执处理，不得重复提交；不确定则停止。

语言标准始终是 [Bind 0.1](v24/bind-v120-docs/BIND-0.1-STANDARD.zh-CN.md)。内部能力限制不是语言版本；原图是唯一权威，C 等兼容产物是投影，业务预期来自独立规则。实际支持程度须查原工程、原能力卡和[十四目标状态](v24/docs/GOAL-MAP-V130.zh-CN.md)，不能从注册的命令、源码发布或实验成绩推导任何项目都已支持。

本导航基于 V129 附加能力已公开时的仓库状态：main `b265ebc4a84ca73855028a9bde73a806c97b2bd1` / tree `191150f1707badfa5ead1fb016b7d0edf2022445`，再附 V130 普通可读运行的实际源码投影路线。这是导航更新的历史基准，不是之后发布本导航的 Git HEAD。

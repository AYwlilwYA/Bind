# Bind V147：普通库发现、普通目标浏览器、本机显式 LLVM

Bind 0.1 冻结标准不变。V147 正式 Linux x86-64 选定实物已完成独立核验，含10220个选定原件、10226个实际文件；原 V146 精确文件和权威都保留。这里仅发布 [实际源文件对照](SOURCE-MAP.json)，20项中18项新增源码、两项原 CSV/UTF-8 包已经公开且逐字节相同。不是完整安装包、二进制下载，也没有自动迁移旧工程、Pin 或规则审批。V147 的独立用户交付另行处理，已有 V146 仍可独立使用。

## 这次真的验证了什么

- **普通库发现**：当前目录101项，新增 Bind.CSV.Stream.Portable@1 和 Bind.UTF8.Portable@1；真实命名 feed 入口计划，一份新合成工程在明确独立规则审阅后原 Gate5 通过，普通 quoted multiline UTF-8 一次实际运行值正确，3229步、峰5帧。原独立 checked transport 核验，但本轮未另做独立 IR 运行或 native；早先矩阵测试与前一个范围内五次运行另计。第一份 policy 的 E_POLICY 拒绝保留；公开例子为纠正后的独立合成规则草案，没有实际批准可复用。
- **真实普通浏览器目标**：沙箱浏览器 Chromium156 实际五项成功操作、一次旧复制 E_STALE/409 拒绝；13条调用结构边，选定阶段10分支/62节点/209边，观察前独立目标状态 NOT_EXECUTED。明确选择一条已独立批准输入，真实 source 与独立 IR 相同，5/5所选关系 MATCH，469步96事件。无自动修复、无自动审批或提交、未改变原工程权威；首次页面错误已记录并纠正，不是完整任意 GUI/工程验证。
- **显式本机 LLVM**：真实 G++12.2 本机原构建证明、两份有界 typed 例子，36次 source/独立 IR 执行，10个已检查目标文件（-O0/-O1/-O2/-O3/-Os）及12120条链接后原生结果与原独立模型完全一致，2项无效证明摘要拒绝。默认不指定优化的旧路线保留；只接受原已验证本机核心身份及实际独立 checked IR，不把本机构建充当正式官方核心/旧 Pin，不能推断任意优化或性能更快。

原本的 C 互操作也有独立实际 SDK 研究：[普通 C ABI 静态链接](../bind-ordinary-sysv-link-composition-research/README.zh-CN.md) 与 [可读 bindc 报价工作流](../bindc-static-library-workflow-research/README.zh-CN.md)（真实原库锁、明确构建和授予、44次实际及5拒绝）。它们**不是**这次 V147 已安装的可任意加载 provider 功能，也不支持完整 C/指针/FFI。

## 已有准确工具包怎么开始

先确认手上是相应真实工具包并核验原清单。已有 V146 则保持其自己的已核验入口；只有已经取得 V147 真实包才能使用下面路径：

    export PYTHONDONTWRITEBYTECODE=1
    export KIT="$PWD"
    export BIND="$KIT/bind-public-cli-release-v147-next/bind"
    python3 "$KIT/verify-scoped-kit.py"
    "$BIND" project doctor
    "$BIND" project guide --topic start
    "$BIND" project guide --topic library
    "$BIND" project guide --topic goal
    "$BIND" project guide --topic graph
    "$BIND" project guide --topic native

仅有 GitHub 源码不等于完成安装；见 [第一次运行、写程序](../START-HERE.zh-CN.md) 和 [十四目标与真实限制](../docs/GOAL-MAP-V147.zh-CN.md)。这是有限 Linux AMD64 范围，不代表成熟通用语言、任意 CSV/Unicode、任意 C/FFI、任意业务目标证明、全部 GUI、其他系统或完整历史归档。已知早先失败和元数据误判按原记录保留，不将历史重标为成功。

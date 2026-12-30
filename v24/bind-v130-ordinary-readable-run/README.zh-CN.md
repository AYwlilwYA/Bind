# V130：普通已接受工程也能用可读数据运行

V128 已有本机源码工程的 source-local run --args-text，V129 保留它并加入限定新增语句工具。本次在累计源码基础上，让另一个已存在的普通 run 路线也能显式选择可读输入。Bind 0.1、程序图、原核心、独立业务规则、批准、Pin 与真实 Gate/CAS 都不改变。

## 先选正确的工程

- 若已有自己的源码本机核心及 locator/local-pin，继续使用原 [V128 可读输入](../bind-v128-source-local-readable-args/README.zh-CN.md) 和 [V129 有限语句编辑](../bind-v129-source-local-statement-authoring/README.zh-CN.md)；不用转换工程。
- 本次新增选项只支持**原 V37 普通已接受锁定纯值工程的真实当前默认入口**，一个纯同步、无 nominal-role 范围的默认根，原独立已批准案例规则。其他内部编辑器、跨来源、备用入口、旧 Pin、历史、epoch/batch/recovery、宿主/调度/trace 等范围不接入，不自动切换引擎或扩大权限。普通旧 JSON 路线仍原样可用。

新建普通 input.bind 数据文件（示意已存在的两个参数，必须是自己原实际图的真实 ABI 输入名与类型，不猜别名）：

```text
args(
    items=[],
    subtotal=0
)
```

用真实当前已接受 Pin 明确运行：

```sh
"$BIND" run --standard bind-0.1 --workspace "$WORKSPACE" --pin "$PIN" --args-text input.bind
```

原 --args 与 --args-file 不改，三者互斥；本次只接入该实际普通原 run 路线的可读输入。复用原 V129 exact readable_args 字面量读入器：不执行 Python，也不允许函数调用、变量、表达式、位置参数、展开、重复键、多语句、Unicode隐藏别名。原文和规范数据≤1MiB，最多256命名项、深度32、原 AST≤20000；参数名必须来自真实已检查入口，最终值/类型仍由原实际 core check/run 决定。新回执独立区分文本原 SHA、规范参数 SHA 和原 args_sha256，旧 JSON 回执原样。

真实运行仍经过原检查与实际原核心执行；实际成功时重新核对已接受 Gate 的真实 checked IR、类型、入口和原版本。可信本机精确文件捕获、SQLite 只读 data_version watcher、原 DB identity 和原完整 head/engine 前后检查，不是密码学认证或跨文件原子保证。无新独立审批，不重跑已存 Gate，不写原 DB/政策/Pin，不新增 Store/CAS 或权限。

## 源码取得与导航

这是 V129 累计源码的四个模块更新及一个Python 前端辅助模块（不是新核心），并引用完全未改的 V129 workspace 和 statement authoring 两模块。七文件在本附加目录已有精确源码路径；按 [原新身份与原物理依赖](DEPENDENCY-SCOPE.json) 在**独立新完整真实源码投影**的同一 active CLI 目录准备（实际目录名 bind-public-cli-release-v122-next），不覆盖旧安装或手改原校验。已有 V128/V129 原功能留在这套累计源码中；不会自动合并其他独立附加工具。

原 V37 真正物理独立 core 及其严格核验所需的原运行时 witness 是必需条件。公开源码不提供完整原物理环境，不声明可独立重建精确原 witness。看原安装正式清单而非伪造新清单。此版本是在真实隔离源码投影与已有精确物理核心上验证；**尚无 V130 正式完整安装**。

实际源码导航可查询同一原命令：

```sh
"$BIND" project guide --route project/run --limit 8
```

新增普通 project run --pin PIN --args-text DATA 委托路径已准备源码及注册导航；真实 guide 仅为 source_preview:true、installation_verified:false。没有已核验安装时不得把该 delegate 当成实际已安装或可直接运行的证据。本次实际验证使用上面的原顶层 run，原 source-local run 则沿原独立来源路线。

## 实际验收边界

同一自有、原已合法接受普通双库 r2，只读运行旧 JSON 与新文字数据：

- 旧 JSON stdout 与已有实际 V116 原回执逐字节相同。新文字输入与旧 JSON 的真实完整核心结果、原 ProgramPin、source/graph、checked IR、值、步数、类型和入口完全相同：金额8、区间结果 Ok(10)，585步。原字节 SHA 独立，规范参数 SHA 相同。
- 真实拒绝：错误可读格式 E_TEXT；错误 subtotal 类型（字符串而非整数）由原实际核心拒绝为 E_TYPE；历史 Pin 路线 E_SCOPE。上述两成功+三拒绝实际5/5通过。原 guide 的 source-only menu 已另行真实查询，不是正式安装。
- 首个旧 JSON 尝试因隔离投影缺旧原运行时 witness 被拒绝；仅从原物理工具链恢复精确 witness 引用后再次验证，对原 profile、core 与候选字节无修改，不能据此声称初次无失败。两项既有原 witness 身份仍必须满足原检查。
- 17个普通原证据文件、13个上次与11个更早原证据文件的原始身份分别保持；无人获得额外权限、无新 Store、业务审批、Gate/CAS、native 或宿主运行。

原 V129 已实际验证的有限结构编辑和原 V128 可读参数源码字节在此次累计投影中保持，**这次没有重做那些旧结构提交或本机源码 Gate**；此前真实结果见对应历史文档。不能将其重标成本次原生或正式安装验收，普通新的可读 run 也不表示任意普通工作区都适用。

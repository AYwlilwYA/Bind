# V145：普通项目目标导航与有限引用修复

Bind 0.1 标准、旧项目和原十四目标不变。这次是经过实际独立测试的普通 CLI 增量，不是新的语言 profile。源码仓库只提供自有源码与说明；这些文件不是完整可启动安装包。当前精确 V145 Linux x86-64 实物已完成最终封存和实际只读核验，并通过独立最终物料审查；从精确封存 V144 实际直接更新到全新 V145 安装目录已经独立核验通过，见[增量更新器与说明](../bind-v145-scoped-checkpoint/README.zh-CN.md)；仓库不公开 ZIP，用户交付另行处理。不要覆盖原安装或把安装包、仓库源码、业务审批混同。原 V144 仍有原独立范围。

## 从已有项目查看目标

使用已有合法、匹配的工具包，先运行原校验器及实际当前 CLI 的 project doctor。选真实已接受 workspace 和 Pin（不是候选）：

    "$BIND" project goal catalog --workspace workspace.json --pin pin.json
    "$BIND" project guide --topic goal
    "$BIND" project goal --help

原 standard-goal-diagnose 裸命令保留。catalog / analyze / repair 使用同一原范围，查看目录不执行、不批准。具体执行必须明确已有目标与限额。实际 current goal guide 只展示本次 receipt 声明且验证的12个目标事实；其他主题不借用 V144 旧收据作为当前证明。

## 为什么同样的结果还可能是错误的？

在真实新合成 LOCKED_DIRECT 普通锁定单根应用中，独立事前编写的原业务规则通过完整 Gate18。六份强、弱独立测试目标分别明确批准（并非程序执行后生成）。真实错误引用草案未接受：所选输入最后仍为零，但值来自错误 producer；错误过程由独立目标暴露，原业务政策也 fail-fast 拒绝坏草案。强目标的基线9、错误草案9（3输入×3观察维度）实际源码/独立 IR 对照。原500个预解算证据文件保持精确。

| 实际结果 | 强独立目标 | 弱独立目标 |
|---|---|---|
| 类型合法有限候选 | 6 | 同一范围6 |
| 实际候选 source/IR 观察组 | 6×3输入×3视图=54 | 6×1输入×3视图=18 |
| 满足独立目标 | 1 | 3 |
| 原完整新业务 Gate | 实际18项通过 | 未执行 |
| 工具返回 | VERIFIED_UNIQUE_FINITE_REF_PROPOSAL；DISCARD_BAD_DRAFT_RESTORE_ACCEPTED | UNKNOWN，无建议 |

强候选恰好恢复原已接受 canonical 源码，工具建议放弃错误隔离草案。**没有新 Pin、CAS、自动批准或发布。** 弱目标不足以独立区分候选，即使原政策曾拒绝错误草案，也不能由求解器猜答案。原接受项目/批准与历史不变。

## 哪些操作实际过、哪些没有？

真实普通别名对照17条命令：两次 catalog（locked UNKNOWN；新 GraphMove CATALOG_READY），两次 analyze 都 UNKNOWN；新 GraphMove 无独立 GoalStore，实际 NOT_EXECUTED、0个 case；locked 旧无哈希 repair 同样 UNKNOWN 且不执行。新无库 GraphMove 只真实初始 Gate3，不算自动修复。

八项实际拒绝（跨两个范围，不都是 locked solver 错误）：错误请求摘要 E_INPUT、符号链接请求 E_INPUT、另一真实旧 Pin E_STALE、旧工作区 E_SCOPE、占用输出 E_OUTPUT 未覆盖、V145 内历史活动 V144 路径 E_VERSION、旧不存在别名 E_INPUT、GraphMove 请求 hashed locked 专用修复 E_SCOPE。未实际测试无正式清单/source-only 缺件或本机/epoch 的拒绝边界。没有扩大历史 scopes 的许可。

只有原精确当前普通 locked direct-large 单根、被拒的隔离草案及真实独立目标证据满足条件，才可按当前帮助提供明确 repair 请求、其审核过的原始摘要与新的证据目录；旧无哈希路由保持原意。没有独立目标、未知、多解、预算不足时不猜。不是通用 GraphMove 自动错引用修复、任意图/语言、生产批准、宿主/并发文件隔离或完整流程自动化。独立 C 研究是另一条已公开源码路线，并非本次物理安装声明。V144 历史新手、本机、GUI、多文件等实证仍属各自原范围。

[当前使用说明](START-HERE-V145.zh-CN.md) · [V144 零基础教程](../bind-v144-docs/第一次写Bind程序.zh-CN.md)。当前 active bind 和 Studio 字节与 V144 相同；变化在四个辅助组件及当前物理路径、真实清单和声明。不要仅凭 CLI SHA 认定安装版本。

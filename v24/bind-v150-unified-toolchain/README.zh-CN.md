# Bind 0.1 · V150 统一工具链源码与已核验范围

本目录为当前已独立核验的 V150 有限 Linux x86-64 工具链的精确增量源码（11912 个选定文件、11918 个实物文件、1183 个目录不计根目录）。最终收据与五项真实只读导航已核验：原文件 verifier、doctor、start/library/goal guide。仅取得真实核验工具包才可运行；本仓库没有完整机器安装包。V149 私下交付已核验，V150 私有交付仍未完成。底层 Bind 0.1、原许可证及十四目标不变。本说明不是原安装收据，也不迁移用户 Pin 或权限。

## 普通 IPv4 值库：解析、格式、子网库存预览

真实目录由103增为104项，[Bind.Net.IPv4@1 与合成子网库存示例](../bind-v150-ipv4-network-catalog/README.zh-CN.md) 三个纯值选定入口实际静态检查；新合成普通工程真实原 Gate8、8次保存后普通运行。覆盖 `/0`、`/32`、相邻、嵌套、相同范围与两种类型化错误。旧41对 source/IR 独立研究另计，本次 ordinary saved-run 不宣称重复独立 IR 或 native。无网络/路由/防火墙/配置修改、真实网络可用性或宿主权限。选中新库原作者文档保留候选时期文字，当前验收以本页与真实匹配收据为准。

取得真实核验 V150 后，在 kit 根目录先核验，使用自己独立的新工程目录：

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v150-next/bind"
python3 "$KIT/verify-scoped-kit.py"
"$BIND" project doctor
"$BIND" project library find IPv4
"$BIND" project guide --topic library
```

目录发现不等于可执行或批准；先检查具体验证过的 export 与准确依赖。`project library prepare` 是实际锁定、检查、运行所给输入和写新分离目录的操作，不仅查询。普通工程仍用独立规则和原 Gate。

## 独立因果目标与保守修复

分离的合成工程真实原 Gate8；另行显式签署独立合成目标。八个不同输入的实际 source/IR 对照一致，六个不同案例发生父阶段冲突，两例匹配。24条所选关系中只有8条已解析并匹配，其余16条因缺端点 UNKNOWN。实际 `project goal` 修复请求返回 UNKNOWN，没有候选方案、候选 Gate、新 Pin 或提交；不是自动修复。两个综合测试器 HOLD 原样保留（完整关系断言有误、最后快照变量被覆盖），仅独立确认已有真实子结果。不从结果值推断未观察路径，不修改用户权威；实际结构/目标/观察区分，已有旧研究与本次实际证据不混。

## 普通文本启动与可查指南

实际 start17 + library14 条注册路线（31）；三项真实帮助（两项复用前一阶段已核验实际记录）。普通默认自动 catalogue 和精确 GCC12.2 本机 attestation 各一份当前新4案例无目录/无锁文本草案，精确 IR 与锁相同，均未批准、未建 Store/未跑 Gate。显式 lock 无目录实际 E_INPUT。37个精确已安装扩展 source visibility 标识保留旧目录语义，不表示全部104项都逐一检查或运行。本机入口不等于替换官方 core 或迁移权限。先在 kit 外的新目录用自写程序和独立规则：

```sh
"$BIND" project plan --text-source main.bind --rules-text rules.bind --review review.json
"$BIND" project source-local plan --help
"$BIND" project guide --topic start
```

只有独立审阅完整真实规则、确认接受后才用实际返回的 start_command；无自动批准，显式目录仍为替代路线。首次两项综合 UX 检查 HOLD 保留（分页计数语义、argparse 自动换行），后续仅补剩余项，复用前两阶段真实记录。最终这一实际 UX 组合通过；不声称整个旧历史或浏览器/LLVM 全部回归再执行。实际原 CLI 临时操作改变目录时间戳的历史证据保留，未恢复时间；最终独立严格物理身份、全部选定文件与最终只读导航实际核验通过。

分页时 `omitted_routes` 是本页之外的总条数（`total_routes - returned`），不是从当前 offset 到末尾的剩余条数。例如总17条，第一页 offset=0/returned=16/omitted=1，末页 offset=16/returned=1/omitted=16。判断结束用 `offset + returned >= total_routes`；否则按实际 returned 增加 offset，并核对各页 `full_topic_sha256` 相同。

[源码映射](SOURCE-MAP.json) 为精确33项改变源码/自有合成草案/说明加3份作者导航声明；不是独立完整安装器，不含原物理清单、收据、真实权威数据库、批准密钥/Pin、原始实际测试日志、第三方源码或生成机器码。旧 [V149](../bind-v149-unified-toolchain/README.zh-CN.md) 的实测优化、固定时长及冷启动仍为历史证据，不能当作本轮重跑的测试。[作者入门](../bind-v150-docs/START-HERE-V150.zh-CN.md) · [原十四目标进展](../docs/GOAL-MAP-V150.zh-CN.md)。

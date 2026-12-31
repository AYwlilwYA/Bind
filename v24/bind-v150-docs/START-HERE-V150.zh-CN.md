# Bind 0.1 当前统一工具链
先核验工具链，再使用普通项目。没有匹配当前实际收据时，仅显示候选入口，不宣称通过。
    set -eu
    export PYTHONDONTWRITEBYTECODE=1
    export TMPDIR="$(mktemp -d /tmp/bind-work.XXXXXX)"
    export KIT="$PWD"
    export BIND="$KIT/bind-public-cli-release-v150-next/bind"
    python3 "$KIT/verify-scoped-kit.py"
    "$BIND" project doctor
    "$BIND" project guide --topic start

已有精确库的普通文本在 kit 外新目录，直接 `project plan --text-source main.bind --rules-text rules.bind --review review.json`。真实回执和独立规则审阅后才使用精确 token 接受；无隐式批准。本机源码仅确切原 attestation，查同一现有 guide 的自动目录及显式替代路线。库声明不等于可调用或权限：
    "$BIND" project library find IPv4
    "$BIND" project library inspect Bind.Net.IPv4@1
    "$BIND" project guide --topic library
    "$BIND" project guide --topic goal

[IPv4 值解析与子网库存预览](../bind-v150-ipv4-network-catalog/README.zh-CN.md) 是有限纯值和合成规则，不操作网络或改原配置；prepare 实际锁定、检查、运行所给输入并写新分离目录，不作发现用、不为业务批准。独立因果目标与有限候选修复均需真实现行证据、原 Gate 和显式权限；不宣称自动提交或完备任意程序。历史 [V149](../bind-v149-docs/START-HERE-V149.zh-CN.md) 保留，当前实际范围仅以匹配本次真实收据为准。新工具链不迁移原项目/Pin。原核心、标准、许可证不变。

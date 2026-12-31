# Bind 0.1：当前普通项目工具链候选

先取得实际匹配工具包，再核验自己的版本：

    set -eu
    export PYTHONDONTWRITEBYTECODE=1
    export KIT="$PWD"
    export BIND="$KIT/bind-public-cli-release-v151-next/bind"
    python3 "$KIT/verify-scoped-kit.py"
    "$BIND" project doctor
    "$BIND" project guide --topic goal

本次候选尝试在真实完整 source/IR 生命周期中，以独立目标与实际唯一同祖先异兄弟调用作证，允许有限搜索比较缺失预期上下文。不把缺失端点改成已匹配，不猜测未观察路径；多义或证据不足须 UNKNOWN。候选仍未获批准，不自动接受/提交。只以本工具包匹配实际收据说明验收范围，未有收据时不得称通过。旧 V150 [真实历史](../bind-v150-docs/START-HERE-V150.zh-CN.md) 保留，当前新工具链不迁移原项目、Pin 或批准。底层标准 Bind 0.1 与原许可证不变。

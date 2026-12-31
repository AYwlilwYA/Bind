# Bind 0.1：普通 IPv6 标准库和有符号 i64 优化候选

    set -eu
    export PYTHONDONTWRITEBYTECODE=1
    export KIT="$PWD"
    export BIND="$KIT/bind-public-cli-release-v152-next/bind"
    python3 "$KIT/verify-scoped-kit.py"
    "$BIND" project doctor
    "$BIND" project guide --topic library

候选 Bind.Net.IPv6@1 包包含六个纯地址/CIDR 入口，精确使用已有 IPv4 依赖，无网络访问或宿主授权。旧 V149 独立原 source/IR 1496 个案例、2992 次真实调用是单独历史证据；不可视为当前安装 Gate 或运行证明。普通库发现、入口检查、独立规则审批和原始实际运行是不同阶段。例子仅为新独立规则草稿，无审批或项目迁移。候选五级 -O 有符号 i64 仅限精确受检 ABI、操作与机器码验证子集，不能视为全语言或当前实际优化验收。原 V151 因果诊断及其历史保持，当前只以匹配收据说明验收范围。底层 Bind 0.1 与原许可证不变。

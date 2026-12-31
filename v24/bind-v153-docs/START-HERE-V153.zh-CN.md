# Bind 0.1：导览修正候选

    set -eu
    export PYTHONDONTWRITEBYTECODE=1
    export KIT="$PWD"
    export BIND="$KIT/bind-public-cli-release-v153-next/bind"
    python3 "$KIT/verify-scoped-kit.py"
    "$BIND" project doctor
    "$BIND" project guide --topic library
    "$BIND" project guide --topic native
    "$BIND" project guide --topic start

原 V152 已有实际执行证据，但其导览声明中一组超过24项，故不展示事实；旧预览和证据保留。这里仅移动四个新声明至同一 start 主题下原有普通本地原生组，限制和导览程序不改，旧项目权威不迁移。新实际验收以匹配收据为准，历史 V152 执行数不冒充本次重跑。底层 Bind 0.1 和许可证不变。

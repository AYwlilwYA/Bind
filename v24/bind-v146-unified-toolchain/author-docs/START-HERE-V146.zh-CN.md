# Bind 0.1 当前统一工具链

先验证实际安装，再使用普通项目入口。此候选未有匹配当前实际收据前，不宣称新功能已验证。

    set -eu
    export PYTHONDONTWRITEBYTECODE=1
    export KIT="$PWD"
    export BIND="$KIT/bind-public-cli-release-v146-next/bind"
    python3 "$KIT/verify-scoped-kit.py"
    "$BIND" project doctor
    "$BIND" project guide --topic start

继承 [V145 普通项目与目标入口](../bind-v145-docs/START-HERE-V145.zh-CN.md) 与 [V144 新手和多文件入口](../bind-v144-docs/START-HERE-V144.zh-CN.md) 的原范围；命令使用上面当前 BIND，不运行历史入口。所有原历史测试不计作当前实测。查看实际帮助：

    "$BIND" project goal --help
    "$BIND" project guide --topic goal
    "$BIND" compile --help

新增源码候选为普通图流查询、独立上下文目标观察及显式 LLVM 编译选项。只按原实际帮助和当前真实独立收据判断范围；不推测支持其他类型、目标、编译器或运行环境。原来不指定优化选项的编译路径不变。临时目录必须可信、独立并位于工具链和项目目录之外。原业务审批和项目 Pin 不自动迁移；未实际执行、缺少证据或多解时保留未知。当前事实仅由单独真实收据提供。

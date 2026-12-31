# Bind 0.1 当前统一工具链
先核验工具链，再使用普通项目。没有匹配当前实际收据时，仅显示候选入口，不宣称通过。
    set -eu
    export PYTHONDONTWRITEBYTECODE=1
    export TMPDIR="$(mktemp -d /tmp/bind-work.XXXXXX)"
    export KIT="$PWD"
    export BIND="$KIT/bind-public-cli-release-v149-next/bind"
    python3 "$KIT/verify-scoped-kit.py"
    "$BIND" project doctor
    "$BIND" project guide --topic start

参考 [V148 普通项目指南](../bind-v148-docs/START-HERE-V148.zh-CN.md)，使用当前 BIND，不运行历史入口。候选新增固定时长解析与明确保留期限预览，及显式有限标量多定义 LLVM 优化。先查看现有普通入口：
    "$BIND" project library find Time.Duration
    "$BIND" project library inspect Bind.Time.Duration@1
    "$BIND" project guide --topic library
    "$BIND" project guide --topic native
    "$BIND" compile --help
普通文本项目优先使用现有 project plan --text-source main.bind --rules-text rules.bind --review review.json（无需手填库目录/锁），检查真实完整规则并独立授权后再 start；另有未批准的冷启动示例 [main.bind](../bind-v149-time-duration-catalog/examples/cold-text/main.bind) 和 [rules.bind](../bind-v149-time-duration-catalog/examples/cold-text/rules.bind)。本地核心仅以原 attestation 证明范围为准。库声明/解析不是实时执行；固定时长不支持完整 ISO 8601 或隐式读时钟。示例 [保留期限](../bind-v149-time-duration-catalog/README.zh-CN.md) 为合成未批准草案，不自动删除或改业务数据。新优化只限明确支持的已检查纯标量调用图，不是任意语言或任意优化；原不指定优化以及单定义旧行为保留。本地构建仅原精确证明范围，不等于正式安装或任意核心替换。真实范围以匹配当前实际收据为准，V148 历史不计作本次运行。原核心、语言标准和项目审批/Pin 不自动迁移。

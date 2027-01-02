# 我能用当前 Bind 工具直接读写文件吗？

先看清楚工具的能力和程序权限，再动手，不要借助 Python 偷换执行方式。Bind 的程序主体是已接受的对象图；CSV、JSON、路径、时间等纯值库并不自动赋予访问磁盘的能力。

本目录提供一个可选只读前置检查器，不是新语言标准、编译器或文件权限授予器。它不迁移程序、运行程序、接受独立业务规则、读写用户的输入输出文件，也不自动切换安装。

## 1. 从公开源码学习工具开始

从完整公共 Git 仓库根目录，若已有原学习目录，直接使用其真实路径：

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    (set -C; "$REPO/bindlang" context --repo "$REPO" --learning "$HOME/BindCurrent" > new-tools.json)
    python3 -B "$REPO/v24/bind-g10-file-preflight/file-preflight.py" \
      --repo "$REPO" --context "$REPO/new-tools.json" diagnose

`new-tools.json` 必须是自己新建的路径，不要覆盖现有 context。实际支持的是已注册并通过原 tool-info 核验的 legacy/current/current-flow 工具。

- `ok:true` 仅表示诊断成功。
- `file_route_supported:false` 表示这里的普通 source-local 图权限只支持纯值计算，不支持正式项目的实际文件 provider。
- 若工具随后必须读写文件，使用相同命令的 `require-file` 子命令。公开 source-local 路线明确返回非零退出和 E_SCOPE，不偷偷执行 Python、导入额外库、复用已接受的其他工程或 grant。

三个已注册公开源码身份的原 tool-info 都做了真实核验，诊断只使用其实际公开身份。正式工具与学习工具不可互换；固定原 launcher/身份变化会拒绝，需要明确更新诊断工具的版本约束。

## 2. 已有真实正式 V186 文件项目

这个路线不适用于只有公开源码而没有正式安装的人。若你已经拥有真实且独立核验的完整 V186 工具安装，而且已经按[原正式 CSV 文件入门](../bind-v163-file-and-locked-flow/FILE-WORKFLOW.zh-CN.md)建立自己的文件工程，只读检查当前工程：

    BIND="$KIT/bind-public-cli-release-v186-next/bind"
    python3 -B "$REPO/v24/bind-g10-file-preflight/file-preflight.py" \
      --installed-bind "$BIND" --directory "$HOME/warehouse" diagnose

真实原入口执行 `project file cases`。它必须通过原程序身份、现有规则和文件项目检查。只有该特定项目得到有效结果才给出 `file_route_supported:true`。若需要明确核对旧 Pin 而非当前 Pin，可追加原项目真实 `--pin`；不猜测或刷新 HEAD。

此检查仍不授予权限，不运行程序，没有任何实际输出文件。能力范围是原正式有限 CSV 文件项目，不是任意文件系统或通用 JSON 文件 I/O。实际运行仍走原正式命令：

    "$BIND" project file run --directory "$HOME/warehouse" --case normal \
      --grant stdlib-stream --input normal.csv --output new-output.csv

文件及有限用例必须已经明确获准，新输出必须不存在。对新输入使用原教程里的明确独立契约摘要和合法参数。不能自动替换 Gate、推断用户同意、将库专用 API 当成万能 provider。

## 3. 当前缺口

公开普通 source-local 只读/纯值路径和正式文件执行路径有真实身份与权限差异；此副入口只是让当前用户立即得到可操作的诊断，不把通用文件能力虚标为完成。下一步应使原 provider 自身能通过公开源的可复现构建与独立权限审查，再将它接入普通图工作流。

补充：现有普通纯值路线身份仍不变。公开源码另提供[独立有限 JSON 文件工具](../bind-public-local-file-core/README.zh-CN.md)：真正新构建的 core、独立规则、原 checked IR 和逐次授权，不需要正式二进制。但不将它注册为纯值项目的宿主权限，不是通用 Store/CAS 文件工程。

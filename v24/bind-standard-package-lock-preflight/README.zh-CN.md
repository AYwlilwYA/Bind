# Bind 0.1：新依赖锁的标准选项（源码候选）

普通开发继续用 bindlang 的项目入口，先独立规则、后接受程序图。无需选择内部 profile。对确实需要手工检查独立库依赖的开发者，本候选新增：

    "$TOOL" package-lock --standard bind-0.1 --package "$LIB/Bind.Decimal.Fixed@2.json" --package-entry parse --library-dir "$LIB" --output NEW.lock.json

TOOL 为明确绝对路径，避免 Bash 的 bind 内建命令；LIB 为真实本地库目录。锁检查通过不是接受程序或证明所有业务规则通过。该命令必须使用明确验证过的当前安装组件；仅下载仓库源码不包含这些安装二进制。原不带标准参数的历史路由完全保留，以保证旧工具行为。不能把标准选项和显式核心/哈希一起使用。

实际独立候选27条命令中14成功、13预期拒绝；另未改原投影4条命令2成功、2默认旧核心拒绝。Decimal@2与@3的新标准选项、显式精确V37均得到相同锁字节和派生图；旧默认核心继续拒绝 break。当前公开工具尚未接入此候选。候选仅在独立源码副本与现存精确 V19 和 V37 组件上验证了 detached package-lock。原旧行为、旧库、已接受项目、业务规则和语言标准不变。当前 source-local 工作区仍需在下一次统一发布中完成完整组件哈希闭包和真实重新验证；不能直接覆盖单个文件使用。新的源码候选不含旧项目 Pin、安装清单、私有二进制或授权。

## 开发者复现

在独立新目录 BASE 中创建原当前521源码投影 source，非正式安装；其中 package_resolution.py 原 SHA 38781a7ec112a9452c6c0af4eea642f323f4765f9c9a474f776efb865be62b4c。使用现存正规验证的正式工具组件普通文件精确副本：V19 shared/bind-core、V37 bind-core-flow-fix、其原 helper 和 kit/manifest.json；保持原层级与 SHA。不能用源码新编译产物替代精确正式已锁身份。未复制/伪造安装级 manifest 或签名。实际测试仅用这四个额外文件的名义选择和严格检查，不是运行完整安装或 native compile。

先用原 helper（未覆盖）运行下列四个命令并保存当地 stdout，不写回原库：

    mkdir "$BASE/evidence"
    B="$BASE/source/bind-public-cli-release-v169-next/bind"
    CORE="$BASE/source/bind-v37-flow-fix/bind-core-flow-fix"
    SHA=72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
    for v in 2 3; do
      name=baseline; [ "$v" = 3 ] && name=baseline3
      "$B" package-lock --package "$LIB/Bind.Decimal.Fixed@$v.json" --package-entry parse --library-dir "$LIB" --output "$BASE/evidence/$name.lock" > "$BASE/evidence/$name.stdout"
      # Expected legacy E_OP, rc1 and no lock; retain stdout.
      "$B" package-lock --package "$LIB/Bind.Decimal.Fixed@$v.json" --package-entry parse --library-dir "$LIB" --output "$BASE/evidence/$name-v37.lock" --core "$CORE" --core-sha256 "$SHA" > "$BASE/evidence/$name-v37.stdout"
      # Expected rc0; retain stdout and lock.
    done

使用本目录候选源码替换 BASE 新建副本 helper，保持其他文件原样；切勿覆盖生产学习工具或正式安装。随后以已有明确合成测试 Pin 的普通文件路径运行：

    PYTHONDONTWRITEBYTECODE=1 python3 -B verify-detached.py "$BASE" "$LIB" "$SYNTHETIC_TEST_PIN"

需要真实旧 Decimal@2 及新只读 Decimal@3 的固定候选库和声明依赖；新库若尚未公布，测试只在已验证的独立开发副本使用，不要伪造它。测试对比同一版本 default/explicit/standard 派生图 SHA 与锁字节，实际原 named check 和正常/精度错误值，确认输出不创建或覆盖、错误标准/参数冲突、错误 core SHA、Pin 拒绝，原测试 Pin 字节不变。该测试不改变任何已接受程序。

下一次统一发布必须重新验证 source-local 模块、readable、quickstart、CLI、Studio、可选 WAL 面板及真实公开工具注册。历史学习描述符/旧工程由原工具处理，不迁移。

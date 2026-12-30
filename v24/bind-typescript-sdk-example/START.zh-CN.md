# 第一次导入 TypeScript

Bind 依然只有一个程序图。这里是把已经写好的 TypeScript 导入 Bind 的兼容工具，不是另一套 Bind 语言。

## 1. 一次性准备本机依赖

请在自己解压的、可写入的 Bind 安装副本中操作。先设置当前安装目录实际的 bind 命令路径（以下 BIND 假定已经设好）。

    "$BIND" typescript-sdk status

需要本地 Node 和已经获取的**官方 TypeScript 5.9.3 npm 归档** typescript-5.9.3.tgz（不是任意版本的全局 tsc）。准确文件大小 4377468 字节，SHA256 10e108c9cf7d5f2879053dff18515fb405abf2ccef63eaaf017d9c571687a1d3，官方许可 Apache-2.0。安装包不分发这个第三方归档。自行通过正常渠道取得该版本文件后，明确给出本地路径：

    "$BIND" typescript-sdk install --archive "$HOME/Downloads/typescript-5.9.3.tgz"
    "$BIND" typescript-sdk status --verify

看到 installed_dependency_ready:true 和 actual_compiler_verified_now:true 即本次准确依赖及实际官方编译器校验通过。不会联网，不运行 npm 安装脚本，不覆盖已有不同文件；已准确安装可重复运行。如失败请检查文件与安装目录完整性，或使用新的安装副本，不强制覆盖。

## 2. 创建第一个 TypeScript 例子

以下 ROOT 是你的 Bind 安装根。例子生成一个全新的目录，包含 main.mts、经过准确验证的两个项目 SDK 文件，以及本地源清单。它不会批准业务规则或建立 Bind 工程。

    python3 "$ROOT/bind-typescript-sdk-example/prepare-demo.py" --directory "$HOME/bind-ts-first"
    cd "$HOME/bind-ts-first"

main.mts 的核心就是：

    export function total(a: bigint, b: bigint): bigint {
        return add(a,b);
    }

其中 add 是 Bind 已审核过的 TypeScript bigint/i64 检查 SDK，避免默默把 JavaScript 任意精度 bigint 和 Bind i64 当成完全相同。

导入源，生成一个 Bind 0.1 唯一程序图候选及原始语义来源证据：

    "$BIND" translate-language --from typescript --to bind --profile typescript-readonly-package-v1 --standard bind-0.1 --source-dialect typescript5.9 --source-abi none --source project.json --target-package Import.TS.Hello --target-version 1 --entry main.total --output program.json > import.json

例子有三个独立合成测试规则：(2,3)→5，(-3,1)→-2，(0,0)→0。只有你明确同意这个合成例子规则，才执行下面建立工程的命令，不表示其他真实业务获得批准：

    "$BIND" init --standard bind-0.1 --source program.json --policy policy.json --approved-spec-sha256 008d88aeea89b8e14399fecfdebfb0944615f8a9770b9daf11a16e6850704290 --workspace workspace.json --database store.sqlite > init.json
    python3 -c 'import json;print(json.dumps(json.load(open("init.json"))["program"]))' > pin.json
    "$BIND" run --standard bind-0.1 --workspace workspace.json --pin pin.json --args '{"a":2,"b":3}'
    "$BIND" compile --standard bind-0.1 --workspace workspace.json --pin pin.json --output result.elf
    ./result.elf --args '{"a":2,"b":3}'

实际执行返回 5。不是把 TypeScript 当作第二个需要维护的 Bind 权威源。

## 3. 反投影回 TypeScript

    H=$(python3 -c 'import json;print(json.load(open("import.json"))["identity_map_sha256"])')
    "$BIND" translate-language --from bind --to typescript --profile typescript-readonly-package-v1 --standard bind-0.1 --source-dialect typescript5.9 --source-abi none --source program.json --standard-base-source program.json --identity-map program.json.origin.json --expect-map-sha256 "$H" --output projected

生成的 projected/main.mts 与当前图实际语义一致，并经过官方 AST 的再次导入校验。

如果你在外部 TypeScript 工作区先编辑 .mts，再想重新导入，可以生成一个**新**清单而无需手写哈希：

    python3 "$ROOT/bind-typescript-sdk-example/manifest.py" --directory "$PWD" --kind readonly --file main.mts --file bind_i64.mts --file bind_value.mts --output project-next.json

然后导入 project-next.json 到新的输出路径。已有 Bind 工程不会因此被覆盖或迁移；Bind 自己的图改动仍使用原工程小提交与业务 Gate。--kind generic / discriminated 分别对应另外两个实际兼容项目范围；要明确列出所有模块。不是任意 TypeScript/JavaScript 都能转换；数字 number/f64 历史入口还不能以现有 Bind 0.1 普通标准工程通过完整检查，单文件历史 checked-i64 入站不等于双向支持。

# Bind 0.1 V64 当前完整安装的普通库工作流
保留原 V82（实际历史 V61）库目录和 V85 原冻结辅助脚本。此当前完整安装辅助脚本复用原精确 manifest 入口选择、原目录 stage、真实 package-lock/check/run、原 Project/Gate/CAS。尚未公开的 CSV 只记为完整安装源；不声称当前源码预览含该包。历史显式 CLI 的 manifest 没有新包时保持旧目录；新目录仅追加一个已核当前manifest及原包源码/签名的 Bind.CSV@1，不更换旧坐标、不自动下载、无授权。

    ROOT=/path/to/Bind-V64-independent
    B="$ROOT/bind-public-cli-release-v64-next/bind"
    W="$ROOT/bind-v64-library-workflow-active/source/library_project.py"
    python3 "$W" --root "$ROOT" --bind "$B" find CSV
    python3 "$W" --root "$ROOT" --bind "$B" prepare --package "$ROOT/bind-v84-stdlib-csv/fixtures/matrix.json" --entry main --directory ./csv-project --args-file "$ROOT/bind-v84-stdlib-csv/fixtures/demo-args.json"
    python3 "$W" --root "$ROOT" --bind "$B" run --directory ./csv-project

完整历史安装可省略 --bind 自动定位唯一精确当前 manifest。精简安装并不含全部历史 manifest，因此须显式 --bind 指定该安装内的精确当前入口；自动定位会拒绝缺失历史链而不会猜最新。精简安装也须实有此helper、V61历史目录manifest、当前manifest及所选全部包；不具备闭包时应按原校验拒绝。

CSV格式化调用本身无库依赖；上述原往返应用显式依赖原Bind.Std@9的解析器，预期见 demo-expected.json，锁应包含准确CSV1与Std9。真正创建业务权威仍需明确独立政策及原 approved-spec-sha256；普通 detached prepare 并非业务批准。原升级能力、现行CLI/manifest身份和历史--bind显式选择见原V85说明。不得改源码哈希或权限来跳过拒绝。

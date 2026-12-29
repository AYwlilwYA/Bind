# V29 从哪里开始？
Linux/WSL，先找到整个安装目录里的 `bind-public-cli-release-v29-next/bind` 。[上一版中文从零教程](START-HERE.zh-CN.md)仍有效，以下用 bin 表示当前完整路径。

1. 还不懂 Bind 的程序图？从 START-HERE.zh-CN.md 的 hello 和 new-project 开始。新建稳定节点工作区可加 `--edit-profile node-edit-v1`；旧工作区不会被悄悄改成新版本。详见 [稳定节点实际练习](NODE-WORKSPACE.zh-CN.md)。
2. 单文件纯值程序，支持静态记录类型、break/continue 和持久 Map：

    bin check --source program.json --language-profile pure-persistent-v31
    bin run --source program.json --language-profile pure-persistent-v31 --args '{}'
    bin compile --source program.json --language-profile pure-persistent-v31 --output app.elf
    ./app.elf --args '{}'

有参数就按 check 返回的 ports 提供实际值。非 i64 固定位宽需准确 typed literal；不确定先检查，不猜类型。此命名入口不是外部宿主/异步/所有ABI的万能模式。

3. 项目太大？AI先按具体快照建立/查询局部派生索引，不必每条查询都读原始图：

    python path/to/new/graph_index.py build --source application.json --cache-dir local-private-cache > build.json
    python -c 'import json; print(json.dumps(json.load(open("build.json"))["program"]))' > pin.json
    python path/to/new/graph_index.py query --cache-dir local-private-cache --pin pin.json --request '{"relation":"context","select":"main","max_bytes":8192}'

缓存只对应明确pin，不代表当前最新头或业务正确性。真正修改仍用原 preview+commit，先检查影响。不分享缓存/密钥。跨包依赖与签名必须显式选择自有包和新参数，详见对应组件说明及实际测试。
4. C++导入（闭合受限示例见 bind-cpp-executable-v32/examples/billing.cpp）：

    bin translate-language --from cpp --to bind --profile cpp-gcc14-closed --cpp-namespace billing --cpp-entry-symbol _ZN7billing5quoteEi --source billing.cpp --output new.json
    bin check --source new.json

入口符号可以用本地 GCC 编译对象后用 nm 查。check 返回实际稳定 PortID 和类型；按实际端口传入值，不手猜 p0。导入会产生新图和真实映射，不直接修改工作区。当前并非完整C++。

[实际完整操作和准确参数说明](V29-OPERATIONS.zh-CN.md)。

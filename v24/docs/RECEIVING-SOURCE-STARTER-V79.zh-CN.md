# 第一个完整的小应用：月度收货汇总
从已验证的 Debian Linux x86-64 源安装开始，按[基础安装](PURE-SOURCE-STARTER-V79.zh-CN.md)准备准确本机工具链。在源码仓库根目录的终端，选择尚不存在的安装目录：

    python3 v24/install-pure-starter-v79.py "$HOME/bind-receiving-starter" --pure-libraries

把下面的命令逐行复制到终端。应用读入合成 CSV 字节，使用六个明确版本普通库，不访问数据库、网络或当前时钟。输入文件由你自己选；不是文件访问授权。新开终端需重新设置变量。

    K="$HOME/bind-receiving-starter"
    B="$K/bind-public-cli-release-v24-next/bind"
    C="$K/bind-v37-flow-fix/bind-core-flow-fix"
    H=72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
    A="$K/bind-v106-receiving-app"
    mkdir "$HOME/receiving-practice"
    cd "$HOME/receiving-practice"
    python3 "$A/prepare_args.py" "$A/examples/example-input.csv" 2024 2 > input.args.json
    "$B" package-lock --package "$A/receiving.json" --package-entry run --library-dir "$K/library" --core "$C" --core-sha256 "$H" --output receiving.lock.json
    "$B" check --package "$A/receiving.json" --package-entry run --library-dir "$K/library" --library-lock receiving.lock.json --core "$C" --core-sha256 "$H"
    "$B" run --package "$A/receiving.json" --package-entry run --library-dir "$K/library" --library-lock receiving.lock.json --core "$C" --core-sha256 "$H" --args-file input.args.json --budget 50000000 > receipt.json
    python3 "$A/extract_csv.py" receipt.json > report.csv
    cat report.csv

预期四行（另有标题）：A 1单0.015 kg/0.02，B 2单1.010 kg/1.00，TOTAL 1单2.500 kg/3.08，合计4单3.525 kg/4.10。所有数值是合成练习数据，不是实账；接受你的真实业务前应独立定义目标并明确批准。本练习没有创建已批准工作区，也不承诺任意业务正确性。修改一份自己的 CSV 可以运行独立输入，错误请看实际 receipt，不会隐式修正。

当前这份**公开源码入门**没有完整历史安装清单/原生链接工具链；统一 `project library` 当前包装器仍要求准确版本化安装清单，不伪造、不关闭校验。用上述普通解释入口。已验证的精简/完整 V79 工具链另有[自动暂存六个精确依赖的工作流](../bind-v107-current-library-workflow/README.zh-CN.md)与独立原业务 Gate/native。本教程不宣称它们都含在源码入门。

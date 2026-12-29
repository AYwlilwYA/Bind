# Bind 独立入门工具包

[返回新手教程](START-HERE.zh-CN.md) · [公开源码构建](../README.md)

## 怎样获取？

V26 Starter 是已实际验证的独立 Linux x86-64 / WSL 入门包。它不需要先安装 V22、V23、V24 和 V25。**此仓库目前还没有公开二进制 Release 附件。** 如已有维护者提供的 Bind-V26-Starter-Kit.zip，按下文校验并解压；还没有该包的访客，可以从本仓库源码构建普通程序试用版。

- [GitHub Releases](https://github.com/AYwlilwYA/Bind/releases)：公开发布附件时应在这里核实文件与发布说明；现在不要把 GitHub 自动生成的 Source code ZIP 当作可直接运行的入门包。
- [当前公开源码预览](../README.md)：从 GitHub clone 后自行编译，支持范围与精确预编译 kit 不完全相同。
- 完整历史开发 kit：面向进阶测试，包含更多精确历史运行时和证据，不是新手第一步。

已验证的 V26 Starter 候选文件名 Bind-V26-Starter-Kit.zip，2,422,001 字节，SHA256:

    d7827c478c2eee69625441363b562bbe4d8d6e262d7bc6b983e3829903fafedd

从维护者指定渠道取得此版本后，用 sha256sum 核对整包。如果维护者发布后续 starter，应以对应正式版本的摘要为准，不混用历史校验值。

## 怎样运行？

解压到一个新目录，并在同一台 Linux x86-64 或 WSL Linux 环境中运行：

    cd Bind-V26-Starter
    python3 verify_starter.py
    ./bind --help
    ./bind run --source docs/examples/hello.bind.json --args '{}'
    ./bind run --source docs/examples/add.bind.json --args '{"x":3,"y":4}'

结果分别为 hello bind 和 7。压缩包内四篇教程已经按独立入门包重写，普通运行需 Python3 与兼容 Linux 系统库；C 外部编译需 GCC，JS 执行需 Node，直接标量原生链接需相应系统工具链。不会自动安装或下载依赖。

## 第一次编辑与编译

按包内 START-HERE.zh-CN.md 第5节创建新的独立算术练习工作区，查看页面、预览和提交。

    python3 docs/examples/setup-demo.py --kit "$PWD" --output "$HOME/bind-tutorial" --accept-example-policy
    python3 bind-public-cli-release-v26-next/studio.py --workspace "$HOME/bind-tutorial/workspace.json" --allow-run --allow-commit

同一个加法对象的解释执行、C 和 JavaScript 派生编译与直接标量 ELF 在新目录实际都返回7。入门包原生示例使用 --emit executable，生成的 ELF 采用位置参数（例如 ./add.elf 3 4），而完整历史 kit 的 shared-native-executable 不在本包。

入门包实际独立解包核验232个文件，真实 HTTP/Node DOM 练习完成正确的新参数派生修改、旧规则通过且批准保持，错误修改被拒。没有宣布真实 Chromium 视觉或完整桌面 GUI 支持；备用核心、完整共享原生链接 kit、任意外部库或历史证据均不在本文档的入门范围，不应被误认为完整 V26 记录的所有能力。

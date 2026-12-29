# Bind 0.1 / V55 原创源码预览

V55 是已实际验证的工具链实现更新号，语言标准仍为冻结的 Bind 0.1。它不是另一门语言。保持既有许可证和已有代码历史；本次只添加/更新原创源码、标准库源程序与可复现源码检查，不公开历史安装包、第三方软件归档或私人测试证据。

## 想直接编程

目前 GitHub 提供**源码预览**，并非一个下载即可完整工作的 V55 发布包。精确安装版需要维护者提供的另行验证的运行时和工具链。这里不虚构一个公开的二进制下载地址，也不保证任意旧包组合可运行。

在已验证 Linux x86-64/WSL 完整 V55 安装中，找到 bind-public-cli-release-v55-next/bind 可执行文件。以下用 B 表示其完整路径：

~~~sh
"$B" new-project --standard bind-0.1 --template add --describe
"$B" new-project --standard bind-0.1 --template add --directory ./practice --demo-policy add-three-cases-v1
cd practice
"$B" run --workspace workspace.json --pin pin.json --args-file input.json
python3 "$(dirname "$B")/studio.py" --workspace workspace.json
~~~

原示例独立规则仅用于练习，不代表用户实际业务。V55 的普通纯图形移动工程须在新项目中显式选用原有 graph-move-editor 功能；图形编辑此版只静态检查，接受小提交仍用原 CLI 及原独立业务门禁。不隐式更改旧工作区、批准或库锁。V55 没有后来实现版本的一键图形模板或 GUI 二次确认提交功能。

## 可复核的源码

在本源码预览仓库根目录：

~~~sh
python3 v24/verify-v55-source.py
v24/bind-public-cli-release-v24-next/bind --help
v24/bind-public-cli-release-v24-next/bind new-project --standard bind-0.1 --template add --describe
sh v24/build-standard-pure-v55.sh /path/to/new-build
python3 v24/v55-tests/smoke_pure_core.py /path/to/new-build/build/bind-core
~~~

帮助与模板描述无需完整运行时且不创建工作区；完整项目创建和原生/Studio 仍需对应精确 kit。纯核心构建复用已公开且固定的原始 V31 源码与类型检查补丁，再应用 V55 使用的 V37 flow-fix loader 原始源码补丁。需要 GCC/G++ 14、GNU make、zlib 静态开发文件、Linux 开发头和 Python 3。源码重建后的二进制可能有自己的实际 SHA；绝不能改写旧精确安装版的运行时哈希或伪造匹配的原生 kit。本单独构建用于普通核心源码核验与解释运行；不声称由此独立构建出全 V55 工作区/所有原生/平台库。

当前 CLI、Studio 原创源码沿用既有目录 bind-public-cli-release-v24-next，只为保留源码预览路径稳定；实际内容来自已验证的历史 V55 目录。Git 历史中的 V31 仍原样。前端可选的旧解释器、原生对象、编译器 AST 外围依赖、实际 C/Java/TypeScript 工具、第三方库或已批准平台能力并非全部由本仓库源码闭包提供。若你已获得精确 V55 完整安装版，可以执行：

~~~sh
python3 v24/verify-v55-source.py --installed-v55 /path/to/Bind-V55
~~~

该操作只读核验本次公开源文件在此版本中的原始身份，不安装、不改写、不授予任何权限。安装版中另有产品实现文件及运行时，本预览并未全部选择公开。

## V55 已验证能力与未完成部分

Bind 以一份程序图权威持有 DefID、PortID 和稳定语义节点；函数签名连接、同一函数内真实移动和复制、显示排列与机器求值顺序分离、带原独立业务验证的小提交等已经在明确实现范围内测试。人可读取共享定义、原调用和图形节点，不能把静态预览误称已通过业务门禁。同一标准下仍有明确且不完全互相组合的实现范围。

这些能力仍非完整生产级语言：一般动态调用、宿主权限/异步组合、任意 C/C++/Java/TypeScript、整个 Linux 内核移植、完整平台生态及所有语义自动纠错没有被证明完成。原14目标保持原文，不把内核、自举或 token 计数当最终目标：[原语言目标](../bind-selfhost-v2/docs/LANGUAGE-GOALS.md)。冻结规范基线 SHA256 a89f4c878f649afe7d8a2b0b69dcefcc20fb57cb742d03e8f2c5e71884244bd3；当前实现不是规范全部满足的声明。

## 许可和范围

原项目 MIT + NO CLAUDE License (MITNC-1.0), LicenseRef-MITNC-1.0 保持不变，见仓库根 LICENSE。原已公开的第三方文件保留其原有独立许可；本增量不复制第三方发行包、其他项目源码、私密业务测试、历史数据库、密钥、下载凭证、ELF 或运行时二进制。源锁仅记录实际源码的路径、文件 SHA、既有可复用内容及版本归属。

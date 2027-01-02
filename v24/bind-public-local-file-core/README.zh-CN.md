# 从公开源码把一个真实 JSON 文件读进 Bind，再写出新文件

这个独立源码工具用于当前有限的实际文件运行。它使用原 Bind 0.1 文件 cursor provider、原源检查器和独立 checked IR；不是 Python 替代 Bind 运行，也不是正式安装或已接受 Project 的新版本。

程序图表达读入、解析、规范化、写出。这里的 normalize.bind 是可阅读草案，normalize.graph.json 是原 Bind 草案解析器实际转换得到的程序图。例程对外只有两个已知调用能力（读 byte cursor、写 byte cursor）；其余计算在 Bind 内。只有在独立规则全部验证、实际源运行与独立 IR 运行一致之后，才独占发布新文件。

## 1. 从完整公开 Git 库构建（Linux x86-64）

需要 Linux x86-64（也可核验合适 WSL2）、Python3、GNU make、GCC/G++ 14、系统 zlib 开发库及相应系统链接工具。这套构建不会覆盖其它 Bind 安装，也不会修改旧工具、已接受图、标准库锁或原工作区。

在完整公开 Git 仓库根目录运行：

    export PYTHONDONTWRITEBYTECODE=1
    REPO="$(pwd -P)"
    FILE="$REPO/v24/bind-public-local-file-core"
    BUILD="$HOME/BindFileCore-New"
    python3 -B "$FILE/build-file-core.py" \
      --repo "$REPO" --directory "$BUILD" \
      --cc /usr/bin/gcc-14 --cxx /usr/bin/g++-14

BUILD 必须原本不存在。工具逐一校验 76 个精确源文件，再复制到新目录，实际从零编译新对象和可执行文件。63 个源文件已有公开精确来源，13 个本项目历史编译器及文件 provider 原源作为 overlay/ 补齐，继承仓库 LICENSE；不附带私有工程、安装证明、旧对象、系统头文件、第三方编译器源码或二进制。实际编译采用原 Makefile 的 make -j1 build/bind-core，本地构建记录保留在 $BUILD/local-file-build.json。它不是正式工具包等价证明，也不会授予权限。

如果已有目录，另选尚不存在的路径。任一步失败就停止，不删除原资料、不伪造替换编译器或构建身份，不退回其它解释器。

## 2. 准备自己的第一个文件例程

    DEMO="$HOME/BindFileExample-New"
    python3 -B "$FILE/prepare-example.py" --repo "$REPO" --directory "$DEMO"

这只建立自己新目录里的**合成例程**。打开：
- $DEMO/normalize.bind：读取 JSON → 解析 → 规范化 → 写新文件。
- $DEMO/independent-policy.json：独立规则，不是从程序的运行结果生成；其中包含精确的输入、预期结果、输出字节和预算。
- $DEMO/work/record.input.json：一个简单 JSON 对象。规则要求去掉多余空格、稳定键顺序，输出 {"a":"warehouse","z":1}（23 个 UTF-8 字节）。
- 还包含 Unicode、数组、非法 JSON、非法 UTF-8 四个独立案例。两种错误场景必须不发布文件。

先确认这些确实是你想测试的行为。准备工具没有任何审批或文件运行权限，也不会自动接受规则。

## 3. 明确接受这份合成图及独立规则，再运行

在确认上一步之后，选择这次真实构建摘要和两份精确内容摘要：

    CORE_SHA="$(sha256sum "$BUILD/build/bind-core" | cut -d' ' -f1)"
    BUNDLE_SHA="$(sha256sum "$DEMO/bundle.json" | cut -d' ' -f1)"
    RULES_SHA="$(sha256sum "$DEMO/independent-policy.json" | cut -d' ' -f1)"

下面明确选择我自己的 record 合成输入和全新输出文件，授予**本次**只读/新输出的有限 cursor 权限：

    python3 -B "$FILE/file-run.py" \
      --core "$BUILD/build/bind-core" --core-sha256 "$CORE_SHA" \
      --build-receipt "$BUILD/local-file-build.json" \
      --bundle "$DEMO/bundle.json" --approved-bundle-sha256 "$BUNDLE_SHA" \
      --policy "$DEMO/independent-policy.json" --approved-rules-sha256 "$RULES_SHA" \
      --project-dir "$DEMO/work" --scratch "$DEMO/private" \
      --case record --input record.input.json --output record.output.json \
      --grant stdlib-stream

实际输入/输出只能是明确项目目录的直接子文件名。不能传目录、跨父目录、符号链接或已有输出。真实输出由 Bind 原 provider 的私有执行产生，工具独立检查真实输出字节后才发布；它不是在 Python 中重新实现业务转换。

成功后看到状态 PUBLISHED_AFTER_INDEPENDENT_FINITE_GATE，实际读取 31 字节、写出 23 字节。查看自己的新文件：

    cat "$DEMO/work/record.output.json"

如需再次运行，选择另一个尚不存在的新输出名。可以把 --case record --input record.input.json --output record.output.json 替换为：
- --case unicode --input unicode.input.json --output unicode.output.json：实际 Unicode 嵌套 JSON。
- --case malformed --input malformed.input.json --output malformed.output.json：规则明确预期 Error，不会创建输出。
- --case bad-utf8 --input bad-utf8.input.json --output bad-utf8.output.json：输入解码错误，仍不发布输出。

每次执行重新核验全部独立案例；输入内容不等于某个独立批准的有限案例、规则错误、缺 grant 或已有输出都拒绝。即使修改图，也不能跳过规则重新接受、原 checked IR 检查或实际输出核验。

## 当前范围

这是公开源码可复建的 **有限 JSON 文件执行**，不是任意 JSON 文件、任意宿主 I/O、网络或所有语言特性的通用授权。当前独立例程的入口 Local.JsonFile@1::normalize、四个既有锁定库、两个精确 checked cursor imports 固定；最大输入/输出 65536 字节，最多16个独立规则，静态同步程序、原独立 schema5 IR。例程的图是程序主体，草案不是第二个权威；尚未接入普通 source-local Store/CAS 图编辑，也没有自举、原生机器码或正式安装等价结论。

现有纯 source-local 工具保持纯值语义，旧业务项目不迁移。正式 V186 原文件项目仍走其独立正式入口；两种工具身份不可混用。

后续：[独立本机文件图项目](../bind-local-file-project/README.zh-CN.md) 已用本章真实构建核心，在原 Project/Store/CAS 上运行三类文件图并做稳定节点小提交。这个固定有限执行例程仍可独立使用；不把新图入口当成正式安装或默认纯值工具。

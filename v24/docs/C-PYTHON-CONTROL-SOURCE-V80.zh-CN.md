# Bind 0.1：把已有的 C 循环、Python 列表程序转入同一对象图
本教程是 V80 原创源码预览的一部分。以[准确源安装](PURE-SOURCE-STARTER-V80.zh-CN.md)为前提，命令在实测 Debian Linux x86-64 上验证；其他平台不是已测试兼容性承诺。选择不存在的新安装目录：

    python3 v24/install-pure-starter-v80.py "$HOME/bind-code-practice" --c-projects --python-projects

C 选项需要官方本机 libclang19 精确动态库和现有 GCC14（不下载、不分发编译器）。Python 使用实测本机 CPython3.12 AST/compile/symtable。安装会实际编译运行原始及反投影的合成例子，不执行任意用户程序作为导入环节。

    K="$HOME/bind-code-practice"
    B="$K/bind-public-cli-release-v24-next/bind"
    mkdir "$HOME/bind-code-conversion"
    cd "$HOME/bind-code-conversion"
    "$B" translate-language --from c --to bind --standard bind-0.1 --profile c-lp64-structured-switch-project-v1 --source-dialect c11 --source-abi lp64-signed-char --source "$K/bind-c-structured-control-project-v102/tests/fixture/project.json" --c-struct-namespace invoiceProject --entry invoice --target-package Import.C.Invoice --target-version 1 --output c-source.json
    "$B" translate-language --from python --to bind --standard bind-0.1 --profile python-keyword-result-project-v1 --source-dialect python3.12 --source-abi none --source "$K/bind-python-keyword-project-v103/tests/fixture/project.json" --target-package Import.Python.Comprehension --target-version 1 --output python-source.json

这些文件是同一 Bind 语义权威的候选来源，而不是第二门语言。成功返回检查后的图身份、原稳定 PortID 和保存的 origin 映射；不自动批准业务，也不创建已接受工作区。完整反投影要求原映射哈希（上一步输出的 identity_map_sha256），不能用任意编辑后的 C/Python 替代图权威。以 C 为例，将下面的 SHA 替换成自己第一步实际返回的哈希：

    "$B" translate-language --from bind --to c --standard bind-0.1 --profile c-lp64-structured-switch-project-v1 --source-dialect c11 --source-abi lp64-signed-char --source c-source.json --standard-base-source c-source.json --identity-map c-source.json.origin.json --expect-map-sha256 ACTUAL_SHA_FROM_IMPORT --output c-projected

Python 同理以 python 为目标，使用对应 profile/dialect/abi 与上一条 Python 导入实际 origin。

已验证范围：C 已初始化可变标量局部、复合 while/if/else、明确比较的逻辑条件、短路、闭合静态直接函数和终止返回；原/编辑两个样例各288个 C 定义域真实 GCC/UBSan 原/逆执行结果相同。遇到 C 未定义 signed overflow 或 MIN/-1，只比较实际 UBSan 诊断，不宣称有 C 等价结果或任意循环终止证明。复杂指针、volatile、goto、Duff、新循环 break/continue 或未定义求值顺序不在此新范围。
Python 已验证单个显式同步 generator、已类型化不可变列表和明确 Bool filters（按原顺序惰性过滤、元素只执行一次），作用域名遮蔽/恢复、静态直接函数调用；三个合成版本各229个实际 CPython 检查域原/逆结果，累计687，含66个除零和6个 checked overflow。多个生成器、嵌套/异步/任意动态 Python 不在此范围。

源入门只做上述真实源码往返和本机 C/Python 运行，对原生 Bind 工程的独立目标、门禁、编译仍需准确对应的已验证精简/完整工具链。不含私有或第三方运行时/历史批准，不修改冻结 Bind 0.1。

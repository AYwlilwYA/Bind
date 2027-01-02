# 实际文件读写与纯值计算：当前边界及统一入口建议

Bind 的已接受程序以对象图和 ProgramPin 为主体。普通纯值库将字符串、列表、记录等值传给函数，不会由于导入 CSV、JSON、路径或时间库就自动获得宿主文件访问。

## 已有普通正式文件路径（不是公开本机学习工具的权限）

如果你的真实正式安装支持 `project file review-text`、`start-text`、`run`，参见 [现有 CSV 示例](../bind-v163-file-and-locked-flow/FILE-WORKFLOW.zh-CN.md)。先阅读独立规则和预期文件，再审核、建项，接受的图和 Pin 才是程序主体。建项本身不允许访问任意宿主文件。

一次实际运行必须明确给出该工程的原目录、所需文件能力、输入文件，以及尚不存在的新输出文件。例如，仅对自己的合成数据和已明确批准的确切独立契约：

    "$BIND" project file run --directory warehouse --minimum 8 \
      --approved-contract-sha256 "$PROPERTY" --grant stdlib-stream \
      --input edge-input.csv --output normalized.csv

这里 BIND 是实际正式安装里的工具绝对路径；PROPERTY 是这次独立文件契约实际回执的 SHA，不是普通 Gate token。独立契约当前服务于固定库存 CSV 筛选形态、精确五库闭包和 65536 字节、1024 行边界，不是任意 JSON/CSV 读写，更不是任意文件访问。真正公开的源码本机学习入口与它是两个权限域（[公开 V183 普通入口源码](../bind-v183-source-local-reviewed-order-commit/current-v183-source-overlay/source_local_workspace.py) 的 start明确为 pure，运行回执明确 host_granted=False），不能借 import、在 Python 中替 Bind 读写文件，或复用他人工程的批准令牌冒充通用宿主 IO。

## 复现实验：一个来自其他软件的 CSV 文件

同目录 `test_file_edge.py` 仅生成自己的合成开发/测试文件，读取原工具中已存在的契约模板，不读取用户私人文件、不会迁移已有工程。仅在真实已核验 V186 安装下从本文件目录执行（测试中的 SHA 只接受自动生成且独立定义的合成规则，不能用于用户规则）：

    export PYTHONDONTWRITEBYTECODE=1
    python3 -B test_file_edge.py "$BIND" "$PWD/new-edge-test"

目录必须事先不存在。2027-01-02 实际 V186: 拼接 UTF8 字符横跨第4096字节块；输入有 LF、最小引号、嵌入换行、双引号，4212字节。输出通过原 Gate 及独立契约和 Python csv 双重独立检查，4条读取、2条保留、数量总27、标准化输出4195字节；原实际 native regions 为186。它是有限真实系统文件路径的边界实测，不承诺任意文件或通用 CSV 库的所有输入。

## 建议的后续统一入口（尚未实现）

不变更 Bind 0.1 核心语言，不新建互不兼容的 profile；底层文件能力作为可明确检查的 provider 接口。公开工具应先在真实 tool-info 中报告当前实际支持的 provider，再由普通 project plan/start/check/run 路径选择已支持的 provider。

- 每个运行请求明确工作区当前 Pin、只读输入文件、全新不可覆盖的输出目的地、所需 capability ID / 实际 provider 身份。
- 新契约由调用者清楚说明格式、边界、有限独立预期及允许的副作用；未批准能力的路径直接拒绝，读取文件数据不等同授予无限父目录/网络权限。
- 输入有界且只读，拒绝错误文件、越界和符号链接；运行输出暂存在私有临时区，通过完整原 Gate 和独立输出属性检查后才独占发布。失败不覆盖旧输出、不更新程序图或 Pin。
- 以后 JSON/CSV 等标准库仍承担纯计算；文件能力只负责显式输入输出。分别验证实际系统 I/O、独立解析和程序本身，不把纯值示例当成文件读写已实现。
- 若公开源码无法复现真实 provider/checker/runtime，统一入口必须明确 E_SCOPE，而不是悄悄改用 Python、任意路径读写或自动批准。

以上统一设计是建议，不是声称当前公开学习工具已经支持普通文件 IO。

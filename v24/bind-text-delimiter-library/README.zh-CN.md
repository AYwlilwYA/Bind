# 普通文本的分隔：Bind.Text.Delimiter@1

按明确文本分隔符把字符串分割成字段是读取标签、日志、配置的常见操作。原 Text.Literal@1 有 replace_all，但并没有 split；新增一个独立纯库，不改变原库、核心、语言版本或任何已接受图。

    Bind.Text.Delimiter@1::split(text, delimiter, max_fields)

例如文本 a,,b,，分隔符逗号，最多4个字段，返回 Ok(["a","","b",""])。前导、相邻、尾随空字段均保留；没有找到分隔符返回原文本单字段（包括空文本）。匹配由左到右、不重叠；区分大小写，按Unicode标量中的精确字符比较，不做规范化、不使用正则。超过容量返回Error，不截断或返回部分字段。

上限：text最多1024个标量、delimiter为1至128个标量、max_fields为1至1024。Error记录包含kind、actual、limit、at；无具体位置取-1，FieldLimit的at为导致超过字段限制的分隔符起始标量位置，不是UTF-8字节偏移。空分隔符、超容量、非法字段上限均有明确错误。新包5161字节，无外部库依赖。

在明确已有真实学习工具的机器上，使用实际CLI及其Core绝对路径，避免 Bash bind 内建命令冲突。此源库还未加入自动公共目录：

    REPO="$(pwd -P)"
    LIB="$REPO/v24/bind-text-delimiter-library"
    "$BIND" run --package "$LIB/Bind.Text.Delimiter@1.json" --package-entry split --library-dir "$LIB" --library-lock "$LIB/empty.lock.json" --core "$CORE" --core-sha256 "$(sha256sum "$CORE" | cut -d' ' -f1)" --args '{"text":"a,,b,","delimiter":",","max_fields":4}'

实际原521 CLI、原本地Core5799c3… 原check通过，19个独立业务输入（11成功、8明确Error）实际run全部符合Python str.split参考/明确异常预期。覆盖空文本、无匹配、相邻空字段、非重叠多标量匹配、组合标量/大小写、最大1024字段、1024标量输入、128标量分隔符及精确容量错误位置；effect0、原独立checked IR transport验证真。未另跑独立IR，也未创建Store或业务批准。不是所有输入的数学证明。生成器在独立实际复验中输出与实测新增源逐字节完全相同。

复验（使用此前真实已验证的521/Core；其它身份仍可用原普通CLI测试但不冒充同一工具）：

    export PYTHONDONTWRITEBYTECODE=1
    python3 -I -S -B "$LIB/verify.py" --bind "$BIND" --core "$CORE" --receipt "$HOME/BindTextSplit-New.jsonl.gz"

receipt必须是新的文件路径。generate.py输出的是原始独立Bind图源，不是执行分割的Python程序；实际运行由Bind原Core负责。

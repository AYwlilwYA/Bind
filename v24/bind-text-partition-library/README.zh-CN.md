# 文本首次分隔 Bind.Text.Partition@1

当解析配置键值、日志前缀等，只需要第一个分隔位置，后面的原文应完整保留。此新独立纯库不改变已有 Bind.Text.Delimiter@1::split 或原 Std 文本库。

    Bind.Text.Partition@1::partition(text, delimiter)

例：key=value=more，分隔符 "="，返回 Ok({before:"key",after:"value=more",found:true})。若未匹配则 before=原文本、after=""、found=false；分隔符开头或结尾的空字段不丢失。按Unicode标量进行字面匹配，区分大小写，不正则、不规范化。text最多1024标量，delimiter 1–128标量，空分隔符或超上限返回明确 Error(kind,actual,limit)。

源码3523字节、无外部依赖。使用实际学习工具绝对路径（避免Bash bind内建冲突）；新源未加入自动公共目录：

    REPO="$(pwd -P)"
    LIB="$REPO/v24/bind-text-partition-library"
    "$BIND" run --package "$LIB/Bind.Text.Partition@1.json" --package-entry partition --library-dir "$LIB" --library-lock "$LIB/empty.lock.json" --core "$CORE" --core-sha256 "$(sha256sum "$CORE" | cut -d' ' -f1)" --args '{"text":"key=value=more","delimiter":"="}'

实际原521 CLI与同一原本地Core：原check和10次运行（7正常、3明确Error）全部吻合独立Python str.partition与事前指定错误；effect0、原checked IR独立transport验证为真。没有另外执行独立IR，没有建立Store或批准工程，也不是所有输入的数学证明。

partition.py既可生成原Bind图源码（已逐字节复验一致），也可用原真实工具运行独立对照，不由Python替代Bind执行。验证选择事先不存在的回执路径：

    export PYTHONDONTWRITEBYTECODE=1
    python3 -I -S -B "$LIB/partition.py" verify --bind "$BIND" --core "$CORE" --receipt "$HOME/BindPartition-New.jsonl.gz"

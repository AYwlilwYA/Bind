# 安全整数进制格式化 Bind.Int.Radix@1

以十进制、十六进制、二进制等形式输出整数是底层编程和日志的常见操作。旧标准库提供十进制整数文本转换，这个独立纯库新增2–36进制的明确格式化，不改变旧库、核心、版本或已接受工程。

    Bind.Int.Radix@1::format(value:i64, radix:i64)

例如255基数16返回Ok("ff")，-255返回Ok("-ff")，0返回Ok("0")。字母小写、无进制前缀、负号位于首部、无额外前导零；基数不在2–36返回Error({radix,min:2,max:36})。仅支持有符号64位整数格式化，不支持任意精度、浮点或字符串反向解析。

关键点：i64最小负数的绝对值不能用i64表示。实现不取它的绝对值，而始终维护非正余量、对有效正基数做除余，安全得到0–35的数字下标。无需扩展底层原语、资源限制或外部依赖。源图2839字节。

原真实学习工具绝对路径（避免 Bash bind 内建命令名冲突），尚未自动加入普通候选目录：

    REPO="$(pwd -P)"
    LIB="$REPO/v24/bind-int-radix-library"
    "$BIND" run --package "$LIB/Bind.Int.Radix@1.json" --package-entry format --library-dir "$LIB" --library-lock "$LIB/empty.lock.json" --core "$CORE" --core-sha256 "$(sha256sum "$CORE" | cut -d' ' -f1)" --args '{"value":-9223372036854775808,"radix":16}'

原当前521 CLI与本地Core实际check加12次独立run（10正常、2基数错误）全部通过。覆盖0、负数、2/10/16/36进制、-2^63在四种进制下及2^63-1在36进制下格式化。独立Python参考使用任意精度正数除余，和Bind非正余量算法不同。所有执行effect0，原checked IR独立transport验证为真，未另调独立IR执行、未创建Store或批准工程。不是所有整数/基数的数学证明。

原始图可由 radix.py generate 逐字节重建（实测相同）。同脚本也可实际调用原Bind工具独立复验，不是Python替代执行。选择事先不存在的新回执路径：

    export PYTHONDONTWRITEBYTECODE=1
    python3 -I -S -B "$LIB/radix.py" verify --bind "$BIND" --core "$CORE" --receipt "$HOME/BindRadix-New.jsonl.gz"

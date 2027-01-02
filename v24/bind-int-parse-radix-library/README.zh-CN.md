# 安全整数进制解析 Bind.Int.ParseRadix@1

与原 Bind.Int.Radix@1 格式化互补，不改其接口或锁。全新纯组合库，不新增核心原语。

    Bind.Int.ParseRadix@1::parse(text:text, radix:i64)
      -> Sum(Ok:i64, Error:{kind:text,index:i64})

基数2–36，接受ASCII数字0–9、大小写A–Z/a–z，首位允许单个+或-，允许前导零。最多128个Unicode标量；不接受空白、下划线、自动进制前缀、非ASCII数字。错误返回 InvalidRadix/TextLimit（index=-1）、EmptyDigits/InvalidDigit/Overflow（Unicode标量从0开始的首次出错位置）。基数检查先于长度；从左向右处理，首次错误立即返回。仅有符号64位整数。

示例：FF/16→255；-8000000000000000/16→-9223372036854775808；8000000000000000/16→Overflow(index=15)；f中/16→InvalidDigit(index=1)。

实现始终累积非正值，不取 i64 最小负数的绝对值，且在乘法前检查负阈值，在减数字前检查剩余范围。只有合法整数才执行实际运算。不依赖其他库，无文件或宿主权限。

真实现有521工具绝对路径（避免 Bash 内建 bind 冲突），在源码包目录：

    "$BIND" run --package "$LIB/Bind.Int.ParseRadix@1.json" --package-entry parse \
      --library-dir "$LIB" --library-lock "$LIB/empty.lock.json" \
      --core "$CORE" --core-sha256 "$(sha256sum "$CORE" | cut -d' ' -f1)" \
      --args '{"text":"-ff","radix":16}'

普通源码草案可明确 use("Bind.Int.ParseRadix@1::parse","parse_num")，以相同标记和版本锁做独立规则、plan、start。此次未新建普通Store、未宣称库已进入默认目录。

实际原工具check通过，原明确包组装、实际core translate/check-ir、30个独立参考输入，各Source和另独立IR实际执行共60次全部相同（含最值、溢出首次位置、非法Unicode、符号、输入上限）。独立参考使用Python任意精度正整数累积，与负累积实现不同。原IR SHA601afbdcc11ef6bd92bf704935b6ab1bed5ed8eca54672669ff2c0c56395f623，effect0。源图6513字节，parse_radix.py generate 可重建相同字节。不是全域证明。

[真实普通双库工程](../bind-public-library-current-stage-research/examples-radix-dual/README.zh-CN.md)：明确两个版本锁，独立 Gate7，通过保存 Source 和独立 IR 各7次实际测试，默认目录未改。

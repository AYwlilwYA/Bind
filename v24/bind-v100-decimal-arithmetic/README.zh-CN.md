# Bind.Decimal.Fixed@2 — 精确定点十进制的乘法与除法

原 Bind.Decimal.Fixed@1 已有 parse/format、明确 rounding 的 rescale、add/subtract/compare、multiply_integer。@2 保留原八个定义（七个公用导出）的完整源码和原签名，旧 @1 包/版本锁不修改、不隐式迁移，直接补充原来缺的两个 Decimal×Decimal 和 Decimal÷Decimal 操作。没有新的语言底层原语、浮点假设、宿主调用或默认权限。

固定值定义仍为 {units:i64,scale:i64}，实际数字 = units × 10^(-scale)，scale 0..18。

## 新 API

- multiply_decimal(left,right,scale,mode) -> Result<Fixed,BinaryError>
- divide_decimal(left,right,scale,mode) -> Result<Fixed,BinaryError>

输出 scale 必须明确给出 0..18。模式沿用原 sum：Exact（不可精确到指定小数位则 Inexact）、TowardZero（向零截断）、HalfAway（最接近值，恰好半数时远离零）、HalfEven（最接近值，恰好半数时使最后保留整数位为偶数）。舍入针对最终输出单位，只有一次，不先把两个输入偷偷降精度。

新 BinaryError 明确区分：
- Scale {operand:"left"/"right"/"output", value}；按左、右、输出顺序检查。
- DivisionByZero（除法右单位为0，在尺度全部合法后检查）。
- Inexact {operation,left,right,scale}，Exact 下余数非零；此时不会返回一个近似值。
- Overflow {operation,scale}：**最终已舍入输出整数**无法放入 signed i64（-9223372036854775808..9223372036854775807）。不因为精确中间结果超过 i64 就错误拒绝。例如两个 scale=18、units=-9223372036854775808 的输入相乘，scale=0 HalfEven 实际得到 85。舍入导致的边界溢出也报告 Overflow。Exact 余数非零优先 Inexact。旧七个API的原错误 sum 仍原样保留，不冒称新 binary 错误与旧 rescale 错误可互换。

新库使用普通 Bind i64 小十进制数字列表。中间乘法按列精确卷积、除法十进制长除，最大分子 56 位、分母 37 位，逐位余数和比较均有界。每个商位最多九次减法（长除余数不变量），没有递归、任意精度开放 API、外部大数服务、二进制浮点或假造机器 128bit 指令。最后用检查过的负累加转换为 signed i64，准确处理最小负值、不发生 abs(MIN) 溢出。实际输出仍 i64；超出这个边界明确拒绝。本算法的有限输入结构限制运算量，运行仍经过原 VM/native 指令 budget，不承诺通用无限大数或高吞吐硬件定点性能。

## 四个普通应用

- invoice.json：数量×单位价格、结果保留2位 HalfEven，明确逐行定点算术，无金融建议。
- measurement.json：给定测量值÷参考值，保留6位 HalfAway。
- recipe.json：批次用量÷份数，保留3位且 Exact，不整除明确返回 Inexact。
- batch.json：完整最多128行合成清单，以新乘法及原 add 同一程序组合。分别处理行算术错误、累计总额溢出，整批失败不返回部分结果。独立示例的输出精度/模式是显式业务规则，不是语言默认或真实财务审批。

将新 Bind.Decimal.Fixed@2 与原精确依赖 Bind.Std@9（canonical SHA 0e2c2add94c217565bd6d29af1b2d7380b558c4f107f7fb78ae292b960a161d9）放入一个明确本地 library 目录。已有安装中的 v15-standard-library/stdlib/Bind.Std@9.json 是精确原依赖；本产品不重复它。版本锁仍只绑定内容，不授权任何外部访问。

    BIND=/path/to/install/bind
    LIB=/path/to/your/local/library
    DEMO=/path/to/install/bind-v100-decimal-arithmetic/demo
    "$BIND" package-lock --package "$DEMO/invoice.json" --package-entry run --library-dir "$LIB" --output /tmp/new-invoice.lock.json
    "$BIND" run --package "$DEMO/invoice.json" --package-entry run --library-dir "$LIB" --library-lock /tmp/new-invoice.lock.json --language-profile pure-typed-exits-v37 --args '{"quantity":{"units":125,"scale":2},"price":{"units":1999,"scale":2}}' --budget 50000000

得到 Ok {units:2499,scale:2}，即 24.99。可继续使用原已经存在的 format；不根据显示字符串猜精度。直接使用新函数时以 Bind.Decimal.Fixed@2.json 为 package，multiply_decimal 或 divide_decimal 为 package-entry，demo/decimal.lock.json 为准确原依赖锁（只含 Std@9）。旧 parse/format 等仍可由原 V37 checked 路线调用；旧 @1 不需重建。

## 真实验证

122 乘法、122 除法、12 单价、11测量、10配方、9 实际批处理（共286三路）与独立 Python Decimal 精度120和整数有理参考一致。包括 signed MIN/MAX、零、±ties、四种舍入、巨大中间乘积压缩为可表示值、舍入到最终 i64 溢出、除零、尺度及128行批处理（实际438591 ticks）。六个普通入口均为 source、独立 checked IR 和真实原生 ELF；48 项原七API旧/新 source+IR 四路值与执行步数一致。原独立合成批次业务 Gate/native 的结果另见验证记录；不是用户生产财务批准。不含网络、文件、动态任意精度和新的核心规则。

原独立批次策略9项真实通过 Gate 与 native，原业务规则小提交中稳定输出尺度标量 2→3 候选通过结构预览，但被原独立 Gate E_VALIDATOR 拒绝；旧 head byte 完全不变。128行工作区原生 ELF 与 detached 编译 byte 完全相同。

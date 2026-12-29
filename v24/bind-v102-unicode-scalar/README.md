# Bind.Unicode.Scalar@1（Bind 0.1 普通纯标准库）

原 Std@9 text.length/text.slice **已经**按 Unicode 标量处理（实际复验）；本库主要补充标量数值与 UTF-8 字节位置的映射及双向编码。count/slice 直接复用既有标量原语，只增加明确容量和 Result 范围错误。不要把 UTF-8 字节偏移当作文字位置。这里的单位是 **Unicode scalar value（Unicode 标量）**，不是屏幕字符、字素簇、UTF-16 code unit 或排版宽度。例如 `é` (e + combining acute) 有两个标量，`👩‍💻` 有三个标量。保持原文字的每个字节，不隐式规范化、折叠大小写、删除控制字符或改变原始表示。

| 函数 | 输入 | 输出 Result |
|---|---|---|
| scan | text | 原顺序列表 {value:i64, byte_start:i64, byte_end:i64}；UTF-8 半开字节区间 |
| decode | bytes:list<i64> | 同 scan；先调用已有 Std@9 严格 UTF-8 decoder，保留原错误精确 offset |
| count | text | Unicode 标量个数 |
| slice | text,start:i64,end:i64 | 半开标量区间对应原始合法 UTF-8 文本，允许空区间 |
| encode | scalars:list<i64> | 精确 UTF-8 文本；拒绝负数、surrogate 0xD800..0xDFFF、超过 0x10FFFF |

所有函数明确限制输入/输出 UTF-8 4096 字节；encode 首先拒绝超过4096个标量，然后按输入顺序检查码位及输出字节容量。错误：Limit(kind,actual,limit), Scalar(index,value), Range(start,end,length), Decode(原 Std 类型)。Limit 的 actual 是首次超出时完整标量后的字节数，不是整个未执行后缀的估计。无部分结果。scan/count/slice 以已合法 text 为前提，decode 是原始字节的显式检查入口。现有 typed graph 与普通 package lock，不新增核心 primitive、host、provider、权限或语言版本。不能用此库替代独立业务批准，更不能用 scalar limit 冒称视觉字符限制。

安装目录有实际版本包后，使用同一精确普通库锁（库自己只依赖原 Bind.Std@9，不复制旧定义）。例如：
```sh
bind run --package library/Bind.Unicode.Scalar@1.json --package-entry scan \
  --library-dir library --library-lock scalar.lock.json \
  --language-profile pure-typed-exits-v37 --args '{"text":"中🙂A"}'
```
实际输出标量值 20013/128578/65，对应 UTF-8 byte span 0..3/3..7/7..8。原语义只是码位，不需要联网取 Unicode 表，任何 Unicode 版本的 scalar 范围同样适用。

三个样例：昵称字段 12 个标量（独立业务约束，只是样例）；预览前 8 个标量（不是grapheme截断）；源编辑器为指定标量返回精确 UTF-8 byte span。应用在 `examples/`，每个有独立精确锁。

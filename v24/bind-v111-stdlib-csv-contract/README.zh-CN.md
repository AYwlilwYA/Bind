# CSV 列契约审阅

`Bind.CSV.Contract@1::validate(bytes, fields)` 是原严格命名投影 CSV.Header@1 + Std9 上的纯普通库，不生成编译器规则，也不访问文件。调用者显式声明有序字段：name、kind、allow_empty、minimum、maximum、allowed。四种 kind 是 text、i64、bool、enum；空字符值若 allow_empty=true 则显式 Missing，而非默认0/false/空字串，否则该 cell 是 required 错误。text 不裁剪，i64 原 parser 后规范回比和调用者 min/max 边界，bool 仅 true/false，enum 精确匹配显式 allowed 值，区分大小写。无忽略无猜测：非 i64 的 min/max 必须为0，非 enum 的 allowed 必须空，enum要求1..32唯一非空值；字段名与枚举值最多128 UTF8字节。

结果是外层 Result。Schema 错误、原 Header 语法/表头/行宽错误（完整原 typed payload）或超行数时拒绝，不返回部分可用表。成功是**完整诊断报告**，并非一定合法：columns按请求顺序、row_count、cells平面有序列表，每项含1起点数据row、0起点选择column、封闭 Sum typed cell(Text/I64/Bool/Enum/Missing/Error)。Error cell含原因及原文本，不填入错误的有效值。issue_count 为所有错误单元格；只有 valid=true 才表示本次明确列契约全通过。即使 valid=true，也不表示真实业务接受、跨行主键唯一、库存合法/部署批准；空合法表头零行的列契约可通过，必须另外声明业务是否要求数据。所有列名精确匹配；额外列允许、乱序供应商表头支持，原严格 CSV 语法、一次 BOM 行为保留。

容量上限：原 CSV raw≤16384字节，原 parser/Header 宽度限制；本步骤128数据行 × 最多16字段，最多2048个 cell 与2048个 issue，超行数/字段数全拒。每个 cell 中原文本至多一次，不截断诊断（原文本总量受输入16KiB约束）；元数据受2048限制。字段名/枚举值受128字节与项数限制，无无限输出。无日期/浮点/自由 Any、正则推断、宿主授权、自动录入。若更复杂 schema，可由开发者使用现有其他严格纯库组合，不擅自判定。

合成例：128行供应商库存表，BOM、重排、额外列、中文、引号、缺 SKU/非法整数布尔枚举；完整报告640个 cell、42个错误、valid=false。另有干净样例、可选缺值、最大2048错误完整报告、原 Header 拒绝和 schema limits。独立 Python CSV/reference 与实际 source/独立 IR 的31项值及步数一致。没有真实供应商、原生或新增业务 Gate。

开发候选显式原精确库目录含 Std9、CSV.Header1、本库；`bind check --package library/Bind.CSV.Contract@1.json --package-entry validate --library-dir DIR --library-lock library/Contract.lock.json`；同参数 `bind run` 加 `--args-file examples/example.args.json`。正式纳入后可用现有普通 `project library find 'CSV.Contract'`、`inspect Bind.CSV.Contract@1 --export validate`、`plan ... --entry validate`；此目录路径尚待正式实测，不表示已发布或批准。

# 已有 CSV 库的 Excel UTF-8 BOM 兼容说明

不新增库或适配器：已有 `Bind.Std@9::csv.parse_utf8` 和 `Bind.CSV.Header@1::project` 本身真实支持一次开头 UTF-8 BOM（字节 EF BB BF），已有 `Example.InventoryHeaderImport@1::decode` 也通过此路径。Excel 导出的 UTF-8 CSV 输入真实字节值即可，不要提前重复删除 BOM，或按整个字符串替换 U+FEFF。

- 仅绝对开头一次 BOM 被原 parser 识别并跳过；无 BOM 的原输入结果不变，第一列 sku 不需要特殊列名。
- 重复 BOM 时只忽略第一组，第二个 U+FEFF 是表头实际字符，普通 sku 请求明确 missing_column；显式请求 FEFF sku 则成功。
- 表头内部、引号字段、单元格文本及非开头 U+FEFF 保留，不清洗数据。BOM-only 仍缺表头；不完整 BOM 和非法 UTF-8 仍原 typed Syntax 拒绝。
- 报错字节偏移是原始输入位置，包括开头三字节；原 16,384 字节上限包含 BOM，16,385拒绝。不是 ANSI/GBK/UTF-16/Excel 工作簿解析，也不推测业务列名或授权真实文件读写。

示例：使用已安装的原有精确 `Bind.CSV.Header@1` 和原有 `Example.InventoryHeaderImport@1`，以补充的 excel-utf8-bom.csv / example.args.json 的合成字节作为输入、旧 import.lock.json，按原普通开发工作流检查/运行。无新 core、无新库坐标、无旧版本或 API 修改。原旧库及例子的精确路径、原 lock/Std9 内容身份在 COMPATIBILITY-MAP.json，仅用于已有文件查验，无批准。

原 V109 独立 Python 参考遗漏 BOM 跳过语义；这里是**独立参考补充**而不是改 Bind 运行时。它用 Python CSV 库和独立边界检查，先严格 UTF-8，再仅去掉一次开头 BOM，原始错误偏移仍以原 bytes 计。原51个 oracle fixtures 重新计算完全一致。实际当前 V110 已有严格库 source/独立 IR 新增20个命名投影和9个 typed 导入例，值/步数一致；128行含 BOM、16KiB边界、重复 BOM、非法控制等均真实运行。已有旧原生 ELF 未用此额外 BOM 矩阵重新编译或复验，不声称新增 Gate/native。

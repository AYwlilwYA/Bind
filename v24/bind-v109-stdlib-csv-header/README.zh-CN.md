# CSV 命名表头投影

`Bind.CSV.Header@1::project(bytes, columns)` 是原冻结 Std9 的严格 CSV 解析器上构建的纯普通库。输入 UTF-8 CSV 字节值与明确指定的列名列表；返回 Result，成功值含所请求的表头和相应数据行，原供应商文件表头顺序无关，未请求列可存在。重复/空表头、重复/空请求名、缺列、任意行宽不符均明确拒绝；列名区分大小写，不裁剪、不做模糊匹配，也不自动猜字段。首行是唯一表头，数据行逻辑计数从1开始（CSV 引号内可含换行）；错误 row/column 是零起点逻辑位置、-1 表示不适用，expected/actual -1 表示不适用。表头错误 row=0。语法错误透传原 CSV parser 的完整 typed Error 及字节偏移，不吞掉原校验。空文件缺表头，只有合法表头则返回零数据行。最大输入16,384字节、64表头、512数据行、1..32请求列；先检查输入/请求数量，再解析、表头/行数检查、请求检查、行宽。只纯内存，无实际文件或宿主权限、无自动业务接受。

`Example.InventoryHeaderImport@1::decode(bytes)` 固定选 sku、quantity、active、note；供应商额外字段和乱序不影响确定性投影。SKU 非空，quantity 按原整数 parser 后规范文本回比，禁止前导零、+、-0 和越界，可表示完整 i64；active 仅精确 true/false；note 保留原文本及引号内换行。这是显式类型示范，不判断库存数量应为正数/唯一SKU/授权业务规则，不访问文件、数据库或实际供应商。附带 128 行独立合成供应商样例测试。用户应明确选择实际独立业务规则后，再按原 Gate 接受项目。

开发候选可用当前真实 `bind check --package ... --package-entry decode --library-dir ... --library-lock examples/import.lock.json`；同参数 `bind run` 增加 `--args-file examples/example.args.json`。精确本地库目录应含原 Std9 和本新增库。正式目录纳入后可用现有 `bind project library find 'CSV.Header'`、`inspect Bind.CSV.Header@1 --export project`、`plan Bind.CSV.Header@1 --entry project` 发现并检查，普通 detached 示例可用 `project library prepare --package ... --entry decode --args-file ... --directory NEW`、`project library run --directory NEW`（尚待正式目录复验，不宣称本候选已正式安装）。实际源执行/独立 IR 37直接+14组合，值与步数一致；16KiB边界、512/513行、64/65列、32/33选择、实际128行均实测。未声称当前原生或业务批准。

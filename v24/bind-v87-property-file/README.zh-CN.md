# Bind 普通文件：独立属性合同下的新输入（V87 受控外围工具）

旧 `bind-0.1` 标准 file scope 只接受其独立批准的精确文件 bytes 和精确实参，V86已真实验证。V87不修改那个scope、原Policy、原ProgramPin、原源码或底层；它在**明确另行批准的合同**下安全地使用现有真实 native artifact。用户无需为每个新CSV手写期望输出或每次改程序，合同应由实际业务负责人独立认可、绑定具体程序版本，而不是从源代码反推出批准。

```sh
python property_file.py --workspace project.ws --pin project.pin \
  --contract approved-contract.json --approved-contract-sha256 '<独立已批准的合同摘要>' \
  --grant stdlib-stream --input incoming.csv --output new-selected.csv --minimum 80
```

`bind` 必须是实际安装的精确 manifest executable（PATH或明确 `--bind`）。旧 file Gate（原有限11例）真实重验后编译同一 accepted Pin 的精确 ELF；原文件运行权限不扩展，另一次明确授权的 standalone 执行只能读调用方文件的私有只读快照、写私有输出，不具备用户目标路径。独立验证器检查输入域、输出完整 bytes及 typed result（不仅数值），并用相同内核真实 native 结果对比。只有二者完全相等才在明确的新输出路径以Linux同目录排他link原子发布；发布后重新查目录/文件身份和实际 bytes。既有文件或符号链接不覆盖。若发布后目标被并发移走、重新验证或目录durability失败，明确报告已发布且不盲目重试/删除。当前外层发布依赖 Linux 同文件系统支持 hardlink；不宣称跨平台、全系统事务、与未来Project revision的原子CAS。

## 独立合同覆盖

固定、明确、有限的结构化CSV选择合同（不是新的 Bind 语言规则）：
- 以严格UTF8和CSV解析；确切表头、列宽、可配置 `text/bool/i64/enum` 类型、独立文本bytes/整数范围、唯一text键、行数和输入/输出bytes界；不接受NUL、非法UTF8、非canonical小数/整数或非法enum。
- 在指定bool列/值且指定i64列≥外来minimum范围时保留记录，保留原行序/字段，独立验证 exact CRLF+QUOTE_ALL 输出 bytes、read/kept/total/bytes 返回字段。只有这种明确固定选择合同得到实现；不接受任意表达式、任意Python代码、隐式业务推导或无限输入。
- 文件上限65536 bytes、行上限1024、列上限32，真实native预算≤50,000,000；可在合同中进一步收紧。在Python独立oracle能解析而原Bind程序不能处理的输入上，实际执行被拒、无输出发布，不冒称完整RFC兼容。CSV转义不是电子表格公式安全策略。
- 独立合同绑定原 `ProgramPin`、旧业务批准SHA、精确原entry及执行grant、独立验证器源码SHA；合同修改必须另行独立确认其canonical SHA。当前原程序版本发生变化会拒绝。既有Project `run`仍只允许其有限case，不使用本合同偷换既有权限、源和业务审批。

## 实证（完全合成业务，未替用户批准）

原V63 V86库存工作区真实11例 Gate与原两项host import，不新增语义。原 `run --standard` 新5行/新minimum=17 实际E_POLICY且无输出。单独独立合同下两个此前不存在的输入成功：5行→2行，和117、134B，29326ticks/204原生region；200行→141行，和104622、7537B，1406186ticks/7951原生region。独立测试另用Python DictReader/DictWriter复验期望输出；两份新文件另外在同一accepted transport digest+独立checked IR source/IR/native实际运行同值、同steps、同bytes。和真实合成测试预期（与程序源独立）一致。

独立不同目标（选择 inactive 而非 active）即使旧Gate仍通过，也在真实私有native执行后因违反新的独立合同而拒绝发布。独立等数值反例中两个候选输入行的 read/kept/total/bytes 完全相同，实际输出内容不同；仍按真实完整bytes拒绝。因此不是仅验证汇总。非法数据和非法合同SHA/原Pin/validator identity皆拒绝，原私有合成Store snapshot及源输入文件hash不变。

## 复现

`source/property_file.py` 和 `source/csv_contract.py` 放在同一个小工具目录；`source/approved_file.py` 是精确复用V86外围工具依赖（SHA不变），无额外业务权威。`fixtures/make_contract.py` 从已建立的V86合成Project pin和原policy摘要创建测试独立合同（只供测试，绝不可自动供生产批准）。已有 fixtures/合同及其 `*.sha256` 都绑定该次真实旧Store；新Store必须明确重新批准合同。`verify.py`、`verify_three.py`、`test_publish.py` 用于独立隔离验证；产品实际仅运行property_file工具。测试环境变量 `D` 指向本目录，`P`为实际CLI、`R`为实际物理安装根；脚本中的合成 V86 Store 路径根据真实独立测试工程调整，不可假装已批准其他Store。没有将新测试输入或新合同加入原ProgramPin，也不把临时native执行器变为新源文件。

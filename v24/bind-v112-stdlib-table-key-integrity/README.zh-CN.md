# 表格复合文本键完整性审阅

`Bind.Table.KeyIntegrity@1::check(primary,references,width)` 接受两个明确的、有序列表；每行是 {row:i64,key:list<text>}。主键及外键的复合 key 都是精确文本数组，区分大小写、空格和 Unicode 码点，不拼接分隔符、不做类型转换。调用者明确宽度1..4、每组件非空且最多128 UTF8字节、每侧至多128行、row 是正 i64 且各侧唯一（跨侧可相同）。主键重复是业务诊断，不同于同侧 rowID 重复（输入结构非法直接 Error）。结构错误先校验主表再外键，不返回部分结果。

Ok 为完整审阅，不表示全表有效：index 按主键首次出现顺序，保留每组全部原 rowID（输入顺序）；每个后续重复主键行报告 duplicate_primary，每个外键按输入顺序报告 missing_reference 或 ambiguous_reference，重复外键行允许。issue 含 kind,row,key,match_count,index_group（0起、缺失为-1）；index_group 可查看全组，不重复携带大量匹配数组。valid=true 仅无上述 issues；不要把有效/无效混合 index 当作自动选择，禁止 last-wins 或第一个匹配即采用。无隐含数据库/文件权限、无真实业务批准，无自动补全、修改或删除。纯小数据实现采用确定性扫描，验证/索引最坏平方级，外键匹配 O(P×R)；不是哈希表/数据库索引速度承诺。最多128组/128实际主行和255 issues（127重复+128外键），最多4×128字节/键；结构错误有明确 side/position/row/column（-1不适用）。

`Example.InventoryOrderKeyReview@1::review(catalog_bytes,orders_bytes)` 真实组合原 CSV.Contract@1、CSV.Header@1、Std9。两个明确列契约：warehouse、sku 必须文本；catalog 的 available 必须精确 bool；订单 quantity 为规范 i64 且1..1,000,000,000。仅两个 CSV 均完整有效时，明确取 Text cell 组成 (warehouse,sku) 复合键，用原数据行号为 rowID，之后才计算完整索引/跨表诊断。任何列契约无效或语法/行宽错误，返回带 side 的 Error，无部分索引；不暗中跳过坏记录。available/quantity 的实际业务含义仍由使用者独立决定，例子不自动扣库存/下单/拒绝有效订单/访问真实数据库。额外列/乱序/BOM沿原严格库。

合成中型输入 catalog96行、orders128行（含重复主键、缺失/歧义引用）；实际90组、40 issues，完整确定性索引；另有清洁、重复外键、Unicode、分隔符碰撞控制、类型坏输入不能形成索引。纯直接检查28案例、组合11案例实际 source/独立 IR 值和步数一致，含 255 issues 最大边界及128/129行、128/129字节键组件。没有原生或新增独立业务 Gate 声明。

开发候选通过真实 `bind check --package examples/Example.InventoryOrderKeyReview@1.json --package-entry review --library-dir DIR --library-lock examples/review.lock.json`，同参数 `bind run` 加 `--args-file examples/example.args.json`。DIR含实际精确四包 KeyIntegrity1/CSV.Contract1/CSV.Header1/Std9。正式目录纳入后可通过现有 `project library find 'KeyIntegrity'`、`inspect Bind.Table.KeyIntegrity@1 --export check`、`plan ... --entry check`，并普通 detached prepare/run；尚未实测正式新目录，不能视为已批准或已发布。

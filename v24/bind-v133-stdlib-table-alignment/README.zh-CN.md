# 两张库存快照，按复合键逐行对齐

假如昨天有一张库存表，今天又收到一张：仓库、商品编号相同才算同一商品。用 `Bind.Table.Alignment@1::align(before,after,width)` 可以先明确匹配，再计算数量变化，不直接扣库存、写数据库或自动批准。

## 通用库

两侧各为有序列表，行 `{row:i64,key:list<text>}`。宽度1..4，两侧每侧最多128行，正 i64 行号各侧唯一，组件非空且最多128 UTF-8 字节。键为文本数组，严格区分仓库、商品、空格、大小写及 Unicode 码点；不拼接、不转义猜测、不做类型转换。原精确 `Bind.Table.KeyIntegrity@1::check` 分别检查两边，reference 列表均为空。任一侧结构错误或重复键，不返回任何已选择的匹配；Error 含 before 和 after 两侧完整原检查结果（结构 Error 按原第一处异常；业务重复报告完整分组与所有后续重复行）。即使另一侧无效也保留两份独立结果。原 side=primary 指各自被检查的表，可从外层 before/after 明确识别哪边出错。

有效时返回 Ok，有序行 `{kind,key,left_row,right_row}`：

- Matched：左键对应唯一右键，保留两侧原行号。
- LeftOnly：只在左表有，right_row=0。
- RightOnly：只在右表有，left_row=0。

0 因合法行号必须正而明确表示不存在，不可能误当成真实行。先保留左表原顺序输出 Matched/LeftOnly，再按原右表顺序追加 RightOnly。两侧同一行号允许，输出两边不合并。最坏平方级扫描；不是哈希索引或数据库性能承诺。

## 实际库存例

`Example.StockSnapshotReconciliation@1::reconcile(before_bytes,after_bytes)` 使用原 `CSV.Contract@1`、`CSV.Header@1`、`Std@9` 检查并选取 warehouse/sku/quantity，quantity 必须为规范 i64 0..1,000,000,000；文件≤16384字节、128数据行。原 CSV 语法、一次 BOM、表头重排和额外列照原规则。非法语法/表宽返回带 side 的完整原 typed Contract Error，坏列值返回 side 与原 issue_count（不伪造可用数量，需完整单元格明细可另调用原 CSV.Contract），重复键返回完整 Alignment Error。通过全部检查才对齐，缺失一侧数量显示0并由 kind/row明确区分；delta=after-before；quantity_changed 仅 Matched 中真实变化为true。新/删除另有 kind，不伪装 matched 变化。

96→128 行自有合成库存示例，实际144个输出：80匹配、16移除、48新增、16匹配数量变化；数量合计19848→17996，差−1852。独立 Python CSV/tuple 字典参考事前冻结，非从 Bind 实际答案反推。

## 用已有真实 V130 物理工具运行（新库候选，不是已安装）

本目录是新普通 Bind 0.1 源包，无新底层原语/编译器/Profile。源是可审阅的普通 typed graph，`author_graph.py` 是确定性作者构造脚本，而非运行时或另一解释器；现有短文本入口不覆盖这一复杂 Sum/list/loop 写法，故未假称自然文本原生支持。

选用已核验的 V130 物理目录和单独新建依赖目录，按 DEPENDENCY-SCOPE.json 的 exact 原路径与 SHA 将四个旧库文件复制到该目录，并加入本库。禁止覆盖用户库或任意版本替换。现有 catalog 尚未正式纳入；不能称 find 已显示。

```sh
export KIT=/path/to/exact-V130-kit
export BIND="$KIT/bind-public-cli-release-v130-next/bind"
export CORE="$KIT/bind-v37-flow-fix/bind-core-flow-fix"
export CORE_SHA=72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
export LIBS=/path/to/new-reviewed-libraries
python3 "$KIT/verify-scoped-kit.py"
python3 examples/prepare_args.py examples/before.csv examples/after.csv my-new-args.json
"$BIND" check --package examples/Example.StockSnapshotReconciliation@1.json --package-entry reconcile --library-dir "$LIBS" --library-lock examples/Stock.lock.json --core "$CORE" --core-sha256 "$CORE_SHA"
"$BIND" run --package examples/Example.StockSnapshotReconciliation@1.json --package-entry reconcile --library-dir "$LIBS" --library-lock examples/Stock.lock.json --core "$CORE" --core-sha256 "$CORE_SHA" --args-file my-new-args.json
```

把两个 CSV 文件替换为自己的本地文件名即可；Python transport 仅搬运明确指定的字节，业务处理全部由 Bind graph 完成。不授文件读取/写入或库存修改宿主权限，不覆盖 args 文件。若希望创建实际接受工程，须另写并明确审阅独立业务规则，原 Gate 通过才接受。此候选不分发现有测试权威或已批准 Pin。

实际检验：26 通用与8库存原事前独立参考，另7补充 CSV 错误/重排控制，41项全部原V130 CLI source 与单独 core run-ir 值/步数一致。中型例1,884,048 steps；双侧128各1,700,441 steps。独立新合成试验 Store 原 Gate8 r1接受、真实原Pin复跑两个样例，原DB/Pin/规则/locator raw未变。没有额外提交、原生编译、真实库存或生产批准，也不是任意输入数学证明。

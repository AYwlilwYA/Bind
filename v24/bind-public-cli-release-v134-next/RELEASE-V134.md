# Bind 0.1 · V134 当前标准库目录更新

本独立范围保留 V132 原历史与实际选件，新增纯普通库 Table.Alignment@1。语言仍是 Bind 0.1，原核心与原业务门禁保持；不迁移已有工程的 Policy、Pin 或 Locator。当前入口 bind-public-cli-release-v134-next/bind。

在解压目录中：

```sh
export KIT="$PWD"
export BIND="$KIT/bind-public-cli-release-v134-next/bind"
python3 verify-scoped-kit.py
"$BIND" project doctor
"$BIND" project guide --topic start
"$BIND" project library find Alignment
"$BIND" project library inspect Bind.Table.Alignment@1 --export align
"$BIND" project library plan Bind.Table.Alignment@1 --entry align
```

实际原 V132 目录98项，当前99项，旧98项完整同序一致。新库通过实际原库依赖解析/lock/check，无隐含宿主权限或业务批准；inspect 和 plan 不表示用户实际库存已经验收。

## 用两个库存CSV做真正的对账

示例是自有合成练习，不是用户真实数据。用下列普通目录自动准备入口，无需手选 library-dir。指定新的 args 文件和一个尚不存在的新项目目录：

```sh
export EX="$KIT/bind-v133-stdlib-table-alignment/examples"
python3 "$EX/prepare_args.py" "$EX/before.csv" "$EX/after.csv" "$HOME/bind-stock-v134-args.json"
"$BIND" project library prepare --package "$EX/Example.StockSnapshotReconciliation@1.json" --entry reconcile --directory "$HOME/bind-stock-v134" --args-file "$HOME/bind-stock-v134-args.json"
"$BIND" project library run --directory "$HOME/bind-stock-v134"
```

CSV 文件可换成自己明确选择的输入；原 Python script 仅搬运字节，业务计算由 Bind 原图执行。保留仓库/商品复合键原顺序，不使用分隔符拼接。出现重复键或结构错误时不选择匹配、不跳过异常。任何结果都不自动修改库存或数据库。参见[新库和合成示例边界](../bind-v133-stdlib-table-alignment/README.zh-CN.md)。该原 V133 文档记录其当时的 detached source candidate，V134 当前实际普通目录入口如上。

实际本版本通过普通目录 staging 5个精确锁定依赖，96→128行得到144行（80匹配、16左独有、48右独有、16匹配数量变化），另双侧重复键完整错误。两次实际 source 与单独独立 checked IR 执行，值和步数一致；中型1,884,048 steps、重复11,584 steps，checked IR bytes 与原 V133 实测一致。不新增任何 Store、业务 Gate/CAS 或原生执行。7真实拒绝控制包括未知库/导出、历史入口、缺少或修改 descriptor/source。此前 V133 独立纯库/组合41项 source/IR、单独新合成工程原 Gate8 均有历史证据，不重标为本版本 Gate 或生产批准。

原[规则时期审阅](../bind-public-cli-release-v132-next/RELEASE-V132.md)及[从零入门](../bind-v130-docs/START-HERE-V130.zh-CN.md)原样保留；跟随其操作时使用明确对应原工程的实际版本，不把不同物理根当成可互换权威。没有完整历史原件、任意语言互转、跨平台或 Linux 内核移植的声明。

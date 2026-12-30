# Bind V134 普通标准库目录增量

这是 Bind 0.1 的累计工具链源码维护，不是另一个语言标准、权限或业务批准。原 V132 epoch rules 路径与全部原库不变，V133 Table.Alignment@1 及其自有合成示例不重复发布。

已在真实独立 V134 当前范围工具链验证：原目录98项，现99项，原98项全记录同序一致。新库真实 find/inspect/plan，真实 catalog-only prepare/run 自动解析5个精确依赖；中型库存及双侧重复键两例实际 source/独立 IR 值/步数一致。7个实际拒绝通过。V133 的原41项 source/IR 及另一个 test-only Store 原 Gate8 仅是前置历史证据，本次不新建 Store、不执行新 Gate/CAS/原生，也不自动授权。

正式已验证物理工具链的旧 V132 历史仍保留，不能用本源码中的单个 Python 文件覆盖用户旧安装。新 V134 工具需要完整真实安装、精确原 V132 所有依赖与 original driver/runtime。新源码路径如下；保留原 V113 目录 helper，使用新的同职责 helper，新 active CLI 和 Studio 只更新相应精确 pin。完整正规安装以独立实际 scope 与正式 manifest 及 receipt 为准，不自行制造安装清单。

- 新目录助手：source/library_project.py
- 新普通入口：[V134 CLI/说明](../bind-public-cli-release-v134-next/RELEASE-V134.md)
- [V133 Table.Alignment 库与例子](../bind-v133-stdlib-table-alignment/README.zh-CN.md)

实际用户命令（完整已核验 V134 物理目录中的入口）：

```sh
bind project library find Alignment
bind project library inspect Bind.Table.Alignment@1 --export align
bind project library plan Bind.Table.Alignment@1 --entry align
```

对账例使用普通 project library prepare / run，无需手工 library-dir；具体命令和输入边界见 V134 RELEASE。公开源码不包含测试 authority、独立已批准 Pin、DB、私有 raw receipt 或二进制文件。

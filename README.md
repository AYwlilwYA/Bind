# Bind

**面向 AI 与人的对象图语言，当前实现 V112，统一冻结标准 Bind 0.1。**

程序本体是带稳定身份的对象图。修改一个定义，其他调用仍指向它；类型正确不表示业务正确。原独立业务规则、版本与 Gate 必须通过才接受变更。

## 现在实际可以做什么？
- 普通图程序、解释执行、已支持的 Linux x86-64 原生编译，未证明的组合明确拒绝。
- 同一 `apply_twice<T>` 的四种具体闭包重复调用真实原生，七个独立病例源码/IR/原生一致，严格保留每次舍入与溢出中止次序。
- 普通 C 局部复合赋值及丢弃结果的自增/减真实双向，624次源/IR和1004次有定义 C 行为独立实测，不把 C 未定义行为当等价程序。
- CSV 契约检查和跨表复合键完整性组合，96/128行中型输入完整报告重复、歧义、缺失；原 Gate9/原生9实际通过。标准库97项。
- 同一标准的明确源码兼容查询，逐条真实检查已安装路径，不能从静态检查推断原生执行。
- 最小额外区分案例：原批准目录中选一个额外复查输入，独立预期核对，未知不自动决定或提交。
- **真实软件接入**：历史 FixPointCS 三类、233定义的旧图明确一次接入当前 Bind 0.1，独立 checked IR 与历史原图完全一致，一个隔离测试工程通过12项独立旧行为 Gate，15863新稳定节点、341新稳定端口。新跨方法结构更新与新独立目标尚未完成，本轮没有更改 Lerp 或宣称长期整体开发优势。

**尚非成熟通用语言：** 通用高阶原生、完整多语言与全平台生态、成熟通用IDE、任意业务证明及真实大型同Token长期维护优势仍未完成。

[十四项目标与当前状态](v24/bind-v112-docs/GOAL-MAP-V112.zh-CN.md) · [从零开始](v24/bind-v112-docs/START-HERE-V112.zh-CN.md)

## 最新 V112
- [实际源码范围](v24/docs/V112-SOURCE-PREVIEW.zh-CN.md) · [编译器与编辑器](v24/bind-public-cli-release-v112-next/) · [冻结规范](v24/bind-v112-docs/BIND-0.1-STANDARD.zh-CN.md) · [十四项目标原文](v24/bind-v112-docs/LANGUAGE-GOALS.md) · [源码校验](v24/SOURCE-LOCK-V112.json)

## 第一次从源码运行

实际独立验证的 [V103 冷构建源码 Starter](v24/docs/CLOSED-FLOAT-SOURCE-STARTER-V103.zh-CN.md)；从该本地冷建环境真实增量复现V105原生闭包：[V105 有限原生源码增量复现教程](v24/docs/NESTED-FLOAT-INCREMENTAL-SOURCE-STARTER-V105.zh-CN.md)。V112新候选从确切旧依赖增量构建，不是整个V112全量源码冷安装。

```sh
python3 v24/verify-v112-source.py
```

[历史 V80 已验证源码入门](v24/docs/PURE-SOURCE-STARTER-V80.zh-CN.md) · [工具链要求](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)。新目录，不覆盖旧工程或迁移旧批准。

仅公开原创源、必要构建锁、合成示例和文档，不含用户项目、第三方实际项目图、私有数据库、实际批准或预编译运行时。保留原 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)；源码可用，不是 OSI 认证开放源代码许可证。

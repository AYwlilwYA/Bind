# Bind

**面向 AI 和人的对象图语言。当前实现 V110，统一冻结标准 Bind 0.1。**

程序本体是带稳定身份的对象图。修改一个定义，其他调用仍指向它；类型正确不意味着业务正确。独立业务规则和当前版本检查通过后才接受变更。

## 现在实际可以做什么？
- 普通图程序、解释执行、已支持的 Linux x86-64 原生编译；所有未证明的组合明确拒绝。
- 独立流程目标能排除最终值正确但流程错误的隔离草案；唯一有限校正建议实际通过原33项业务门禁，不自动提交。
- 包版本兼容审阅：12个包、30个候选、24个独立需求、保留原锁，不自动安装。
- Python 多变量同时赋值双向转换，480源码/IR案例和960次独立 Python 执行真实对照。
- 同一个 apply<T,U> 的3种具体高阶闭包解释执行，源和独立IR一致；此组合尚无原生。
- 已批准合成文件工程的真实资源生命周期诊断，私有临时输出而非正式发布。
- 固定版本局部节点列表，真实152定义工程四页由106.4秒降至0.43/0.53秒（A-B-B、有界只读、首次核验另计），原结果完全一致。

**尚非成熟通用语言：** 通用高阶原生、完整多语言生态、Windows/Android 原生工具链、成熟通用 IDE 及任意自动业务证明尚未完成。

[十四项目标地图](v24/bind-v110-docs/GOAL-MAP-V110.zh-CN.md) · [从零开始](v24/bind-v110-docs/START-HERE-V110.zh-CN.md)

## 最新 V110
- [源码与实际使用范围](v24/docs/V110-SOURCE-PREVIEW.zh-CN.md) · [编译器与编辑器](v24/bind-public-cli-release-v110-next/) · [冻结规范](v24/bind-v110-docs/BIND-0.1-STANDARD.zh-CN.md) · [十四项目标原文](v24/bind-v110-docs/LANGUAGE-GOALS.md) · [当前公开源码校验清单](v24/SOURCE-LOCK-V110.json)

## 第一次从源码运行

实际独立验证的 [V103 冷构建源码 Starter](v24/docs/CLOSED-FLOAT-SOURCE-STARTER-V103.zh-CN.md)；从该本地冷建的精确环境，实际重新编译 V105 两套原生核心：[V105 有限原生源码增量复现教程](v24/docs/NESTED-FLOAT-INCREMENTAL-SOURCE-STARTER-V105.zh-CN.md)。V110新候选从确切旧已验证依赖独立构建，非整个 V110 全源码冷安装。

```sh
python3 v24/verify-v110-source.py
```

[历史 V80 已验证源码入门](v24/docs/PURE-SOURCE-STARTER-V80.zh-CN.md) · [工具链要求](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)。新目录，不覆盖旧工程；升级不会自动迁移旧批准。

仅公开原创源、必要构建锁、合成示例和文档，不含用户项目、私有数据库、实际批准或预编译运行时。保留原 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)；源码可用，不是 OSI 认证开放源代码许可证。

包兼容规划另独立原业务 Gate9、原生构建Gate9及独立ELF9实际通过；中型12包样例328590步/5047原生区域。同类型错误区间上界实际 E_VALIDATOR，未修改原批准或授予宿主能力。

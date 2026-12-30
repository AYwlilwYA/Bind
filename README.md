# Bind

**面向 AI 与人的对象图语言，当前实现 V111，统一冻结标准 Bind 0.1。**

程序本体是带稳定身份的对象图。修改一个定义，其他调用仍指向它；类型正确不意味着业务正确。只有独立业务规则、当前版本和原 Gate 都通过才能接受变更。

## 现在实际可以做什么？
- 普通图程序、解释执行、已支持的 Linux x86-64 原生编译；未证明的组合明确拒绝。
- 同一 `apply<T,U>` 三种具体闭包实际原生，六组源码/独立IR/原生一致。仍不支持任意高阶。
- Python 官方 AST 双向支持有界 Bool 短路与条件表达式，704 个实际源码/IR案例和1408次CPython一致。
- 已有 CSV 严格库真实支持单个开头的 Excel UTF-8 BOM；独立参考与操作说明补全，不重复增加库。新 CSV.Contract 普通纯库可声明列类型及范围，完整错误报告，31源码/IR和Gate/native9实际通过。
- 文件工程的变更前实际业务与资源对照；144行合成项目已有独立批准用例，正确候选和同类型错误候选均真实对照，私有输出不提交。
- 原固定版本的大工程节点详情，两个真实请求29.822/25.862秒降至5.185/4.532秒，同一A/B字节精确；仍逐次验证原权威，未缓存源值。
- 保持稳定身份的有限流程错序纠正：原独立目标与实际原Gate，不能区分时不猜，不自动提交。

**尚非成熟通用语言：** 任意高阶原生、多语言和全平台生态、成熟通用IDE、任意自动业务证明及真实大型同Token长期维护优势仍未完成。

[十四项目标地图](v24/bind-v111-docs/GOAL-MAP-V111.zh-CN.md) · [从零开始](v24/bind-v111-docs/START-HERE-V111.zh-CN.md)

## 最新 V111
- [实际源码范围](v24/docs/V111-SOURCE-PREVIEW.zh-CN.md) · [编译器与编辑器](v24/bind-public-cli-release-v111-next/) · [冻结规范](v24/bind-v111-docs/BIND-0.1-STANDARD.zh-CN.md) · [十四项目标原文](v24/bind-v111-docs/LANGUAGE-GOALS.md) · [源码校验](v24/SOURCE-LOCK-V111.json)

## 第一次从源码运行

实际独立验证的 [V103 冷构建源码 Starter](v24/docs/CLOSED-FLOAT-SOURCE-STARTER-V103.zh-CN.md)；从该本地冷建环境实际重新编译V105原生核心：[V105 有限原生源码增量复现教程](v24/docs/NESTED-FLOAT-INCREMENTAL-SOURCE-STARTER-V105.zh-CN.md)。V111 新候选从确切旧依赖实际增量构建，不是整个 V111 全源码冷安装。

```sh
python3 v24/verify-v111-source.py
```

[历史 V80 已验证源码入门](v24/docs/PURE-SOURCE-STARTER-V80.zh-CN.md) · [工具链要求](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)。新目录，不覆盖旧工程或迁移旧批准。

仅公开原创源、必要构建锁、合成示例和文档，不含用户项目、私有数据库、实际批准或预编译运行时。保留原 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)；源码可用，不是 OSI 认证开放源代码许可证。

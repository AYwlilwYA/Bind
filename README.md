# Bind

**面向 AI 和人的对象图语言。当前实现 V108，统一冻结标准 Bind 0.1。**

程序本体是带稳定身份的对象图。修改一个定义，其他调用仍指向它；类型正确不意味着业务正确。独立业务规则和当前版本检查通过后才接受变更。

## 现在实际可以做什么？
- 创建普通 Bind 图程序、解释执行及在已支持 Linux x86-64 范围编译原生程序。已独立复现有限具体浮点组合核心。
- 33个已批准输入整根静态预测，自动选9个代表输入真实执行，验证183个控制结果、较三根初始输入新增106个；未知继续保留。
- 固定只读函数关系图形表，在真实本机HTTP和NodeDOM核验查询、翻页、点击共享定义与按需节点；动态目标不猜。
- 新增普通纯 JSON Merge Patch 配置合并，真实原源码/独立IR 40直接+9组合，合成工程独立门禁9、独立原生运行9通过。
- 同一个泛型数据函数处理具体 Float32、Float64、Bool，明确解释候选六例真实通过。此组合实际原生被原独立门禁拒绝，无默认核心迁移。
- 已有 C CRC32 库的原/改图，60×2实际解释源码和独立 IR 与真实 C、Python及冻结参考一致，保留原明确权限，非通用 FFI 或 Bind 原生。

**尚非成熟通用语言：** 通用泛型/高阶混合语义和原生、完整多语言生态、Windows/Android 原生工具链及任意自动修复尚未完成。资源获取/关闭的完整真实生命周期诊断尚未实现，不用退出或聚合计数猜测释放。

[本版实际可用程度与十四项目标地图](v24/bind-v108-docs/GOAL-MAP-V108.zh-CN.md#v108-当前进展先读这里)

## 最新 V108
- [源码及使用范围](v24/docs/V108-SOURCE-PREVIEW.zh-CN.md) · [编译器与编辑器](v24/bind-public-cli-release-v108-next/) · [冻结规范](v24/bind-v108-docs/BIND-0.1-STANDARD.zh-CN.md) · [十四项目标原文](v24/bind-v108-docs/LANGUAGE-GOALS.md)
- [有限全根预测与选例](v24/bind-v141-generic-catalog-coverage/MULTI-DATA-GENERIC-CATALOG.zh-CN.md) · [实际函数调用关系表](v24/bind-v108-reference-table/README.zh-CN.md) · [JSON Merge Patch](v24/bind-v108-stdlib-json-merge-patch/README.zh-CN.md)
- [具体泛型解释候选](v24/bind-v108-generic-data-interpreted-candidate/README.zh-CN.md) · [C 库运行独立合成参考源码](v24/bind-v132-public-synthetic/README.zh-CN.md)
- [当前公开源码校验清单](v24/SOURCE-LOCK-V108.json)

## 第一次从源码运行

实际独立验证的 [V103 冷构建源码 Starter](v24/docs/CLOSED-FLOAT-SOURCE-STARTER-V103.zh-CN.md)；从该本地冷建的精确环境，已实际重新编译新 V105 两套原生核心，真实新 ELF 与正式V105逐字一致：[V105 有限原生源码增量复现教程](v24/docs/NESTED-FLOAT-INCREMENTAL-SOURCE-STARTER-V105.zh-CN.md)。两者有明确范围，不等于整个V108冷安装。V108的泛型解释候选的独立实际新核心重新链接以精确旧已验证对象为基础，未宣称公开源码全冷复现。

```sh
python3 v24/verify-v108-source.py
```

[历史 V80 已验证源码入门](v24/docs/PURE-SOURCE-STARTER-V80.zh-CN.md) · [工具链要求](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)。新目录，不覆盖旧工程；升级不会自动迁移旧批准。

仅公开原创源、必要构建锁、合成示例和文档，不含用户项目、私有数据库、实际批准或预编译运行时。保留原 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)；源码可用，不是 OSI 认证开放源代码许可证。

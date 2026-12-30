# Bind

**面向 AI 和人的对象图语言。当前实现 V106，统一冻结标准 Bind 0.1。**

Bind 的程序本体是带稳定身份的对象图。修改一个定义时，其他调用仍指向它；类型正确也不意味着业务正确，独立业务规则和当前版本检查通过后才接受变更。

## 现在实际可以做什么？
- 创建普通 Bind 图程序，解释执行，在已支持 Linux x86-64 范围编译真实原生程序。有限的具体浮点组合核心已实际从公开源码增量复现。
- 对已有独立规则下的明确有限错误候选进行实际验证：两个同型连接候选中，错误被原规则拦截、唯一正确通过全部33项原业务测试；只返回修复草案，不自动提交。
- 已认证固定版本只读图形浏览，初始页面实际一次原权威认证和一次真实核心检查；重复读取不再重复认证。真实写入仍需完整原 Gate 与 CAS，不把浏览速度称作提交速度。
- 91个库坐标，并有24模块普通变更审阅应用、依赖规划、受限多语言双向转换，以及复杂 C 数据指针/回调声明和已审核 `crc32` 参数连接。声明与文本规划不授予系统权限。

**尚非成熟通用语言：** 通用泛型/高阶混合语义、完整多语言生态、Windows/Android 原生工具链及任意自动修复尚未完成。

[本版实际可用程度与十四项目标地图](v24/bind-v106-docs/GOAL-MAP-V106.zh-CN.md#v106-当前进展先读这里)

## 最新 V106
- [源码及使用范围](v24/docs/V106-SOURCE-PREVIEW.zh-CN.md) · [编译器与编辑器](v24/bind-public-cli-release-v106-next/) · [冻结规范](v24/bind-v106-docs/BIND-0.1-STANDARD.zh-CN.md) · [十四项目标原文](v24/bind-v106-docs/LANGUAGE-GOALS.md)
- [有限自动纠错](v24/bind-v140-concrete-leaf-repair/MULTI-DATA-LEAF-REPAIR.zh-CN.md) · [固定版本只读初始导航](v24/bind-v135-locked-initial-session/README.md)
- [复杂 C 声明](v24/bind-c-data-pointer-types-v129/BEGINNER.zh-CN.md) · [审核过的C参数连接](v24/bind-c-library-connections-v130/README.md) · [模块变更审阅示例](v24/bind-v106-module-change-review/README.zh-CN.md)
- [当前公开源码校验清单](v24/SOURCE-LOCK-V106.json)

## 第一次从源码运行

实际独立验证的 [V103 冷构建源码 Starter](v24/docs/CLOSED-FLOAT-SOURCE-STARTER-V103.zh-CN.md)；从该本地冷建的精确环境，已实际重新编译新 V105 两套原生核心，132.81秒，真实新ELF与正式V105逐字一致：[V105 有限原生源码增量复现教程](v24/docs/NESTED-FLOAT-INCREMENTAL-SOURCE-STARTER-V105.zh-CN.md)。两者有明确范围，不等于整个V106冷安装。

```sh
python3 v24/verify-v106-source.py
```

[历史 V80 已验证源码入门](v24/docs/PURE-SOURCE-STARTER-V80.zh-CN.md) · [工具链要求](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)。新目录，不覆盖旧工程；升级不会自动迁移旧批准。

仅公开原创源、必要构建锁、合成示例和文档，不含用户项目、私有数据库、实际批准或预编译运行时。保留原 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)；源码可用，不是 OSI 认证开放源代码许可证。

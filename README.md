# Bind

**面向 AI 和人的对象图语言。当前实现 V107，统一冻结标准 Bind 0.1。**

程序本体是带稳定身份的对象图。修改一个定义，其他调用仍指向它；类型正确不意味着业务正确。独立业务规则和当前版本检查通过后才接受变更。

## 现在实际可以做什么？
- 创建普通 Bind 图程序、解释执行及在已支持 Linux x86-64 范围编译原生程序。有限具体浮点组合核心已从公开源码增量复现。
- 小提交确认阶段不再先重复一遍完整草案，原完整独立 Gate 与真实 CAS 保留。合成实例错误改动被拒、正确四处改动经25项业务规则接受，9,907个稳定节点保持。
- 按函数固定身份查看来向/去向调用，真实原分页结果一致。动态不确定目标不猜。
- 普通 JSON Pointer 读数据库，批量一次解析、逐项结果，真实原源/独立IR64例，合成普通工程 Gate6、原生6。
- 利用现有 C AST 自动导入有限真实 CRC32 库调用到 Bind 图，修改后反投对应 C，实际静态与反向 AST 核验；不会授予库运行权限。

**尚非成熟通用语言：** 通用泛型/高阶混合语义、完整多语言生态、Windows/Android 原生工具链及任意自动修复尚未完成。

[本版实际可用程度与十四项目标地图](v24/bind-v107-docs/GOAL-MAP-V107.zh-CN.md#v107-当前进展先读这里)

## 最新 V107
- [源码及使用范围](v24/docs/V107-SOURCE-PREVIEW.zh-CN.md) · [编译器与编辑器](v24/bind-public-cli-release-v107-next/) · [冻结规范](v24/bind-v107-docs/BIND-0.1-STANDARD.zh-CN.md) · [十四项目标原文](v24/bind-v107-docs/LANGUAGE-GOALS.md)
- [原小提交](v24/bind-v107-reviewed-atomic-confirm/README.zh-CN.md) · [固定函数调用关系](v24/bind-v136-locked-reference-session/BEGINNER.zh-CN.md) · [JSON Pointer](v24/bind-v107-stdlib-json-pointer/README.zh-CN.md) · [C 库调用导入与反投](v24/bind-c-zlib-import-v131/WORKFLOW.md)
- [当前公开源码校验清单](v24/SOURCE-LOCK-V107.json)

## 第一次从源码运行

实际独立验证的 [V103 冷构建源码 Starter](v24/docs/CLOSED-FLOAT-SOURCE-STARTER-V103.zh-CN.md)；从该本地冷建的精确环境，已实际重新编译新 V105 两套原生核心，真实新 ELF 与正式V105逐字一致：[V105 有限原生源码增量复现教程](v24/docs/NESTED-FLOAT-INCREMENTAL-SOURCE-STARTER-V105.zh-CN.md)。两者有明确范围，不等于整个V107冷安装。

```sh
python3 v24/verify-v107-source.py
```

[历史 V80 已验证源码入门](v24/docs/PURE-SOURCE-STARTER-V80.zh-CN.md) · [工具链要求](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)。新目录，不覆盖旧工程；升级不会自动迁移旧批准。

仅公开原创源、必要构建锁、合成示例和文档，不含用户项目、私有数据库、实际批准或预编译运行时。保留原 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)；源码可用，不是 OSI 认证开放源代码许可证。

# Bind

**面向 AI 和人的对象图语言。当前实现 V105，统一冻结标准 Bind 0.1。**

Bind 的程序主体是带稳定身份的对象图，而非反复重写的文本。函数、端口和调用直接连接；只有原独立业务规则与新鲜版本检查通过，才接受修改。图形编辑和 AI 操作共享同一个程序对象。

## 现在实际可以做什么？
- 在 Linux x86-64 的已支持范围内创建普通 Bind 程序、解释执行，编译真实原生程序；第一个程序可显示 `hello bind`。受限对象图原生闭包新支持两个具体 Float 闭包按值组成一个可调用对象。
- 通过真实稳定节点/端口，不重复改写整张图；已认证的局部只读查询实测可在毫秒级，原业务草案及完整提交不因此变成毫秒级。
- 91个可查询库坐标；普通跨包签名浏览、受限 C/Python/Java 等双向转换、明确原独立业务约束下有限的局部流程预测。不保证任意现有语言程序可无损转换。
- 目前不是成熟通用语言：通用高阶泛型、复杂资源/并发组合、完整 Windows/Android 原生工具链和任意业务自动证明仍未完成。

[当前可用程度与十四目标地图](v24/bind-v105-docs/GOAL-MAP-V105.zh-CN.md#当前可用程度bind-01先读这里)

## 最新 V105
- [源码及使用范围](v24/docs/V105-SOURCE-PREVIEW.zh-CN.md) · [编译器与编辑器](v24/bind-public-cli-release-v105-next/) · [冻结规范](v24/bind-v105-docs/BIND-0.1-STANDARD.zh-CN.md) · [十四项目标原文](v24/bind-v105-docs/LANGUAGE-GOALS.md)
- [具体按值浮点闭包原生](v24/bind-v105-nested-float-native-candidate/README.zh-CN.md) · [锁库签名只读浏览](v24/bind-v134-locked-signature-session/README.md) · [有限泛型流程证据](v24/bind-v138-generic-concrete-witness/MULTI-DATA-GENERIC-WITNESS.zh-CN.md)
- [Java 条件表达式兼容](v24/bind-java-record-project-v128/README.md) · [依赖规划标准库](v24/bind-v105-stdlib-dependency-graph/README.zh-CN.md) · [公开源校验清单](v24/SOURCE-LOCK-V105.json)

## 第一次从源码运行

**实际从公开源码冷构建成功的有限 V103 原生 Starter：** [详细安装与第一个原生程序](v24/docs/CLOSED-FLOAT-SOURCE-STARTER-V103.zh-CN.md)。40个新编译对象、两套原生核心真实链接，实际样例通过。该有限 Starter 不等于完整 V105 日常工具链。

```sh
python3 v24/verify-v105-source.py
```

[历史 V80 已验证源码入门](v24/docs/PURE-SOURCE-STARTER-V80.zh-CN.md) · [工具链要求](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)。新目录，不覆盖旧工程。原批准规则不会因源码导入或升级自动迁移。

本仓库是原创源码预览，不包含用户工程、私有数据库、实际批准或预编译运行时。原 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE) 保留（源码可用，不是 OSI 认证开放源代码许可证）。

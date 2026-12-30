# Bind

**一门面向 AI 和人的对象图语言。当前实现 V103，统一冻结语言标准 Bind 0.1。**

Bind 的程序主体是带稳定身份的对象图，而不是必须反复重写的文本文件。函数、端口和调用保持明确关系；原独立业务规则和版本检查均通过才接受修改。

## 最新 V103
- [最新源码及使用范围](v24/docs/V103-SOURCE-PREVIEW.zh-CN.md) · [编译器与编辑器](v24/bind-public-cli-release-v103-next/)
- [冻结规范](v24/bind-v103-docs/BIND-0.1-STANDARD.zh-CN.md) · [十四个原目标](v24/bind-v103-docs/LANGUAGE-GOALS.md)
- [具体浮点闭包原生](v24/bind-v103-closed-float-native-candidate/README.zh-CN.md) · [C do-while](v24/bind-c-structured-control-project-v126/README.md) · [Python 循环](v24/bind-python-keyword-project-v125/README.md)
- [统一业务诊断](v24/bind-v135-unified-multi-data-goal/MULTI-DATA-GOAL-DIAGNOSE.zh-CN.md) · [原子编辑草案](v24/bind-v131-atomic-leaf-draft/README.md)
- [当前公开源码校验清单](v24/SOURCE-LOCK-V103.json)

V103 已实际验证具体 Float32/Float64 闭包直接 AMD64、三入口独立诊断、受限 C 循环双向、89 个可查询普通库坐标及真实四点原子修改。本仓库是原创源码预览，不是完整历史运行工具包；无编译后二进制、原业务审批、私有数据库或用户项目。

## 初次运行语言

保留历史 [V80 已验证源码入门](v24/docs/PURE-SOURCE-STARTER-V80.zh-CN.md)。
从源码构建准确的解释核心和有限示例，不是 V103 全部能力。新 V103 完整所需的自有闭包源码及构建锁已公开，完整源码冷重建仍待验证；不要因此假称所有原生、兼容和图形入口已独立安装。

检查最新公开源码：python3 v24/verify-v103-source.py
历史入门：python3 v24/install-pure-starter-v80.py NEW_DIRECTORY

[系统工具链要求](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)。Linux x86-64；新目录，不覆盖旧工程。

## License

保留原 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)；这是源码可用许可证，不是 OSI 认证的开放源代码许可证。原许可与十四项目标不变。

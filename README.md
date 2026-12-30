# Bind

**一门面向 AI 和人的对象图语言。当前实现 V104，统一冻结语言标准 Bind 0.1。**

Bind 的程序主体是带稳定身份的对象图，不是必须反复重写的文本文件。函数、端口和调用保持明确关系；原独立业务规则和版本检查通过后才接受修改。

## 最新 V104
- [最新源码及使用范围](v24/docs/V104-SOURCE-PREVIEW.zh-CN.md) · [编译器与编辑器](v24/bind-public-cli-release-v104-next/)
- [冻结规范](v24/bind-v104-docs/BIND-0.1-STANDARD.zh-CN.md) · [十四个原目标](v24/bind-v104-docs/LANGUAGE-GOALS.md) · [当前进展](v24/bind-v104-docs/GOAL-MAP-V104.zh-CN.md)
- [认证只读图浏览](v24/bind-v133-atomic-session/STUDIO.zh-CN.md) · [局部流程预测](v24/bind-v136-multi-data-prefix-coverage/MULTI-DATA-PREFIX-COVERAGE.zh-CN.md)
- [Python while 转换](v24/bind-python-keyword-project-v127/README.md) · [文本行差异标准库](v24/bind-v104-stdlib-line-diff/README.zh-CN.md)
- [当前公开源码校验清单](v24/SOURCE-LOCK-V104.json)

V104 独立局部查询对照从约115秒降至认证首次约4.6秒、已开会话约66毫秒，查询输出相同；不代表原业务提交或整个图形编辑过程的耗时。原权威草案另有约9.54%的实测改善。局部流程明确保留未知；普通库目录已有90个坐标。完整日常工具链和全平台仍在开发。

## 第一次从源码运行

**已独立从公开源码冷构建的有限 V103 原生 Starter：** [详细安装与第一个原生程序](v24/docs/CLOSED-FLOAT-SOURCE-STARTER-V103.zh-CN.md)。真实冷建40个对象，两套核心链接及独立运行通过。范围限于具体闭合 Float 原生示例，并非完整 V104 日常工具链。

历史 [V80 已验证源码入门](v24/docs/PURE-SOURCE-STARTER-V80.zh-CN.md) 仍保留。

```sh
python3 v24/verify-v104-source.py
```

[系统工具链要求](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)。Linux x86-64；新目录，不覆盖旧工程。

本仓库是原创源码预览，不包含原业务审批、私有数据库、用户工程及预编译运行时。

## License

保留原 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)；这是源码可用许可证，不是 OSI 认证的开放源代码许可证。原许可与十四项目标不变。

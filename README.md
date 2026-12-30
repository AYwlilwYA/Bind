# Bind

**面向 AI 和人的对象图语言。当前实现 V109，统一冻结标准 Bind 0.1。**

程序本体是带稳定身份的对象图。修改一个定义，其他调用仍指向它；类型正确不意味着业务正确。独立业务规则和当前版本检查通过后才接受变更。

## 现在实际可以做什么？
- 创建普通 Bind 图程序、解释执行及在已支持 Linux x86-64 范围编译原生程序。已独立复现有限具体浮点组合核心。
- 同一具体泛型数据函数处理 Bool、Float32、Float64，独立可信原生门禁证明后实际6例源码、IR、原生一致；53步13原生区域，未证明的一般高阶仍拒绝。
- 文件运行时实际观察资源取得与关闭返回，三个合成正常/错误场景源码与独立IR六次均取得5个描述符、5次成功关闭。正常发布121精确字节，错误不发布。离线凭证未验证、缺证保持UNKNOWN，不假装普遍泄漏检测。
- 两个独立合成目标六例实际流程对齐；最终结果相同但多执行一次且顺序错误的未接受草案实际冲突，定位稳定调用节点。
- 共享函数签名增加参数对齐板真实静态预览三个调用，保留旧参数和旧求值顺序，新输入由人明确选择，不猜。未执行新业务 Gate 或提交。
- CSV 命名表头投影和类型导入，37直接+14组合源码/IR、实际独立Gate9、原生9，包括128行合成输入。
- C 有限比较函数指针和结构化排序双向兼容，352定义域实际源码/独立IR和独立 C 一致，704次独立C执行，未宣称 Bind 原生或任意 C 指针。

**尚非成熟通用语言：** 通用泛型/高阶混合原生、完整多语言生态、Windows/Android 原生工具链、成熟通用 IDE 及任意自动业务证明尚未完成。

[本版实际可用程度与十四项目标地图](v24/bind-v109-docs/GOAL-MAP-V109.zh-CN.md#v109-当前进展先读这里)

## 最新 V109
- [源码及使用范围](v24/docs/V109-SOURCE-PREVIEW.zh-CN.md) · [编译器与编辑器](v24/bind-public-cli-release-v109-next/) · [冻结规范](v24/bind-v109-docs/BIND-0.1-STANDARD.zh-CN.md) · [十四项目标原文](v24/bind-v109-docs/LANGUAGE-GOALS.md)
- [具体泛型原生](v24/bind-v109-generic-data-native-candidate/README.zh-CN.md) · [文件生命周期](v24/bind-v138-file-lifecycle-observation/FILE-LIFECYCLE.zh-CN.md) · [独立流程对齐](v24/bind-v142-multi-data-workflow-goal-alignment/README.zh-CN.md)
- [共享函数参数对齐](v24/bind-v109-signature-alignment/README.zh-CN.md) · [CSV 命名列投影](v24/bind-v109-stdlib-csv-header/README.zh-CN.md) · [C 比较回调](v24/bind-c-closed-callback-project-v133/examples/SCOPE.zh-CN.md)
- [当前公开源码校验清单](v24/SOURCE-LOCK-V109.json)

## 第一次从源码运行

实际独立验证的 [V103 冷构建源码 Starter](v24/docs/CLOSED-FLOAT-SOURCE-STARTER-V103.zh-CN.md)；从该本地冷建的精确环境，已实际重新编译新 V105 两套原生核心：[V105 有限原生源码增量复现教程](v24/docs/NESTED-FLOAT-INCREMENTAL-SOURCE-STARTER-V105.zh-CN.md)。V109新候选从确切旧已验证依赖独立编译、链接，非整个 V109 全源码冷安装。

```sh
python3 v24/verify-v109-source.py
```

[历史 V80 已验证源码入门](v24/docs/PURE-SOURCE-STARTER-V80.zh-CN.md) · [工具链要求](v24/docs/SOURCE-TOOLCHAIN.zh-CN.md)。新目录，不覆盖旧工程；升级不会自动迁移旧批准。

仅公开原创源、必要构建锁、合成示例和文档，不含用户项目、私有数据库、实际批准或预编译运行时。保留原 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)；源码可用，不是 OSI 认证开放源代码许可证。

# MapPatch 普通目录增量（源码预览，未安装）

已有 [MapPatch 源库及可复现实例](../bind-map-patch-library-research/README.zh-CN.md) 的真实 38 例 source/独立 IR（76 次）和另 7 个独立合成 Gate 与 7 次保存后运行不变。V153 已安装实际目录仍为 105 项。本目录新增的是一个待合并、经过独立源代码物化验证的普通目录接线，不是 V154 已安装版本，也不是测试通过的 106 项目录。

`active-overlay.patch` 针对 `SOURCE-MAP.json` 中的八个精确已公开 V152 源文件（V153 对应字节不变），补入目录/冷启动/本机工具依赖重绑。两份新文件是原样目录描述与工作流 helper；实际库和实例无需重复复制，使用原公开 MapPatch 源。所有相对逻辑路径和原始/新 SHA 见 SOURCE-MAP。此补丁只能用于**独立源码副本**，不应直接修改已封存 V153 工具链。与其他研究增量合并时必须重新推导各当前依赖 SHA，而不是覆盖其他改动。正式安装清单、原验证和实际运行仍须完成，不能手造身份。

预期新安装为 106 项、39 个精确扩展。以后经真实安装验证，应由普通 `project library plan --package <APP> --entry preview --library-lock <LOCK>` 做静态完整锁诊断；`project library prepare` 无需手工 library-dir，由原有普通目录分发精确来源，但实际创建工程仍须用户明确审阅独立规则并批准精确 policy。这个目录接线尚未进行上述新安装/实际无目录回归。现在可按原公开源库说明使用显式外部库路径，不必等待新目录。无生产授权、外部事务或通用 native 声明。

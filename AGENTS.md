# AGENTS.md — Bind 使用者与内部开发者

## 用 Bind 编写或维护程序

AI 先读 [AI 图优先指南](AI-START.md) 和短路线 [AI-ROUTES.json](AI-ROUTES.json)，再选择真实工具及当前工程。完全零基础的人从[第一课](LEARN.zh-CN.md)开始。**Bash 的 `bind` 是内建命令。公开学习路线使用仓库根 `./bindlang` 和明确 context；直接调用时使用已核验的 CLI 绝对路径 `"$BIND"`。** 实际生成的启动/提交命令若以裸 `bind` 开头，只替换该首词，核对其余参数，不自动执行回执。

- 无已接受工程时，才从独立小程序草案和独立正确规则创建新工作区；人明确审阅规则。不能倒推规则让实现通过。
- 有已接受工程时，只使用实际 workspace/locator 和当前 Pin；程序本体是稳定对象图，文本只是投影。先查 DefID、NodeID、PortID 和局部反向引用。不要全量读写源 JSON、重写导出的文本、访问 SQLite 或猜造 ID/指纹/新 Pin。
- 最小语义修改 → 原 preview/check → 明确确认 → 原 Gate/CAS → 保存本次实际新 Pin；不支持的结构如实报告。只读查询不授权执行、写入或提案。
- 使用 `--request-file` 传实际原语请求。运行、查库和编辑只使用当前能力/锁/授权。失败或超时保留原始回执，绝不盲重试提交或修改业务规则绕过拒绝。
- 绝不把实验源码、私有验收历史、版本号、目录声明或成功预览当成已安装运行能力。外部使用文档不是内部实现规范。

## 在本仓库开发 Bind 编译器/工具链

编译器自身的 C/C++/Python/JS 源是普通实现文件，不适用 Bind 用户项目的图事务命令。保留冻结标准 Bind 0.1、既有标准库/API 及历史证据；使用正常源码版本控制、精确构建/测试与独立审查，不凭文档断言新增功能。内部历史证据、实现范围和差异从 [DEVELOPMENT-HISTORY.md](DEVELOPMENT-HISTORY.md)、[DEVELOPMENT-TOOLS-HISTORY.md](DEVELOPMENT-TOOLS-HISTORY.md)、[CAPABILITY-ROUTES.json](CAPABILITY-ROUTES.json) 与其所指版本源码映射/十四项目标读取，不把这些大文件当外部用户教程。没有实测的范围明确标注，不能替用户审批、伪造清单/哈希/回执或改历史结果。具体工程能力依真实工具返回。

本说明适用于本仓库；它不授权外部发布、宿主权限或业务批准。

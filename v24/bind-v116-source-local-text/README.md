# 从本地编译器源码直接用文字开始一个多库项目

此路径适合自己编译 Bind 核心的开发者，而不是官方预装工具链。仍使用冻结的 Bind 0.1，自己的程序图是唯一权威。现有旧项目和原核心不会迁移。

1. 已从审查过的源代码编译核心时，请取得原 `bind project source-local build` 返回的本地构建证明与可信摘要。它不是规则批准。
2. 写两个普通文字文件：自己的程序 `main.bind` 和独立业务规则 `rules.bind`。可照 [双库入门教程](../bind-v150-text-bootstrap/START.zh-CN.md) 的实际 Param / Returns / Record 和 Interval / Ordered 例子。
3. 将所需库放在显式本地目录，源文字的 use 行明确指出库坐标。执行如下预览；尖括号部分换成自己的实际路径和值。

    bind project source-local plan --text-source main.bind --rules-text rules.bind --library-dir library --attestation <实际本地构建证明> --attestation-sha256 <构建工具返回的可信摘要> --package App.Local --entry main --review review.json --directory new-project

此命令自动产生完整的普通依赖锁、程序图、独立业务规则和审阅命令，不需要手写任何应用/规则/锁 JSON 或自己计算源码与规则摘要。可选传入原有 `--library-lock`；所有旧行保持精确。此时没有新 Store，没有接受业务规则，没有运行程序。

4. 读完输出中的全部独立规则，只有确实认可其输入和预期结果，才复制工具返回的 `start_command`。它包含准确的 `--review-sha256` 及 `--accept-reviewed-rules`。启动重新派生并检查全部原输入、依赖及本地核心，实际经过原独立 Gate，之后才产生新项目。
5. 使用返回 locator 和本地 Pin，按 `bind project source-local run --help` 运行。原手工 `start` 参数和原 graph query/preview/commit 仍可用。

真实独立源码环境已以 GCC 14.2 重建的不同核心运行两库示例，原 Gate 三项通过且重叠量、例程结果符合独立规则。没有官方 ELF 或安装清单。GCC 12.2 尚未在此环境重建实测。本地核心的普通文字编辑目前仍是下一步，不要把官方工作区的 `text commit` 路径假称兼容本地 Pin。

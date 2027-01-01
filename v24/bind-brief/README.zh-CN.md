# 可选：把 Bind 的日常大回执缩短

Bind 原 CLI 和程序图仍是唯一实际操作入口。这个独立 Python 小工具只调用原 CLI、保存原始回执并显示较短的摘要；不用它也完全可以照常开发。它不会改变原 JSON 返回格式、Pin、业务规则、权限或编译器，不自动同意或提交任何修改。

用实际 Bind 可执行文件绝对路径，避免 Bash 自带的 bind。脚本需要 Python 3 标准库，无其他依赖。在**已有工程目录**运行下面命令；REC 指向工程之外的一个已有可写目录。每次 `--receipt-dir` 指定新的、尚不存在的子目录，保留旧回执。

```bash
BIND="/你的Bind安装/实际CLI目录/bind"
BRIEF="/公开仓库此目录/bind-brief.py"
REC="/你的工程之外/receipts"
mkdir -p "$REC"

python3 -I -S -B "$BRIEF" --bind "$BIND" \
  --receipt-dir "$REC/plan-1" -- \
  project plan --text-source modules.bind --rules-text rules.bind --review review.json
```

这是示例中的普通多模块路线；本机构建的 source-local 项目仍按原文档提供确切 attestation、库目录和 plan 参数，只把原 CLI 后面的实参放到 `--` 之后。原有 plan 输出的完整独立规则和 review 摘要仍在原 review 文件和 `stdout.raw` 中。摘要给出 `review_file`、`review_sha256`，及包含实际 BIND 路径和实际工作目录的 `next_command`。先读完整规则，明确接受后才执行它；摘要不是批准。

图编辑预览也是同样操作。已有正式接受项目、已有确切 `pin.json` 和 `edit.json` 时：

```bash
python3 -I -S -B "$BRIEF" --bind "$BIND" \
  --receipt-dir "$REC/edit-preview-1" --next-pin "$PWD/pin2.json" -- \
  project preview --pin "$PWD/pin.json" --request-file "$PWD/edit.json"
```

`--next-pin` 是此可选摘要器的参数，仅用于在原真实 graph preview 成功时生成原 CLI 的下一条 commit 命令；它不会创建 Pin 或执行 commit。原预览返回的候选指纹、原 Pin、精确请求和预览 token 都必须一致，且指定新 Pin 不存在。仍先读完整原预览回执、确认修改；如采用生成的命令，原独立业务 Gate 和 CAS 仍会决定是否接受。若是本机源码图，原来的 `project source-local preview --locator … --local-pin … --request-file …` 参数保持不变。

摘要不超过 8 KiB，保留原结果/退出码/明确 Pin 字段、检查结果、节点身份和准确失败字段（如果原 CLI 提供）。业务失败时，保留实际 case、expected、actual 或大字段的明确摘要哈希；旧指纹失败时，只标出请求中的节点及该请求指纹，不谎称已经观察到新的当前指纹。完整原始输出在每个新回执目录中：

- `stdout.raw`：原 CLI 逐字节输出（仍是原机器模式 JSON）
- `stderr.raw`：原 CLI 原始 stderr
- `child-result.json`：原参数、工作目录、CLI 摘要、原退出码和两个原始流摘要

回执目录为私有模式 0700，文件 0600，可能包含本地项目数据和预览 token，不应上传或公开。若额外摘要/归档发生错误，不要因包装器异常盲目重试一个可能已经提交的操作；先按原 CLI 的 current Pin/locator 重新确认。小型 query 原始结果通常更短，可以直接用原 CLI。这个工具主要减少大型 plan/start/preview/commit 终端回执，并为自动化保留原始机器输入，不是新语言 profile、自动授权或性能优化。
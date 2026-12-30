# AI 日常编辑：小回执，不失去完整原证据

现有普通工作区的 `bind text preview` 与 `bind text commit` 可以添加 `--receipt compact`。原预览令牌、实际接受 Pin、Gate 摘要/数量和状态仍保留，旧默认完整输出行为不变。可同时使用 `--full-receipt NEW_FILE` 将这些实际完整输出原样保存在尚不存在的新路径，不能覆盖。验收不通过时不会有新接受 Pin。

例如：

    bind text preview --workspace <现有工程> --pin <当前Pin> --definition <准确函数ID> --text-file changed.bind --receipt compact --full-receipt preview-full.json
    bind text commit --workspace <现有工程> --pin <当前Pin> --definition <准确函数ID> --text-file changed.bind --preview-token <实际预览令牌> --next-pin head.json --receipt compact --full-receipt commit-full.json

预览与提交使用原检查及 CAS；只在实际接受后产生新 Pin。归档输出失败不意味着原接受被回滚。请根据回执报告的接受状态和当前 Pin 恢复，不要盲目重试。可省略内容以明确的摘要、字节数和省略标记报告，不伪造截断的身份。

真实单次 Gate3/CAS 测试原全文 14,264 字节，终端精简到 3,637 字节，归档与原 Gate 证据一致。对另一已经实际执行两库工程的原回执进行独立投影复验：预览 213,080→2,262 字节，提交 226,619→3,396 字节。这是输出字节数，不是模型 Token 计数。精简回执目标上限 16 KiB，另存的完整回执不受此限。

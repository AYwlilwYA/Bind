# 固定时长与保留期限预览
Bind.Time.Duration@1 是纯值库，输入固定单位时长文本，例如 PT1H30M，输出 {seconds:5400,nanos:0}；支持严格顺序 P...D / T...H...M...S、最多9位小数秒，至少一个分量，最大64 UTF-8 字节、每整数分量最多12位、总秒数不超过315537897599（到此上限纳秒必须为0）。不支持年、月、周、符号、其它 ISO 8601 写法、时区规则或隐式时钟。错误返回 kind 和从0起算的字节偏移。原包和核心不改。
Example.RetentionDeadline@1::preview 使用该解析器、现有 Bind.Time.Offset@1 和 Bind.Time.UTC@1，从调用者明确提供的 created_at 与 ttl 算出精确截止时刻和保留原固定偏移的格式化文本。示例自己的业务规则是最多30天；超过1ns也拒绝。没有文件修改、网络、删除或隐式授权。先查看 examples/policy.draft.json 的独立预期（只是合成草案，不是当前用户批准）。
在实际包含此精确目录项的新安装中（尚须验证新安装）可用普通 bind project library find/inspect/plan 查询 Bind.Time.Duration@1；用 project library prepare --package examples/Example.RetentionDeadline@1.json --entry preview --directory NEW --args-file examples/args.json 进行显式本地预览，无批准。只有独立审核合成规则并显式传入对应批准摘要后才可新建自己的测试工程；不要自动接受此草案。
此前原始 V148 通过23组纯解析 source/independent IR（46次）及单独显式合成业务9项普通 Gate 和9次普通执行。没有原生、完整ISO或用户生产环境结论；当前目录候选尚未证明合并安装。

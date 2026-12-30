# 普通包版本兼容性审阅：不是自动解依赖

`Bind.Package.Compatibility@1::evaluate(candidates,requirements,current)` 用于多个团队提供显式候选及版本范围时，看到所有请求方是否认为每个候选满足限制。它不会选择版本、改锁或安装包。调用者提供候选的精确 id、opaque coordinate_version、64小写十六进制 canonical_sha256 文本、独立声明的 semver 标签；仅语法验证所提供值，不验证仓库/包文件/标签真实性。绝不会猜测坐标 `1` 等于 `1.0.0`，也不会把 build metadata 同优先级当成同一包。现有锁列表原样返回；候选与精确锁相同/不同版本/未锁有明确标志，相同坐标不同 digest 直接拒绝。旧真实 package lock、archive、Gate/CAS 不变。

每项 requirement 是 requester、id、lower、upper、include_lower、include_upper；仅既有普通 SemVer precedence，重复同一 requester/id 拒绝，允许同一 id 多人提出范围。不支持 npm/Cargo/Maven 等范围语法、传递依赖自动发现、solver、网络、最新版本别名、签名认证或自动批准。每候选原输入顺序返回匹配约束数和未满足的原 requirement 索引（0起），状态 eligible/blocked/unconstrained；unconstrained 不等于批准。每个有明确要求的包按首次出现顺序报告候选数、合格数、请求方数，compatible_options/no_candidate/no_compatible_candidate。后者只说明**给定候选中**没有同时满足的，不能证明所有可能版本无解或代码接口兼容。锁值本身没有语义版本推断；使用者仍需以真实 package 归档/精确 SHA 验证、业务 Gate/CAS 显式升级。

最大64候选、64要求、32旧锁、256次候选/同 id 要求区间判定，标签1..128 UTF8 bytes，并使用既有严格 SemVer 解析器子集（ASCII，单标识符≤64、预发布及 build 各≤32）；预算超限返回完整错误、不产部分选择。拒绝重复候选同精确坐标、重复旧锁 id、重复 requester/id、坏 digest/标签、非法版本/反向区间。相等边界且排除任一端则是合法空区间，有明确 no compatible。全程纯图，无宿主权限。

合成例 `examples/example.args.json` 为12个包、30个候选、24个请求方限制（10包有候选、2包没有），11项旧锁原样保留；部分候选符合、部分互相冲突，预发布及 build 标签按显式范围判断。独立 Python 参考验证预期，不是来自包注册中心或真实业务批准。实际直接 source/独立 IR 34个正负边界案例；值与步数一致。没有当前原生或独立业务 Gate 声明。

开发候选用当前实际 CLI `bind check --package library/Bind.Package.Compatibility@1.json --package-entry evaluate --library-dir DIR --library-lock library/Compatibility.lock.json`，DIR含原精确 SemVer@1 和本库；同参数 `bind run` 加 `--args-file examples/example.args.json`。待正式目录纳入后可普通 `bind project library find 'Package.Compatibility'`、`inspect Bind.Package.Compatibility@1 --export evaluate`、`plan ... --entry evaluate`；原实际 `project library upgrade-plan --replace EXACT_COORDINATE` 和显式 Gate/CAS upgrade-commit 仍为唯一现有批准路径。本纯审阅函数不改变该命令。

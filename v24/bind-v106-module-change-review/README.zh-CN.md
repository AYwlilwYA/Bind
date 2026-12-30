# 模块修改审阅：已有普通库组合示例，而不是新语言核心
本应用 Example.ModuleChangeReview@1 是合成软件项目数据工作流。开发者需要回答：某份候选文本是否仍对应明确的原文本、修改了什么、明确依赖图上哪些后继受影响、给定的必要文本行是否仍存在。应用普通源依赖已经验证的 Bind.Std@9、Bind.Text.LineDiff@1 与 Bind.Graph.Dependency@1，精确锁在 examples/review.lock.json，不重复发布旧库。

输入是明确提供 module ID/label/base 文本、依赖边 before→after、候选 ID/expected_old/replacement、required_lines{id,line} 和 max_changed。module ID 而非 label 决定对象；基线与 candidate.expected_old 必须字节/文本精确一致，拒绝过期或重复候选，不猜测缺失模块。候选无实际变化不计入 changed。使用原 LineDiff 比较并严格应用脚本，重建文本与 replacement 完全相等。使用原 Dependency plan/verify_order/affected，按明确拓扑层级给出完整 order、changed（候选顺序）、affected（模块声明顺序）和计划 rebuild（完整拓扑顺序过滤），输出有变化模块的详细编辑脚本。无文件读取、写入、真实构建执行或图权威修改。

明示规则只有必要文本行必须存在于最终文本，以及实际变化模块数量限制；不是语法、业务语义、安全性或兼容性证明。例如某个合成模块必须保留 API_VERSION=1 和 TEST_REQUIRED=true，若必要文本行不存在会明确 Rule 错误，并且不返回计划。规则是输入数据示例，不是用户生产审批，真实项目还必须使用独立原 Gate、明确版本/Pin、完整测试；应用不把图的静态波及推断当成已验证程序行为。真正 Git/CI 接入需另有明确授权的版本定位器、实际关系生成、真实运行和 CAS；本例不执行，也不自动猜测关系或目标。

边界：最多32模块、16候选、32必要行、max_changed 0..16；模块 label 非空≤128 UTF8字节、基线和新文本各≤16384 UTF8字节；原 LineDiff 额外限制每侧128行、每行512字节及总文本16384字节，原 Dependency 的边256等原门限不变。必要行≤512字节，重复或未知必要行声明拒绝；换行按 LF 拆分，CR 作为文本保留。错误为明确 typed Sum: Input、Graph、Diff、Rule。必要行只作逐行相等检查，不解释代码。

最短普通运行：现有完整核验工具链安装了三项原库时，进入例子目录并设置 BIND 为当前 bind 的真实路径：
    "$BIND" project library prepare --package Example.ModuleChangeReview@1.json --entry review --args-file small.args.json --directory new-review
    "$BIND" project library run --directory new-review
medium24.args.json 是合成24模块48条依赖边的中型数据（类型/错误/codec、配置、日志、storage、HTTP、service、worker、tests、docs、package、deploy 等说明标签），四个明确文本变化、五项必要行，返回详细波及和20个重建计划模块，不代表真实源码或生产构建。如正式目录尚未提供 Dependency@1，显式复制三个原库源码到新本地库目录并使用原 package-lock/check/run 与此处精确 lock；不要伪造目录、关闭验证或猜版本。

独立 Python graphlib、最短编辑成本 DP、显式规则参考在 oracle/，不是 Bind runtime。真实源 VM/独立 checked IR 23例含小/中型、无变化、过期原文本、循环、重复/未知、必要行移除、数量限制、错误行大小、Unicode/CRLF；未做新批准 Store、原生或真正 CI。实际中型用346268 checked ticks。完整测试合成数据及预期在 cases.json。

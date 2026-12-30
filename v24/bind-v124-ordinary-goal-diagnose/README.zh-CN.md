# V124：普通 Bind 工程的目标诊断

同一套 Bind 0.1、同一个现有 `standard-goal-diagnose` 入口，没有新语言标准、自动批准或自动提交。现在可对已接受的精确普通 GraphMove 单入口工程使用已有的独立目标工具。程序原有规则和独立目标不是一回事：不能把程序自己产生的结果当成业务目标。

## 从哪一步开始

这是增量源码发布。需真实、独立准备并核验的既有完整 CLI/核心及 GoalStore 工具链，并将本次两份源码纳入独立新版本的真实 CLI 同目录与正式组件清单（精确基础版本与依赖见 DEPENDENCY-SCOPE.json）。不能只复制两份文件覆盖运行中的旧安装或自动升级旧项目，也不能把 GitHub 源码 checkout 当成已安装工具链。实测基于精确已有 V116 物理 CLI 的隔离源码投影，并非完整 V124 安装复验。

以下 `BIND` 是经核验的新独立投影入口，`WORK` 和 `PIN` 是你自己已有的普通工程及确切已接受版本路径。先看帮助、再看案例：

```bash
"$BIND" standard-goal-diagnose --help
"$BIND" standard-goal-diagnose catalog --workspace "$WORK" --pin "$PIN"
```

没有独立目标绑定时，只显示原项目已批准的案例目录、精确结构检查等信息；独立目标为 UNKNOWN，不运行案例或替你猜测业务规则。目录每页默认 8 条，最多 16 条，继续阅读可用实际返回的 `next_offset` 传给 `--offset`。

要真正比较一个案例，先在现有 `standard-goal-wizard` 工作流中独立写下并审阅自己的预期，明确批准后保存原批准回执，以及当时**未批准的原 preview 文件**。原始回执文件必须准确，不能用命令提示、后加工组合 stdout 或另一个项目的文件代替。

把这三个已经存在的独立目标文件路径（全是实际本机绝对路径）写入自己的 `binding.json`，无需重新手算 SHA 或复制规则内容：

```json
{
  "schema": "bind.ordinary-goal-binding-v1",
  "profile": "typed-match",
  "store": "/your/local/existing-goal.sqlite",
  "approved_receipt": "/your/local/existing-approved.json",
  "origin_preview": "/your/local/original-preview.json"
}
```

`profile` 这里只指原向导的目标格式（typed-match 或 branch），不是新的 Bind 语言版本；必须与既有原回执一致。这个绑定仅引用已有批准，不授予批准。

```bash
"$BIND" standard-goal-diagnose catalog --workspace "$WORK" --pin "$PIN" \
  --goal-binding binding.json
"$BIND" standard-goal-diagnose analyze --workspace "$WORK" --pin "$PIN" \
  --goal-binding binding.json --case EXISTING_CASE_ID --output NEW_PRIVATE_DIR
```

从目录选一个实际已有的 ID。只有该原案例的输入与独立目标唯一相符才运行；输出是新的私有诊断目录，已有目录不会被覆盖。目标端点、实际源与 IR 运行结果、独立目标是否相符和整体控制路径证据分别显示。未获得全路径证据时仍是 UNKNOWN；局部相符不表示所有路径正确。指定独立现有 typed-match 有界域的 `--branch-domain DOMAIN` 仅生成原 `standard-branch-coverage` 的下一条精确命令和预算，不自动运行或声称预测成功。

## 有限纠错

对已经存在的、精确原有限顺序纠错请求，可主动选择：

```bash
"$BIND" standard-goal-diagnose repair --workspace "$WORK" --pin "$PIN" \
  --repair-request EXISTING_FINITE_ORDER_REQUEST --output NEW_PRIVATE_REPAIR_DIR
```

这里只接入原来已经实现的两个必需相邻直接调用的“保持 / 对换”候选。请求需引用原独立目标及现有批准案例，不与普通目标绑定混用。真实唯一目标匹配且通过原完整 Gate 才返回 verified proposal；没有充分证据则 proposal 为 null。它不发布、不修改原工程、不新增批准；不要把建议当作已经提交。保存的完整 Gate 回执会由本入口再核对原案例身份、输入、期望、真实结果、引擎与候选源。后续执行原正式预览/提交仍须用户明确选择并满足原权威。

## 实际已验证范围

- 自有 V86 练习：原 8 个案例；无绑定目录返回 UNKNOWN、无执行，错误的装饰 stdout 当作原回执实际 E_PIN。正确原文件绑定唯一匹配 2/8 案例；明确选 main-1 的真实源/独立 IR 一致（102 步），独立目标返回 observed_match，原稳定端点 N117、PC15，完整控制路径仍 UNKNOWN_NOT_PROVEN_BY_SUMMARY。预测没有执行。
- 另一自有 V144 顺序练习：保持/对换两候选各真实执行 4 条。结果值相同不代表因果顺序正确；保持候选 3 条顺序不符，对换 4 条匹配，原完整 Gate4 真实通过，其实际保存回执由新入口核实，返回候选建议。弱证据练习（一个两候选都匹配的等值输入）返回 UNKNOWN、proposal:null，没有重跑 Gate。
- 两组实验均未发布程序或新批准，旧 ProgramPin、独立目标与原权威原始文件未变，未创建独立目标 SQLite sidecar。不是任意目标自动修复、全控制路径证明或预测覆盖已经完成的声明。

**当前存储边界：** 独立目标库必须是可信本机、无并发写者且已经 checkpoint 的原 GoalStore 文件。现有旧逻辑查看接口不是 SQLite mode=ro，存在 WAL/journal（哪怕空文件）时新入口拒绝；不会自动恢复或 checkpoint，也没有跨两个数据库的原子快照保证。对原程序 Pin/政策、文件身份、SQLite data_version、独立目标文件原 SHA 等在真实 delegated 操作前后检查，不修改原权威。非此范围先明确停止，不要删除 journal 来强行通过，其他旧诊断入口的协议保持不变。

## 补充分支预测实际验证

在上面的普通工程中，使用已存在的独立目标与明确原有限输入域，统一目录入口实际生成了原分支覆盖工具的下一条精确命令，未自行执行。随后在同一当前已接受版本，另一次单独授权实际执行原覆盖工具，明确将搜索预算设为 0：只处理原 8 个已批准输入，不探索新输入、不新增批准。

8 个原输入的有限预测均实际核对；每例分别执行原源码/独立 IR 及流程观察源码/独立 IR，路径一致，原独立完整结果全部匹配。实际显示 8 个控制位置、48 个有界访问目标，其中 37 个已由原目录案例观察，11 个仍为 UNKNOWN（不是不可达）。8 个案例中只有 2 个具有独立流程目标且实际匹配，其余 6 个的独立流程正确性仍未知。此结果并不穷尽整个巨大输入域，不表示已实际生成新的探索输入、不自动产生新批准或提交。

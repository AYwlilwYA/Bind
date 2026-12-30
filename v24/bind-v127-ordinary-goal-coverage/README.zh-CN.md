# V127：普通工程同一目标诊断入口，明确运行有限分支覆盖

仍用 Bind 0.1 和已有 standard-goal-diagnose，原程序 Pin、独立规则、业务批准、原既有 Gate/CAS 和有限纠错保持不变。本次把已有有限分支预测/实际观察工具接入同一普通工程入口，由用户明确选择才运行；没有新增独立命令，没有自动修复或自动批准。

## 如何使用

这是附加源码，不是完整安装。需要真实独立准备并核验的新 CLI 投影，将本目录的两个精确模块（相互绑定）纳入真实 CLI 同目录和正式清单；保留原 V124 历史源码、旧安装和旧权威，不能直接覆盖正在使用的安装。实际测试在原精确 V116 物理工具链的隔离源码投影完成，完整 V127 正式安装未验收。[精确依赖](DEPENDENCY-SCOPE.json) · [原 V124 目标绑定与普通诊断说明](../bind-v124-ordinary-goal-diagnose/README.zh-CN.md)。

先有原已接受的普通单入口 GraphMove 工程、真实明确当前 Pin、已经独立审阅并批准的 typed-match 目标和原真实未批准向导 preview，再依 V124 创建仅含原 GoalStore、批准回执、origin 路径的绑定文件。已存在的原有限域请求文件明确 baseline、axes、visit_window，由原目标/业务意图决定，不能由程序当前输出代替。真实的有限域格式请看 真实 CLI 的 standard-branch-coverage --help 和 project guide --topic goal。

先使用旧入口查看原案例目录/有限域下一步命令，默认不执行预测：

```bash
"$BIND" standard-goal-diagnose catalog --workspace "$WORK" --pin "$PIN" \
  --goal-binding "$BINDING"
"$BIND" standard-goal-diagnose catalog --workspace "$WORK" --pin "$PIN" \
  --goal-binding "$BINDING" --branch-domain "$DOMAIN"
```

明确需要实际运行该已审阅有限域时：

```bash
"$BIND" standard-goal-diagnose analyze --workspace "$WORK" --pin "$PIN" \
  --goal-binding "$BINDING" --branch-domain "$DOMAIN" --execute-coverage \
  --trace-limit 640 --output NEW_PRIVATE_DIR
```

只在原已批准目录最多8例、原 typed-match 目标/真实 origin、实际当前普通 scope 内使用；此执行模式不再传单例 --case 或 repair。原有限分析预算为最多30000 states、64 queries、250ms solver、8 loop backedges，trace≤640。默认不探索新输入。如果明确允许最多一次原有限搜索，添加 --coverage-searches 1；另选不存在的新输出目录。其他原工具范围不随本入口自动扩展。

## 怎么看结果

- prediction：有限模型的预测与未知；未观察不代表不可达。
- observed：真实原案例、原覆盖项目、实际新观察、仍 UNKNOWN 的项目，分别计数。
- independent_target：只有实际原独立目标匹配/冲突才有结论，未知不猜。
- new_witnesses：新具体输入及观察结果摘要。新回归建议 expected:null、REQUIRED_NOT_APPROVED；即使这个输入碰巧匹配已有独立目标，也不能把观察结果抄成应当结果，或自动把新建议加入正式 Gate。
- 原完整证据保存在新私有输出目录，摘要列出实际原报告和证据成员的 SHA、size、mode。这个入口没有执行正式完整 Gate/CAS、没有接受新版本或自动修复；真正更改业务规则或程序仍须原明确审阅与提交。

## 实际验证

在自有隔离合成普通工程，明确执行两种真实覆盖请求：

| 实际探索限额 | 原批准案例实际核对 | 有限目标已观察 / 总数 | UNKNOWN | 实际耗时 |
|---|---:|---:|---:|---:|
| 0（默认） | 8/8 | 37/48 | 11 | 7.235 秒 |
| 1（明确额外搜索） | 8/8 | 40/48 | 8 | 11.086 秒 |

限额1出现一个真实新具体见证（147步），稳定原端点 N117/PC15 的真实标签 Invalid→Invalid 由原工具报告。原8例加新输入的独立目标状态：2匹配、7未知。新见证仍是未批准建议、expected:null，非新业务规则。两次各五份原模型/实际观察/覆盖/原端点报告与之前直接原工具运行的精确字节一致。没有发布、自动批准、自动修复或正式新 Gate/CAS。测试前的 harness 参数拼写错误已纠正，未触发执行或权限操作。不声称这些耗时是任意工程速度。

另外实际验证6项选项边界：原 catalog + domain 仅打印命令（NOT_RUN_EXPLICIT_EXISTING_DOMAIN、actual_cases:0、next executed:false、无修复）；未选 execute 却请求 searches1、execute 与 case 混用、searches2、execute 缺 domain、catalog 上 execute，五项均实际 E_INPUT，在进入分支引擎前拒绝，未产生禁止的输出，原权威保持。未在其他不相关权限范围执行实际测试。

**存储边界延续 V124：** 独立 GoalStore 必须是可信本地、无并发写者且已 checkpoint 的原文件。旧逻辑读取不是 SQLite mode=ro；有 WAL/journal（即使空文件）拒绝，不自动恢复/checkpoint，不将两个数据库当一个原子快照。原文件、Pin、原程序 DB data_version、审批目标与委托原证据前后核验。新证据树最终检查最多5MiB 已分配空间、单文件4MiB、1024成员；超过拒绝成功摘要，不自动删除。这是事后证据限制，不保证运行期磁盘峰值。源、旧接口与历史原 V124 只读 catalog/analyze/repair 流程保持。

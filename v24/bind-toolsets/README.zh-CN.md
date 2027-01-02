# 同一 bindlang 入口，明确选择工具版本

根目录 `./bindlang` 的 setup、context、tool-info、plan、start、run、graph、preview、commit 保持同一用法。内部现在只有一张固定公开工具版本注册表，版本是**本机源码工具组合**，不是新的语言标准、语言 profile 或业务权限。

- `legacy`：原 V180 学习工具。原 `learn.py` 和真实旧学习根不变。
- `current`：原实际公开521源码学习工具，仍是固定默认。
- `current-flow`：实际公开的522源码工具（合并非相邻流程修复提案及独立只读 WAL Studio）。仅显式选择，不自动升级旧项目。不是正式安装或新编译 Core。

## 只准备一次，旧项目不迁移

已有成功学习根时，不需要重新 setup。继续使用原路径的 context，就会读该根唯一真实学习描述符，决定原工具路径，而不是按最新 Git HEAD 自动升级。旧 context v1 文件没有改变。新旧根均不可覆盖、合并或改描述符。

如果还没有521学习根，按 [当前一键学习教程](../bind-current-learning/README.zh-CN.md) 从完整公开 Git、Linux x86-64/WSL、真实 Core 依赖准备：

    REPO="$(pwd -P)"
    CURRENT="$HOME/BindCurrent-New"
    ./bindlang setup --directory "$CURRENT" --cc /usr/bin/gcc-14 --cxx /usr/bin/g++-14

不传 --version 默认为 current；显式 --version current 完全相同。原真实 V180 可按原说明显式提供 --legacy-learning。如果要新建 legacy 根，仅选择 --version legacy，原 learn.py 的参数条件不变。

若要试用新522工具，先确认本人已有真实通过 tool-info 的521学习根，明确使用另一条从未存在的新路径：

    FLOW="$HOME/BindCurrentFlow-New"
    ./bindlang setup --version current-flow --directory "$FLOW" --base-learning "$CURRENT"
    (set -C; ./bindlang context --repo "$REPO" --learning "$FLOW" > "$HOME/flow-tools-new.json")
    ./bindlang --context "$HOME/flow-tools-new.json" tool-info

此522路线只接受显式真实521前驱，不支持用任意 source-only 目录替代其完整原 descriptor/Core/库，也不会自动从V180升级。它实际调用原公开522投影和独立七文件 WAL Studio 投影，保存真实成功输出，再次执行原完整验源；固定锚243b4ef…、522源码、真实前驱回执、两个公开库、97构建输入和实际本机 attestation 均受验证。任何不吻合都拒绝，不改业务权限。新 tool-info 的 source_local_studio 指向独立已验证资源，而不混入522源码树。

## 写新程序和看图

使用 [图优先短教程](../bind-current-wrapper/README.zh-CN.md) 的 plan/start/graph/run 流程，把 WRAPPER 设为根目录 `bindlang`，LEARN 设置为明确选择的实际学习根。图接受之前先核对独立规则，接受之后主体就是图而不是草案文本。

    ./bindlang --context /actual/project-context.json graph affected --definition-id ACTUAL_DEF_ID

实际能力仍由同一个原图查询和原 CLI 判定：旧 V180不支持 affected，直接返回 E_SCOPE，不切工具。522新增有界流程/WAL只读能力也受原安全范围限制。使用 tool-info 的真实 bind_executable、source_local_studio 路径按 [合并源码流程说明](../bind-current-flow-merge/README.zh-CN.md) 操作；非相邻提案仍仅只读，不能从候选偷换原审批。无需手动执行版本投影器，也无新的语言 profile。独立业务目标、原静态检查、完整 Gate、当前 Pin/CAS 不变。

新522上下文明确拒绝选择其前驱521/V180学习根内的旧项目。外部目录的项目仍需本人用原 context、真实 locator、真实当前 Pin 选择适配工具；原 CLI 验证身份，不宣称能辨识所有外部旧项目的工具历史。升级工具是新根、新 context；尚不提供自动图迁移。不要转写旧 Pin/locator、复用旧 review/token、或混用两个学习 descriptor。

## 在同一入口观察独立流程、探索分支

从已经接受的程序图取得真实 locator 和当前 Pin，使用原有 project context；不需要新 profile，也不要把导出的文本文件当权威。下面 OUTPUT 必须为新的不存在目录。

    ./bindlang --context "$CTX" flow catalog --output "$OUT/catalog"
    ./bindlang --context "$CTX" branch catalog --output "$OUT/branch-catalog"

目录只列出实际稳定身份及当前静态模型，不执行程序，也不推导业务目标。依据真实目录和本人独立业务规则编写原请求。原 schema 和完整的合成示例见 [流程目标](../bind-v180-source-local-flow-reference/README.zh-CN.md)、[分支探索](../bind-v176-source-local-branch/README.zh-CN.md)、[有界非相邻提案](../bind-current-flow-merge/README.zh-CN.md)。不要根据观察到的结果倒写业务预期。

    ./bindlang --context "$CTX" flow observe --request-file "$FLOW_REQ" --request-sha256 "$FLOW_SHA" --output "$OUT/flow"
    ./bindlang --context "$CTX" branch observe --request-file "$BRANCH_REQ" --output "$OUT/observed"
    ./bindlang --context "$CTX" branch search --request-file "$BRANCH_REQ" --output "$OUT/search"

FLOW_REQ 和 BRANCH_REQ 分别是原工具接受的具体独立请求；FLOW_SHA 是你核读该文件后实际计算的 SHA256。branch observe 使用原搜索次数0，search 只探索一次（原搜索次数1），不自动产生或批准业务真值，不会将见证写入业务规则或 Store。FLOW/branch可选明确 trace-limit（原 flow 1..16384、branch 1..640）；证据不完整会由原工具标为 UNKNOWN。

若独立流程结果有真实次序冲突且明确需要有限只读候选：

    ./bindlang --context "$CTX" flow propose --request-file "$FLOW_REQ" --request-sha256 "$FLOW_SHA" --output "$OUT/preview"

它只转发原 --propose-order。旧 legacy 工具没有此原参数，明确拒绝；current仅有原有界相邻能力，current-flow 可用原有界非相邻提案。具体作用域、完整原 Gate、稳定身份及其他拒绝均由当前真实 CLI 决定。正常已提交非空 WAL 的只读 flow observe 依原版本及严格条件执行；不允许借此做新的提案或提交。根入口不提供 flow-commit、review、next-pin、任意额外 flags，也不会迁图或自动接受目标。旧 Pin、未知作用域或错误请求摘要原样拒绝。

实际既有合成图复验：521分支目录、零次搜索观察及一次见证探索的真实源码/独立IR结果与原CLI逐项一致。新见证输入 qty=2、tier=1、zone=1、coupon=true 实际得到204，但没有独立业务预期，仍为 UNKNOWN_MISSING_INDEPENDENT_REFERENCE / REQUIRED_NOT_APPROVED。522非相邻流程冲突得唯一 detached 只读提案（原完整Gate实际通过、并未提交）；真实正常40帧非空WAL的r2观察 MATCH，原真实记录一致。旧Pin和非空WAL提案实际 E_STALE、错误摘要 E_PIN。原数据库、WAL、SHM、Pin及独立规则字节保持不变；没有业务批准、写入规则或证明全输入正确。

## 找库、为新草案准备精确库锁

同一入口的 `libraries find` 与 `libraries prepare` 按已经实际核验的工具根选择固定公开候选名单：

    ./bindlang --context "$HOME/flow-tools-new.json" libraries find Bind.Time.Duration@1

legacy 保留原六候选及原工具行为；current 和 current-flow 使用17候选的同一份精确公开名单。十一个可选坐标（Literal、Path、Duration、Offset、UTC、JSON.Schema、JSON.Validate、JSON.Pointer@2、JSON.MergePatch@2、Decimal.Fixed@3、Std.Pure.Values@1）只有明确 `--require-coordinate` 才加入候选，真实依赖仍由原 planner 决定。用新草案的 `--text-source`（或 current/current-flow 的 `--module-manifest`）、独立 `--rules-text`、每个明确坐标和不存在的新 `--output` 路径执行 prepare。具体例子见 [实用库说明](../bind-public-library-current-stage-research/FOUNDATIONS.zh-CN.md) 和 [JSON 校验说明](../bind-public-library-current-stage-research/JSON-VALIDATION.zh-CN.md)。原11与13候选名单及其锁仍保留，可按原教程明确选择；不默认引入新增库。新增的四个纯依赖版本使用[完整 invoice 例子](../bind-pure-value-dependency-research/README.zh-CN.md)，必须明确选择六个实际坐标 Bind.JSON.Schema@1、Bind.JSON.Validate@1、Bind.JSON.Pointer@2、Bind.JSON.MergePatch@2、Bind.Decimal.Fixed@3、Bind.Std.Pure.Values@1，交原 planner 发现并核验依赖。旧 Pointer@1、MergePatch@1、Decimal.Fixed@1/@2 及 mixed Std@9 不自动加入，也不改旧库或旧锁。不执行返回命令、不自动批准业务、不安装库、不创建 Store。

实际测试 legacy 原六候选查找结果与原路径字节不变；521/522 各17候选查找及完整18规则 invoice 六库双 plan，实际精确锁与公开例子原锁一致、两工具 source/policy/checked IR 一致、六库原始字节匹配。没有审批、Store 或执行。新17名单明确选择旧 Duration@1 的双计划锁与旧11名单逐字节相同；真实原 JSON 两库/原13名单精确锁仍可经统一 plan 明确使用，source/checked IR 同原结果。缺 Pure 的 Decimal@3 真实 E_LIBRARY_LOCK，未知坐标/旧 mixed Std9 拒绝，已有输出拒绝不覆盖。原库更完整 API、真实 Gate/已保存图与独立IR证据见各自说明；不是完整标准库生态或跨版本任意兼容证明。

## 实际验证范围

- 新独立522源码学习根从真实既有521学习环境投影。522项源码8,050,977字节，aggregate `be34f2f07e225e22a5bac4aca766687506801201baeb949d7c54433092aa2ec3`，真实公开原投影输出及七项专用 Studio 资源核验，原Core复用。setup 与实际 context/tool-info 输出一致。
- 原有V180、原有521真实项目继续按原 context check/run（23×19=437、示例9→44）；旧 V180 affected 原 E_SCOPE。新522合成三模块原3 Gate、9→44、四稳定调用与原 refs 一致；错误2→3被原 E_VALIDATOR 拒绝，未写新 Pin。未知/混合描述符、未知版本、重复 setup、缺少或错误前驱、选前驱根内旧图均拒绝。已有原完整源版/Core及原权威文件保持。
- 从本次实际新投影的 Studio 路径测试本机HTTP：三个静态资源字节一致、真实定义查询、无令牌403和只读会话审查拒绝；SIGINT正常退出。未重新跑本次非空WAL完整流程或浏览器渲染；原公开[该源版独立验证](../bind-current-flow-merge/README.zh-CN.md)保留其具体证据范围。
- 新/旧版本的真实能力边界见对应源版原独立验证说明；源码工具不是正式安装、广泛跨平台支持、全输入正确证明或成熟语言主张。

## 用可读业务意图一键观察

已有当前521实际学习根和完整项目 context（含明确 locator/current Pin）时，不用手写流程参考 JSON，不用手动串联多个命令。写 [可读独立目标](../bind-intent-text/README.zh-CN.md)，再使用同一 context 的只读观察入口：

    PYTHONDONTWRITEBYTECODE=1 python3 -B v24/bind-intent-text/goal.py observe --context "$CTX" --intent "$INTENT" --output "$OUT"

它调用相同根 bindlang 的真实 tool-info、flow catalog、flow observe，与既有独立意图解析和稳定 ID 参考绑定组合。输出 MATCH / CONFLICT / UNKNOWN 或 REFUSED；CONFLICT 与 UNKNOWN 是实际观察结果而非批准。搜索意图需要一次性明确的已有实际模型证据 context，见 [统一业务意图入口](../bind-intent-text/README-GOAL.zh-CN.md)。旧工具、其他未验证工具集、非空 WAL、过期 Pin 或错误指纹拒绝，不自动切版本、不修改规则、没有 approve 或 commit 入口。

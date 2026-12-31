# Bind

**Bind 是一门让人用可读文本编程、让 AI 按稳定对象图修改程序，并用独立业务规则核对修改的语言。**

Bind is an object-graph programming language for readable human code and stable, verifiable AI-assisted edits.

[中文入门](v24/START-HERE.zh-CN.md) · [English quickstart](#english-quickstart) · [源码学习预览](v24/bind-source-local-bootstrap-draft/README.zh-CN.md) · [AI 工具路线](CAPABILITY-ROUTES.json) · [十四项目标与证据](v24/docs/GOAL-MAP-V153.zh-CN.md)

**V153 当前有限实测工具链（独立最终导航通过）：** [导览声明修正与代表性复验](v24/bind-v153-unified-toolchain/README.zh-CN.md)。修正四字段归组，不改解析器、上限或底层；目录105、1纯根检查、Gate1/保存后1次普通运行；O2两路径共4对象、2拒绝、3项旧控制、2新链接及4574原生结果，五项最终只读导航与14项本次事实均独立核验。匹配收据、13615实物文件核验通过；原 V152 导览 HOLD 与首次收据权限拒绝历史保留。V153 更新包、辅助脚本与说明已私下交付（尚未验证全新目录实际应用），V151 为已交付历史版本，无公开机器包或全语言成熟/性能声明。[十四项目标](v24/docs/GOAL-MAP-V153.zh-CN.md)。

**独立普通库源码研究（未进入当前安装目录）：** [MapPatch 批量值修改](v24/bind-map-patch-library-research/README.zh-CN.md)，4 个具体类型根、38 例 source/独立 IR、另新合成 Gate7 与7次保存后运行实际独立核验；无生产授权或外部事务保证。


**近期独立源码研究（非安装版本）：** [固定 U32 记录 LLVM O2](v24/bind-fixed-u32-record-llvm-research/README.zh-CN.md) 在一个有界图上实际核验 1,446 条原生结果；[MapPatch 普通目录接线预览](v24/bind-map-patch-catalog-overlay-research/README.zh-CN.md) 已独立物化源码，106 项仍待新安装实测，当前目录仍为 105。

**V152 历史有限实际执行源码预览（导航 HOLD）：** [IPv6 与 signed i64 LLVM](v24/bind-v152-unified-toolchain/README.zh-CN.md)；105目录、IPv6六入口原检查、合成 Gate8 与8次普通运行；signed20个对象、6拒绝、分开3项旧编译，10个真实新链接、22870条原生结果（安装与本机各11435）均核验。底层实际收据和13050实物文件通过，指南事实声明28>24导致实际投影 HOLD，native/start 未执行。当时稳定导航为已私下交付 V151；[原十四目标新增证据](v24/docs/GOAL-MAP-V152.zh-CN.md)。无 V152 私下交付、公开机器包或性能优势宣称。

**V151 历史实测源码（独立实际核验，已私下交付的历史版本）：** [有限直接因果候选](v24/bind-v151-unified-toolchain/README.zh-CN.md)。8例当前 source/IR 对照，6冲突2匹配，当前8/24关系解析匹配，其余16 UNKNOWN；唯一分离候选通过原 Gate8 和8例24/24关系，三项实际保守控制 UNKNOWN。候选未经接受，无新 Pin 或 CAS。最终收据、12476个实物文件、三项实际只读导航独立核验通过。V150 已私下交付，V151 已私下交付，无公开机器包。

**V150 历史独立实测源码：** [IPv4、直接因果诊断与普通文本指南](v24/bind-v150-unified-toolchain/README.zh-CN.md)。实际目录104项；纯值 IPv4 三个选定入口检查、原 Gate8 和8次普通保存后运行；直接因果8个独立目标案例 source/IR 对照，六冲突两匹配，8/24关系解析为匹配，其余 UNKNOWN；实际修复请求 UNKNOWN，无候选、Gate 或提交；普通和精确 GCC12.2 本机分别一个4案例无目录/锁未批准草案，31条指南路线、3项帮助及明确拒绝。 最终匹配收据、11918 个实物文件及五项实际只读导航独立核验；V150 已私下交付，无公开机器安装包。

**V149 历史独立实测源码：** [普通无目录冷启动修复、固定时长库及五函数 LLVM](v24/bind-v149-unified-toolchain/README.zh-CN.md)。实际103库、三个冷启动 Gate3/4/4、五档10个对象和188350新原生结果；独立核验最终收据、11352 个实物文件及十项实际导航均通过。V149 此后已通过实际私有增量交付，没有公开机器安装包。

**历史 V148 源码：** [JSON Patch + Validate](v24/bind-v148-json-patch-catalog/README.zh-CN.md)（历史实物独立核验，102库、Gate8及8次普通运行）；另 [有界可变 C 字节 SDK](v24/bindc-mutable-bytes-workflow-research/README.zh-CN.md) 是独立研究，并非已安装任意 FFI。已有 V147 独立可用，V148 私有交付另行处理。

## 一个真正验证过的小例子

程序和独立规则分开写。下例在 V144 的实际新手工程中验证过（不是再次在 V147 从零运行）：

```python
# main.bind
def main(a: i64, b: i64) -> i64:
    if a < 0:
        return b
    return a + b
```

```python
# rules.bind
case("negative", a=-2, b=5, expected=5)
case("zero", a=0, b=5, expected=5)
case("one", a=1, b=5, expected=6)
```

修改程序前先明确正确答案；原独立规则门禁（Gate）检查实际结果。使用已接受工程的新版本票据继续编辑，而不是偷偷覆盖原图。[实际教程及条件](v24/bind-v144-docs/第一次写Bind程序.zh-CN.md)。这不是声称任意业务意图都能自动证明。

## 3 步开始

1. **先选入口。** 已有精确核验的 V146、V147、V148、V149、V150、V151 或已实际取得并核验 V153 Linux x86-64 工具包，请直接看[第一次写程序](v24/START-HERE.zh-CN.md)。只在 GitHub 下载源码时，当前没有可下载的完整可执行 Release；不要把 ZIP 或增量更新器当安装包。
2. **准备程序和规则。** 使用实际工具包的 `project plan --text-source main.bind --rules-text rules.bind --review review.json` 预览。独立规则审查时确认实际输出，才执行原 `start_command`，无需手写程序/规则/锁 JSON 或计算审核 SHA。
3. **运行并核对。** 用实际接受的 `pin.json` 和可读输入 `args(a=1, b=5)` 调用 `project run --pin pin.json --args-text input.bind`，上例预期 `core.value=6`。详见[入门完整操作](v24/START-HERE.zh-CN.md)；源码预览不是这一已安装路线的替代品。

### 只有公开源码？先验证修正版源文件

[源码学习预览](v24/bind-source-local-bootstrap-draft/README.zh-CN.md) 提供无需私有安装物的精确源码投影入口。以下是可尝试的普通完整 Git 克隆路线（Linux、Python 3.11+、Git；选新的不存在目录）。

```sh
git clone https://github.com/AYwlilwYA/Bind.git bind-public
cd bind-public/v24/bind-source-local-bootstrap-draft
printf '%s  %s\n' \
  90377c487126c86c3defff1525c6d4efc125b27f44d81d2b2d59584f9ddfe000 bootstrap_bind.py \
  6f6d0693249c8e24951baf4c5a862905098c9504d1ff884354820b09b54a96ec BOOTSTRAP-SOURCES.json | sha256sum -c -
cd ../../..
python3 -I -S -B bind-public/v24/bind-source-local-bootstrap-draft/bootstrap_bind.py \
  --checkout bind-public --directory bind-source-preview --materialize-only
```

原567项离线源码投影与六项拒绝已实测。修正版补齐三个原公开依赖，已有精确公开 Git 对象库实际投影570文件（97原核心源），真实 GCC14.2 原本机编译、3组 source/IR 兼容探针、明确接受两条独立样例规则后实际 Hello, Bind!；另一个两库合成工程 Gate3 创建与同 Store r2编辑、6次运行及过期 Pin 拒绝。上面只验证投影；继续本机编译按修正版教程，勿使用旧 f0aa 脚本。尚未在全新 GitHub 克隆上实测，不是正式安装。

## 已验证到什么程度？

| 范围 | 当前真实证据 / 还不能承诺 |
|---|---|
| 普通工程 | 历史 V147 真实普通 CSV 目录101项、新合成工程 Gate5 与一次实际运行；真实浏览器5项成功动作及一次旧复制拒绝，明确观察一例5/5关系 MATCH；本机 G++12.2 证明后的10个LLVM对象/12120条原生结果与36次 source/IR 执行。 [历史有限范围](v24/bind-v147-unified-toolchain/README.zh-CN.md) |
| 当前 V153 实测 | 导览声明修正；105目录/1检查/Gate1/1保存运行，O2两路径4574原生结果及五项最终导航通过；更新包已私下交付，尚未验证全新目录实际应用，无公开机器包。 [范围](v24/bind-v153-unified-toolchain/README.zh-CN.md) |
| 历史 V151 实测 | 8例当前 source/IR、6冲突2匹配，8/24当前关系匹配；唯一分离候选实际 Gate8 和24/24关系匹配，3项 UNKNOWN 无候选；无自动接受。最终收据及3项只读导航独立核验。 [范围](v24/bind-v151-unified-toolchain/README.zh-CN.md) |
| 历史 V150 实测 | 实际目录104项；纯值 IPv4 三个选定入口检查、原 Gate8 和8次普通保存后运行；直接因果8个独立目标案例 source/IR 对照，六冲突两匹配，8/24关系解析为匹配，其余 UNKNOWN；实际修复请求 UNKNOWN，无候选、Gate 或提交；普通和精确 GCC12.2 本机分别一个4案例无目录/锁未批准草案，31条指南路线、3项帮助及明确拒绝。 最终收据及五项导航独立核验，此后已私下交付。 [范围](v24/bind-v150-unified-toolchain/README.zh-CN.md) |
| 历史 V149 实测 | 普通无目录冷启动、固定时长预览、显式闭合标量多函数 LLVM；正式收据及十项导航独立核验通过；其后实际私有交付。 [范围](v24/bind-v149-unified-toolchain/README.zh-CN.md) |
| 工具物料（历史） | V148 精确 Linux x86-64 10786文件独立核验；102库、原 Gate8 及8次普通 source run，公开只提供源码增量；V148 尚未私下交付。 [当前范围](v24/bind-v148-json-patch-catalog/README.zh-CN.md) |
| 工具物料（历史） | V147 精确 Linux x86-64 实物10226文件已独立核验；公开仅当前源码增量，V147 已私下交付并独立可用；已有 V146 9,668文件与约7.15MB历史独立增量仍可使用。无公开完整可执行 ZIP。 [历史 V146 更新](v24/bind-v146-scoped-checkpoint/README.zh-CN.md) |
| 实验边界 | 仍非成熟通用跨平台语言；C 窄域、完整生态、任意编辑、真实业务推断等研究证据与正式安装分开。 [目标进展](v24/docs/GOAL-MAP-V153.zh-CN.md) · [当前工具范围](CURRENT-TOOLS.md) |

独立可读 C 库例子：[bindc 报价 SDK 工作流](v24/bindc-static-library-workflow-research/README.zh-CN.md)（真实44次和5项拒绝，明确构建及 grant；不是 V147 安装内任意 FFI）。

## English quickstart

- If you already have the verified V146, V147, V148, V149, V150 or an independently verified V151 or a genuinely obtained and verified V153 Linux x86-64 kit, follow the [first-program guide](v24/START-HERE.zh-CN.md). Write a readable program and independent rules, review the plan, then explicitly accept the rules and run the accepted version. The small program above was actually tested with V144.
- If you only have the public repository, the [source bootstrap preview](v24/bind-source-local-bootstrap-draft/README.zh-CN.md) and the commands above verify and project exact public sources. The corrected bootstrap built the original local core with GCC 14.2 and ran an explicitly approved synthetic Hello example and a separate two-library edit on an existing exact public Git object cache. A completely fresh GitHub clone remains unverified. There is no downloadable full executable release on GitHub; private distribution is separate.
- Bind 0.1 remains unchanged. V153 is the current independently verified bounded toolkit: four guide declaration fields were relocated without changing the parser or limit; a current representative IPv6 workflow and two signed i64 O2 routes passed, with 4,574 native result records. The final scoped receipt, 13,615 physical files, five actual read-only navigation checks and 14 typed facts were independently verified. V151 is a historically privately delivered toolkit: eight selected source/IR case pairs, one verified detached candidate passing original Gate8, and three UNKNOWN controls; no candidate acceptance, new Pin, or CAS. V152 remains a historical independently verified bounded execution source preview whose final guide fact projection failed. The V153 update archive, helper and instructions have been privately delivered; a fresh application has not been verified. No public executable package or claim of general language maturity. See [evidence and limits](v24/docs/GOAL-MAP-V153.zh-CN.md) and [tool routes](CURRENT-TOOLS.md).

License: [MIT + NO CLAUDE (MITNC-1.0)](LICENSE), not an OSI-approved open-source license.

以下旧版发布与研究记录保留原文，文中“当前”指当时版本，不是 V148 当前实物。

<details>
<summary>详细历史、各版本证据与研究范围 / Detailed historical evidence and research</summary>

# Bind

**面向 AI 和人的对象图语言。统一冻结标准 Bind 0.1；基础 CLI 源码 V122，历史 Linux x86-64 实物范围 V145（独立实物及实际目标修复已核验；V144→V145 约6.8 MB增量已从精确 V144 在独立新目录实际安装并核验，用户交付另行处理；仓库仅发布源码与更新器）。**

**第一次接触 Bind？先读 [从零运行并写第一个程序](v24/START-HERE.zh-CN.md)。** 已有 V145 工具包就直接练习；只有 GitHub 源码时请先看安装范围说明（当前没有公开可直接下载的 V145 完整工具包）。

[原十四项目标当前进展图](v24/docs/GOAL-MAP-V145.zh-CN.md) · [今天该用哪个工具？](CURRENT-TOOLS.md) · [AI 能力路线](CAPABILITY-ROUTES.json) · [V130 独立物理工具链验收](v24/docs/V130-PHYSICAL-CHECKPOINT.zh-CN.md) · [V132 规则审阅与独立增量更新](v24/bind-v132-epoch-rule-review/README.zh-CN.md)


[普通值任务研究源码：一次审核后执行新文件与纯值](v24/bind-ordinary-value-job-research/README.zh-CN.md)（同一 Bind 0.1；独立研究源码，未注册为安装 CLI；单文件+标量和零文件 Record/Bool 各6组新合成输入均实际独立复核，原规则和安装不变）。

程序本体是带稳定身份的对象图；可读文本是创建草案或当前图的投影。类型正确不代表独立业务正确。原独立 Gate、版本及事务必须通过，不能自动修改批准。

独立源码增量：[V131 原仓库真实 C UTF-8／小端读取及闭合跨函数导入](v24/bind-v131-fixed-repo-readonly-codec/README.zh-CN.md)；实际四路1509例一致，固定来源与依赖，不是任意 C 转换或已包含于 V130 的工具。

[V133 复合键表格对齐库与真实库存对账示例](v24/bind-v133-stdlib-table-alignment/README.zh-CN.md)：普通 Bind 源包，96→128 行实际对齐与数量变化，41项 source/独立IR 一致，原独立 Gate8通过；已纳入 V134 当前真实普通库目录。原98项原样保留，现99项；[V134 查找、规划和运行](v24/bind-v134-table-alignment-library-catalog/README.zh-CN.md) · [独立增量更新源码及说明](v24/bind-v134-table-alignment-library-catalog/CHECKPOINT-V132-V134.zh-CN.md)。

[V135 真实 C 结构化状态转换](v24/bind-v135-fixed-structured-state/README.zh-CN.md)：固定真实参数解析函数的127例，原C、独立模型、Bind VM、独立IR完整状态一致（含96个部分写入失败）；可由新鲜精确 GCC14 依赖子集重新生成同一图及IR。不是任意 C、原生 ABI、SQLite 或 Linux 完整移植，独立源码附加工具未纳入 V134 普通工具包。

[V137 已检查结构化图派生普通 C](v24/bind-v137-derived-c-value-target/README.zh-CN.md)：由 V135 的真实3函数图直接生成 C 标签及静态类型值、无 opcode 分派器；GCC14/UBSan 实际127完整状态匹配，6个负控，输出失败真实返回71。仅精确已检查图、有限容量与闭合调用，非任意 C 反向重新导入、原生 ABI 或全部语言互转。独立源码 addon，未并入当前 V136 物理工具。

[V138 有限目标驱动自动诊断修复](v24/bind-v138-diagnostic-path-synthesis/README.zh-CN.md)：真实118定义母编译器新独立研究图自动定位并生成四类候选，独立目标选出唯一方案；实际另行明确授权原 Gate2/CAS 接受，5目标复验、原19794身份保留+5。不是自动提交、任意纠错或已纳入 V136 安装。

[V139 真 C 修改后重新导入 Bind](v24/bind-v139-aggregate-c-roundtrip/README.zh-CN.md)：通过官方 GCC14 AST/SSA、libclang19 重新生成新图（不用旧图或 map），原/改各77真实 C、VM、独立IR完整值一致，21项实际行为变化吻合。受限按值列表与记录、有界无环结构；不是完整 C/原始 ABI/任意 Linux 内核。

[V140 带真实自然循环的 C 编辑回转](v24/bind-v140-aggregate-loop-c-roundtrip/README.zh-CN.md)：官方 GCC14/Clang19 从 C 再导入真实循环，scalar phi 与循环携带列表值由实际编译元数据证明，原/改各149例完整值及错误匹配、40项真实行为变化。仍限该单自然循环值语义形状，非任意 C/原始ABI/完整 Linux。

[V142 真实图形工作台入门与复制粘贴](v24/bind-v142-real-browser-graph-clipboard/README-GUI.zh-CN.md)：在原独立源码投影和当前真实 V142 工具链中，均以真实 Chromium 沙箱与 CSP 实际 Ctrl+C/V、端口绑定、复核/确认原 Gate4 得到 r2，再显式删除经 Gate4 得 r3 恢复原源码；旧22身份完好、新4退休，20次真实页面请求无错误。非通用 Ctrl+Z 或任意系统剪贴板。

[闭合两函数 C 聚合循环双向研究](v24/bind-c-closed-aggregate-call-loop-research/README.zh-CN.md)：真实 GCC14/Clang19 从改动后的 C 重新导入新图，两个直接调用完整按值聚合结果传递；原/改各123组 C、UBSan C、VM、独立IR值/错误完全一致，39组实际行为变化，五个实际编译负例拒绝。公开包装未重新运行；非任意 C/原生ABI/Linux，不假定已纳入 V142 当前安装。

[真实 C 五函数参数帧验证 → Bind](v24/bind-c-statement-args-five-function-research/README.zh-CN.md)：独立合成165例原 C、UBSan C、Bind VM、独立 checked IR 全状态一致，包含75个部分写入失败；另5项域外输入正确拒绝。五个原函数及共享 callee、受限只读 span 和完整记录返回，非任意C/原始ABI/SQLite执行/反向或原生编译。独立研究附加源码，非普通 V144 安装项；可移植包装源码尚未实际重放。

[中型库存/订单应用与普通锁定规则演进](v24/bind-locked-inventory-epoch-research/README.zh-CN.md)：6模块12定义、真实96→128库存与128订单；独立研究原 Gate18 三代 r1→r2→r3（54项完整值），5304稳定节点、锁、历史及旧批准保留，源/独立IR一致。不会自动批准真实需求、写实际库存或迁移旧工程；旧独立源码研究已在 V143 当时精确工具链完成新的独立三代实际验证，适用明确的普通锁定纯值单常量范围。

## 当前 V145：自动目标对齐与有限引用修复

[V144→V145 实际更新器与说明](v24/bind-v145-scoped-checkpoint/README.zh-CN.md) · [普通项目目标导航与有限引用修复](v24/bind-v145-docs/README.zh-CN.md)：原当前普通 LOCKED_DIRECT 新独立项目 Gate18，实际同值错误 producer 的隔离草案被拒；六合法候选强目标54组 source/独立IR 观察，唯一匹配经原完整 Gate18，结果恢复当前接受源码，只给放弃坏草案建议、不产生新 Pin/CAS。弱目标18组实际观察中三个匹配，UNKNOWN、无建议、不再执行完整 Gate。当前两次 catalogue/两次 analyze、8个实际拒绝；另一独立新 GraphMove Gate3 仅建项目，目录可查看，未批准的分析 UNKNOWN/0例，不称自动错引用修复。当前真实 goal guide 只投影12项证据。旧 V144 新手、本机、GUI 等历史依旧可用，不重新计为本次运行。

[独立 C 五函数参数帧研究](v24/bind-c-statement-args-five-function-research/README.zh-CN.md)：真实 GCC14/Clang19 原 compiler 形状，165个 C、UBSan C、VM、独立IR四路完整状态一致（75个失败含部分写入）；公开 portable 包装未重跑，反向生成 liveness 仅静态研究，未执行。非任意 C 指针、ABI、SQLite 或 Linux，未并入当前 V145。

[独立五函数直接 C 值目标](v24/bind-c-statement-args-direct-value-research/README.zh-CN.md)：原/改各165输入在生成 C 正常与 UBSan 两模式实际共660次，独立完整状态一致，两个编辑边界输入发生预期变化、其余163不变。已核验有界同类型储存复用；此阶段没有重新导入 C 到 Bind、没有 VM/IR 新运行或新原生/ABI/完整 Linux 声明，公开 portable 全矩阵未重跑，未纳入 V145 当前工具包。

## 从零开始，不手写程序 JSON

**[V144 历史实测：第一次写 Bind 程序](v24/bind-v144-docs/第一次写Bind程序.zh-CN.md)**：从空目录独立写代码、规则、可读输入，原 Gate3 创建及同 Store Gate3 中性编辑，真实新 Pin，6组源码/独立IR和旧 JSON/可读输入完整原回执一致。新增显式锁多文件；真实手写6模块12应用定义、5个库、原 Gate18及18组源码/独立IR，局部预览错误业务拒绝；只读规则差异6变12留，未批准新时期。普通单文件值读取简写与显式 get 原 source/IR 一致，实际 Gate3。两本机双库和真实浏览器再次独立验证。旧 V143 三时期54项历史不算本次新执行。详见[V144 历史实测范围](v24/bind-v144-docs/README.zh-CN.md) · [V143→V144 实际更新器与说明](v24/bind-v144-scoped-checkpoint/README.zh-CN.md)。

**[V143 历史实测：从文字直接定义类型化 match、独立业务规则演进](v24/bind-v143-docs/START-HERE-V143.zh-CN.md)**：普通已安装与 GCC12.2 本机源码两个自动依赖工程均真实 Gate6 创建与编辑（共24原规则案例、24组实际源/独立IR，1461稳定身份各保留），独立中型库存订单工程真实三代 Gate18/CAS、5304节点和原历史保留。同时在同一工具链复验两本机自动双库和真实浏览器图形 Gate4 小提交及逆向。原标准不变；这是有限实际范围，不代表任意 match、业务规则或完整生态。[V143 历史验收范围](v24/docs/V143-PHYSICAL-CHECKPOINT.zh-CN.md) · [V142→V143 实际更新器与说明](v24/bind-v143-scoped-checkpoint/README.zh-CN.md)。

**[V142 本机源码与普通开发的统一入口](v24/bind-v142-docs/START-HERE-V142.zh-CN.md)**：两个真实 GCC12.2 本机源码双库工程，从空目录写短文本及独立规则，省去库目录、lock 和程序 JSON；每个原 Gate6 创建及同 Store Gate6 编辑，分别保留1458与580稳定节点，24次可读运行、24组独立 source/IR、10项实际拒绝核对。规则文件实际在 policy 输出后替换时 E_STALE，未接受新头或 Pin。不是任意源码预览自动目录、用户整机 ABI 或旧项目迁移。[当前确切验收范围](v24/docs/V142-PHYSICAL-CHECKPOINT.zh-CN.md) · [V136→V142 真实更新源码及说明](v24/bind-v142-scoped-checkpoint/README.zh-CN.md)。

**[V136 从短文本开始的真实双库工程](v24/bind-public-cli-release-v136-next/RELEASE-V136.md)**：写出精确 `use(...)` 与独立可读规则，普通 `project plan --text-source ... --rules-text ... --review ...` 自动生成准确依赖锁与库准备阶段，不再手工建库目录或传锁文件。原审阅 token、原 Gate6、原 Pin 字段保持；同 Store 编辑真实第二次 Gate6，580身份保留，26个实际拒绝对照。[V134→V136 独立约6 MB更新源码及说明](v24/bind-v136-scoped-checkpoint/README.zh-CN.md)。

[文本双库入门](v24/bind-v150-text-bootstrap/START.zh-CN.md) · [零基础](v24/bind-v120-docs/START-HERE-V120.zh-CN.md)。

既有版本已实测从独立文本及可读规则建立本地三函数与真实 Interval+Ordered 两库工程，原完整独立 Gate3各过；原规则审阅产生可复制接受令牌及命令，不需要手算SHA或选择内部profile。简洁库签名类型引用生成同一规范图、IR和锁。原始 node-edit 工程不用删库重建；普通 default/graph/两库项目文本编辑目前明确单一同型字面值，复用原节点与签名接口并保持同一 Store。成功回执明确 base_program / head_program，保留旧 program/new_program；旧 Pin 停止执行时正确拒绝。原查询字节预算不被附加字段偷偷突破。

## 源码环境与帮助

bind --help 的独立实际对照由25744字符降为535字符；完整旧帮助可用 bind --help-full，原直接子命令及分组导航保留。源码预览无安装清单时，bind project guide 提供实际命令帮助，不谎称安装/运行；损坏清单严格拒绝。

[源码本地构建与普通多库开发](v24/bind-v115-source-local/README.md)：已实际从97份精确已审查公开源使用本机 GCC14.2 重新构建独立核心，真实 Binary + Varint 普通锁定项目原Gate3及同Store r2叶改原Gate3。[GCC12.2 真实本机源码构建及双库完整流程](v24/bind-v115-source-local/GCC12-SOURCE-LOCAL.zh-CN.md) 已实际验证：官方12.2.0 编译器在 Debian13.7 宿主，原97源构建、2次Gate6、1458身份与12组 source/IR 一致；非用户整个OS或原正式核心替换。当前源码本地入口仍采用独立显式引擎身份，不替换旧官方 Pin；新 [本地源码文本冷启动](v24/bind-v116-source-local-text/README.md) 实测真实两库程序直接从文本与独立规则建起，不写程序/规则/锁 JSON 或手算审核摘要。

[本版源码及实测范围](v24/docs/V122-SOURCE-PREVIEW.zh-CN.md) · [V130 十四项目标状态](v24/docs/GOAL-MAP-V130.zh-CN.md) · [V122 历史目标状态](v24/docs/GOAL-MAP-V122.zh-CN.md) · [原目标历史状态](v24/bind-v120-docs/GOAL-MAP-V120.zh-CN.md) · [原冻结标准](v24/bind-v120-docs/BIND-0.1-STANDARD.zh-CN.md) · [当前 CLI 源码增量](v24/bind-public-cli-release-v145-next/) · [V122 基础 CLI 源码](v24/bind-public-cli-release-v122-next/) · [精确源清单](v24/SOURCE-LOCK-V122.json)。

## 本地源码核心直接编辑文字

[查看、修改、预览、提交](v24/bind-v117-source-local-text-edit/README.md)：实际从原本地冷文本工程进入同一 Store，变更一个稳定节点，原 Gate3 通过 r2。同一原依赖锁、原规则及类型保持，成功新 Pin 和 head_program 一致。任意多结构文本仍未支持。

## 本地源码工程的桌面 IDE

[原生桌面附加入口及中文操作说明](v24/bind-v121-source-local-desktop/README.zh-CN.md)：与同一 V121 CLI 和冻结 Bind 0.1 配合，真实无界面控制器已完成双库工程读取、错误拒绝、正确 Gate/CAS 提交及实际运行。未验收 Tk 窗口绘制与点击；不覆盖原官方桌面入口。

## AI 编辑少看无关输出

[精简回执](v24/bind-v116-compact-receipt/README.md) 可将同一真实两库原回执投影从 213,080 → 2,262 字节、226,619 → 3,396 字节；另存原完整证据、准确新 Pin 与原执行门禁。输出字节数不是 Token。

## 同一业务规则版本内继续开发

[规则时期普通修改](v24/bind-v118-epoch-ordinary/README.md)：实际同一 Store 四个代码修订对应三个规则时期 [1,2,2,3]，普通编辑通过原 Gate，不伪造独立规则更新；实际迟到 Pin 冲突真实恢复。

本地源码文本编辑的[精简回执](v24/bind-v118-local-compact/README.md)已经真实验证，预览217,658→3,779 B，提交15,840→3,348 B，原完整证据仍可归档。

## 大工程维护与实际目标观察

[类型批量草案](v24/bind-v119-typed-structural-batch/README.md)：显式 v2 可只插入语句、只替换同型引用或混合组合。9个真实解释/独立IR结果匹配，15个错误拒绝，原 v1 不变；草案本身没有批准提交；本版可在原授权规则时期通过真实原 Gate/CAS 接受，见下文。

[嵌套目标核验](v24/bind-v119-nested-goal/README.md)：实际233定义工程从原192案例的186个有限预测自动选取6个代表实际执行，六组完整轨迹匹配；其他未观察事实明确 UNKNOWN。

## 多节点语义修改实际原子提交

[同一工程批量原子修改](v24/bind-v120-structural-epoch/README.md)已将 v2 类型草案接入原授权的规则时期和完整 Gate/CAS。真实同一 Store 四个版本、三个独立规则时期，稳定节点和历史保留；原错误业务、过期Pin/令牌、权限以及同字节文件身份变动实际拒绝。

## 真实大型工程两轮维护

[局部按值整数参数的批量编辑](v24/bind-v121-scalar-formal/README.md)：原冻结标准不变；解决真实 233 定义项目第二轮入口条件插入时的保守拒绝；必须由原程序及实际独立 IR 证明局部按值绑定。同一真实 233 定义工程已接受两轮 8＋9 个函数改动，独立 Gate192/224/256 通过，原历史及稳定身份保持。每轮 2,779 组实际外部源码/独立 IR 结果一致；完整门禁约 259/279 秒，仍需降低开销。

[已用 GCC 12.2 编出核心，怎样接入本地源码工作区](v24/bind-v121-gcc12-source-local/README.zh-CN.md)：按本地可信编译工具链重建核对既有产物；[真实 GCC12.2 后续实测](v24/bind-v115-source-local/GCC12-SOURCE-LOCAL.zh-CN.md) 已通过指定宿主、原构建和两库工程流程，非用户本机整个环境。

## 完整业务门禁批量验证

[新规则时期的批量执行和真实原子提交](v24/bind-v122-fresh-batch-epoch/README.zh-CN.md)：大型工程原 192 / 224 / 256 个独立规则只读重算，完整原门禁结果精确一致，verify 约快 4.4–5.0 倍。另一个独立小工程实际通过原 Gate3/4/5 与 CAS，错误规则和 CAS 前同字节文件身份替换真实拒绝。小工程批量反而较慢；不声称大型项目实际提交同样加速。本预览不含完整 V122 正式安装，仍需原精确安装核心和批量运行器。

## C 互操作源码附加入口（V123）

[双只读字节段与整数参数的直接 AMD64 编译](v24/bind-v123-readonly-span5/README.zh-CN.md)：真实 GCC SSA 导入与 Bind 原始图、VM、独立 IR、直接机器对象一致，105 组有效用例和 16 项错误边界实际通过。需要原精确已核验物理工具链，尚非任意指针、反向 C 转换或 Linux 全移植。旧四载体 ABI、Bind 0.1 和 V122 核心源码保持不变。

## 普通工程目标诊断（V124 源码附加入口）

[统一的目录、目标对齐与有限纠错](v24/bind-v124-ordinary-goal-diagnose/README.zh-CN.md)：真实普通工程的一例独立目标实际匹配；另一独立顺序案例中两个候选实际执行及原完整 Gate 核证，有充分证据返回唯一建议，弱证据保留 UNKNOWN。既有命令、原目标批准和 CAS 不变。未自动发布、未执行分支预测、未验证完整 V124 安装；须精确既有工具链及已 checkpoint 的独立 GoalStore，保留原版本。

## C 双向转换闭环源码附加入口（V125）

[从当前 Bind 图生成 C，再由 GCC 导回 Bind](v24/bind-v125-readonly-span-reverse/README.zh-CN.md)：对同一自编有限只读字节图及精确 33→35 修改，真实原版/改版总 210 组各路线结果一致，87/105 组独立预期变化吻合。已附精确未接受的自编复现数据。仍依赖原精确已核验 V116 工具链，尚非任意 C/图反向转换，不涉及原项目批准或 NodeID 迁移。

## 源码身份校验

```sh
python3 v24/verify-v122-source.py
```

[既有实际 V103 冷构建](v24/docs/CLOSED-FLOAT-SOURCE-STARTER-V103.zh-CN.md) 与 [V105 增量复现](v24/docs/NESTED-FLOAT-INCREMENTAL-SOURCE-STARTER-V105.zh-CN.md) 是历史实际范围，不是完整V122预装。公开仅自有源码、必要构建元数据与合成例，不含真实私人/第三方原代码及项目图、批准、数据库、Pin或实际二进制。

仍未达到全通用语言成熟度：任意文本结构变更、效果高阶混合、完整跨平台与现有生态、复杂目标求证、长期大型软件的同模型Token强基线尚未全部覆盖。原 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE) 保持，不是 OSI 认证开放源代码许可证。

## 有界无环 C 双向转换扩展（V126）

[自编含分支的程序与局部修改复现](v24/bind-v126-readonly-acyclic-reverse/README.zh-CN.md)：当前图逐路径证明后生成自然 C、重新导入；原/改各 105 例一致，90 项变化、15 项不变，越界变体被拒绝且未输出 C。适用两个只读字节段、单条件分支及严格边界内的图；不代表完整 C 兼容或新安装包。

## 普通目标诊断的实际分支覆盖（V127）

[原普通诊断入口的显式覆盖执行](v24/bind-v127-ordinary-goal-coverage/README.zh-CN.md)：不新增命令，默认只查看，明确选择才运行；真实8个旧批准输入覆盖37/48，选择一次新输入探索提升40/48，8项仍未知。新见证尚未批准，不能自动加入原 Gate。原接口、旧权威与 Bind 0.1 不变。

## 本地源码工程直接用可读运行参数（V128）

[可读输入操作说明](v24/bind-v128-source-local-readable-args/README.zh-CN.md)：同一个 `project source-local run` 增加 `--args-text`，输入如 `args(items=[], subtotal=0)`，不执行表达式，仍由原图确认参数名与类型。真实双库3组旧/新运行完全一致，21项异常拒绝通过。旧 JSON 接口不改；需要真实独立源码投影，非正式新安装。

## 本地源码工程有限结构编辑（V129）

[累计源码与明确编辑工具说明](v24/bind-v129-source-local-statement-authoring/README.zh-CN.md)：同一双库合成 Store 正确条件插入通过原完整 Gate/CAS，错误候选被拒，1458旧身份保留+7新身份，旧读取器核验三代。累计版实测保留 V128 可读参数与 JSON。仅限明确当前 Pin 的可信本地编辑工具选择及一个顶层条件返回；非新权限系统、完整任意结构编辑或正式安装。

## 普通已接受工程直接使用可读参数（V130）

[累计源码及普通 run 操作说明](v24/bind-v130-ordinary-readable-run/README.zh-CN.md)：原 V37 当前纯值锁定双库工程，顶层 `bind run --standard bind-0.1 --workspace WORK --pin PIN --args-text input.bind` 已实测。旧 JSON 回执逐字节一致，新输入实际同结果、IR、585步；三个拒绝控制正确。保留 V129 源码本地能力，普通 project run 委托尚未正式安装验收。

</details>

# 从完整程序输入定位局部图路径（有限见证）

目标：不改源图，找到真正能激活局部节点的根程序输入，并比较业务独立期望。只看局部函数表达式无法回答根程序是否会触发它；这条工具链使用原程序的实际 Source 和独立 checked IR 完整同步调用轨迹，不通过手算猜测。

范围：当前 source-local locked schema5 纯同步图；根返回 i64，根参数 i64、bool、text；选中的局部闭包纯标量、无递归和回边，本工具只处理根直接调用一次的局部单分支（可返回未激活）。显式有限根域最多 8 个笛卡尔积元组，局部域最多 256 个元组，根每个元组都要是当前已接受的独立数值 Gate 案例。支持独立声明根预期结果、局部输入、分支方向、直接被调用定义、局部返回值或禁止激活。默认只处理当前已接受的原独立 Gate 根输入；显式 test-only 可以观察未接受的新输入，但不会把这些输入变成规则或批准。工具不修改已有规则、不自动提交、不授予权限，不是全域求解器。

## 实例
`example/` 六个模块与 G06 的错误来源项目相同：采购报价先检查库存、账户及审计，锁定标准库解析数量，再选择价格来源。此处独立新工程数值规则八个：库存 -1/2、价格 3/6、实时要求 false/true，账户和审计有效、数量文本 "2"。库存不合格不得激活价格选择；实时应走 verified_price，非实时应走 cached_price。

1. 使用当前经验证的 source-local 运行环境，明确取得执行 CLI 的可信 SHA-256 和本地 Core 构建 attestation。将 `example/*.bind` 复制到新的项目外目录，使用真实库目录（含锁定 Bind.Std.Pure.Values@1）。先执行 `project source-local plan --module-manifest <modules.bind> --rules-text <rules.bind> --attestation <attestation> --attestation-sha256 <digest> --library-dir <library-dir> --review <new-review.json> --directory <new-project>`。
2. 阅读独立规则及实际 plan 输出；仅在明确接受这些新合成业务数值规则后，使用 plan 生成的 `start_command`（可信绝对 CLI 路径）。不能用该流程扩大原已接受工作区策略；这里使用独立新 Store。
3. 复用同一源图/checked-IR 的早期局部观察报告（见前一阶段 G07 schema5-observe.py，通过旧 G06 项目的原始独立流参考实际生成）。该报告必须具有同一源 SHA/IR SHA 和选中定义；传其经核验的原始文件 SHA，且本例独立声明的三个先前局部观察元组必须与它完全一致。先前报告是明确供应的观察参考，不是新的批准。
4. 从项目目录以外运行，所有路径都是可信绝对路径，目标目录必须不存在：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B root-witness.py \
  --bind /absolute/trusted/bind --bind-sha256 <verified-cli-sha256> \
  --locator /absolute/new-project/locator.json \
  --pin /absolute/new-project/pin.json \
  --goal /absolute/example/independent-root-intent.json \
  --prior-report /absolute/previous-observation.json \
  --prior-report-sha256 <verified-prior-raw-sha256> \
  --output /absolute/new-evidence
```

内部只调用原 `project source-local flow/query`：从原真实 checked catalog 找到调用与局部分支稳定节点（含 NodeID、路径、PC、指纹），按独立目标构建引用，逐案运行原 Source 和独立检查 IR。原工具验证完整同步调用生命周期与当前独立 Gate 结果；再次比较真实根参数、返回、完整轨迹、局部 activation 的参数、分支实际 successor、调用及返回。对未完整观察（例如 trace 截断）一律报告 UNKNOWN。若局部未出现但根生命周期完整，可以说这个特定根输入未激活该局部节点。

示例真实结果（独立新项目，原 G06 源及 checked IR 完全相同）：Gate 8/8 数值通过，实际 8 对 Source/IR 轨迹一致；四个库存拒绝不激活价格选择，四个授权根输入触发先前未知局部参数 (3,false)、(3,true)、(6,false)、(6,true)，四个均产生来源冲突（最终数值仍正确）。在这个明确且全部跑完的八元组根域，16 个局部元组中另外 12 个没有达到；不等于它们在任意根输入中永不可达。加上先前报告的三个已观察元组，还有九个局部元组未观察。将 trace-limit 改为 1，所有八案 UNKNOWN，不产生新见证或有限域不可达结论。将新目标交给旧 G06 工作区会拒绝，因为原独立 Gate 没这些根案例，不对旧图添加规则。非空 WAL 同样拒绝，不恢复、不 checkpoint、不放宽原有 effect 限制。

这不是预测任意 schema5 根路径或自动生成业务正确答案；原 schema1 求解器与这个有限真实根见证工具保持区别。后续扩展仍需更广类型、多次激活和控制流符号模型，同时保持原 authority 和 effect/WAL 保护。


## 新增：未进入旧 Gate 的纯 test-only 根输入

不再要求为了测试新根输入而建立另一份已接受 Store 或扩充原规则。用 `--test-only --core /absolute/trusted/bind-core --core-sha256 <verified-core-sha>` 明确进入只读测试模式，其他参数与上面相同；`--goal` 改为 `example/test-only-root-intent.json`。该文件独立声明四个新输入（库存固定 2、价格 3/6、实时 false/true）及预期。要求这些实际参数均未列入当前独立 Gate（若已存在，则走默认原 Gate 路线）。使用可信绝对 Core 路径和原本地构建证明绑定的 SHA；错 Core 或非空 WAL 直接拒绝。

该模式先按原工具真实 `flow` 的静态目录路径确认当前 Pin、锁定图、原政策和原检查证明，并生成已独立核验的 detached source 和 schema5 checked IR。不修改原 Store、不删除/恢复 WAL、没有原政策批准、新 Pin 或提交操作。仅对此私有无 effect、无 host、无 pause/atomic 的已检查传输调用确切本地 Core 的解释执行与独立 IR 解释执行，使用显式根参数与有限预算。复用 CLI 原来精确 pin 的 flow 组件及原始完整同步 lifecycle 验证器；每轮核验原输入、Core、policy、Pin、DB/WAL、检查传输、原组件身份。只有两条实际执行的完整事件一致、原生命周期验证均通过，才能得到局部见证。没有复用/伪造旧批准案例结果，输出 `test_only: true`、`original_gate_case_result_verified: false`、`original_gate_replayed: false`；有限独立预期与执行证据不构成批准。

实际旧 G06 source r1：原有八条 Gate 不变，原完整 `flow` 对这四个新根请求返回 E_INPUT（exact original root Gate case ID）。显式 test-only 同一旧 Pin 真实运行四对 Source/独立 IR，四个根输入均返回独立正确报价 6 或 12，但局部调用选择均为 CONFLICT。DB/WAL/locator/Pin/policy 五项 SHA 前后不变。trace-limit=1 实测四例全部 UNKNOWN、零新见证，错误 Core SHA 和真实旧 r2 非空 WAL 均拒绝（旧 r2 五项 SHA 不变）。普通已接受 root 域路线仍使用原 Gate 完整 flow。这是原实际有限观察扩展，非任意 schema5 符号求解、非生产批准或宿主执行。

[有限实际根路径搜索](README-PATH-SEARCH.zh-CN.md) 和 [可读独立业务意图](../bind-intent-text/README.zh-CN.md) 可使用明确新测试目标与独立期望，只读观察现接受图，不产生批准或改原规则。

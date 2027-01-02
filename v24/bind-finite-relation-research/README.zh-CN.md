# 不只测试几个输入：独立业务关系观察

假设商品折扣价不该高于原价。传统测试经常写三条“这个输入应返回那个数字”，但是程序可能恰好在没测过的某条报价上出错。

Bind 原有的独立 Gate 仍然负责你明确接受的固定业务用例。新增的只读关系观察工具让你另外声明一条应适用于很多输入的规则。例如：

- 折后价不能为负，且不能高于输入的原价：`0 <= result <= price`。
- 在请求库存不超过原有库存时，剩余库存加上请求数量，必须等于原有库存：`result + requested == available`。

这两个表达是人类易读的说明。下面示范真实可用的独立关系 JSON 文件。工具不读取实现来推导业务规则，不凭程序返回值自动补预期，不修改你原先接受的规则。

不用手写关系 JSON：可先使用[可读关系草案工具](../bind-relation-draft-research/README.zh-CN.md)，它只转换成同一独立请求，不自动改变原规则或批准。

## 1. 写独立业务关系

`quote.relation.json`:

```json
{
  "schema": "bind.independent-finite-relation-v1",
  "relation_id": "quote-no-markup",
  "independent_reference": "Independent business rule: discounted quote is nonnegative and must not exceed original listed price.",
  "domain": {
    "price": {"min": 38, "max": 42},
    "tier": {"min": 1, "max": 2}
  },
  "when": {"op": "literal", "value": true},
  "must": {
    "op": "and",
    "args": [
      {"op": "ge", "args": [{"op": "result"}, {"op": "literal", "value": 0}]},
      {"op": "le", "args": [{"op": "result"}, {"op": "input", "port": "price"}]}
    ]
  }
}
```

含义：列举原价 38 至 42，等级 1 至 2，共 10 个明确组合。对每一适用输入，实际运行原源程序和独立检查后的 IR，只有二者返回一致并满足关系才记录 SATISFIED。

`when` 是仅依赖输入的适用条件；`must` 必须引用实际程序结果。库存示例采用 `when: requested <= available`，排除无效请求，不把它们假装验证了。完整真实输入文件见 `stock.relation.json`。

表达式仅允许：`input, result, literal, add, sub, mul, eq, ne, lt, le, gt, ge, and, or, not`。数值关系采用数学整数进行比较，不模拟机器溢出；程序本身仍按原 Bind i64 运行，若源程序或 IR 出现溢出等错误，工具记为 UNKNOWN，而不是关系通过。每个表达式有节点/深度限额，不能执行代码、调用宿主、文件、网络、用户函数或任意 eval。关系输入域必须显式且总组合 ≤64，不自动采样、不外推。当前仅接受正常 source-local 锁定项目，1–4 个 i64 输入、单个 i64 返回、纯且无暂停/事务执行；不是任何类型、任意程序或正式安装版的新能力。

当前累计 V180 [一命令学习入口](../../LEARN.zh-CN.md)已直接提供原关系观察。用真实 tool-info 取得工具绝对路径；公开可读草案转换与同一学习工具的20个乘法输入配对实际复验通过。以下 V179 投影用于历史复现。

## 2. 运行

本教程对应**源码预览候选**。先用当前相容工具和真实本机 Core attestation 按普通流程创建一个新项目，并独立审查接受其原具体规则。现有 `rules.bind` 只支持 `case(..., expected=...)`；不能把关系 JSON 假装当作原 Gate 规则。关系是独立辅助诊断，不自动升级 policy、Pin 或执行权限。

在新示例工作目录运行，而非 Bash 同名内建命令：

```sh
LOCAL=/absolute/path/to/source-preview/bind-public-cli-release-v169-next/bind
# 使用已有经过实际审查的本机源码项目 locator 和 current Pin。
# 请先独立阅读和核对关系文件，使用其精确原始摘要。
RULE_SHA=$(sha256sum quote.relation.json | cut -d' ' -f1)
"$LOCAL" project source-local relation \
  --locator accepted/locator.json \
  --local-pin accepted/pin.json \
  --request-file quote.relation.json --request-sha256 "$RULE_SHA" \
  --output independent-relation-results
```

`--output` 是外部的新证据目录，不能覆盖原项目、当前源码或本机构建。既有 Pin/Store/独立规则原样保留。需要使用实际当前 Pin；正常 WAL0 工作区中错误的 Pin 实际被拒绝。该只读观察严格拒绝非空 WAL 或不受支持的 SHM，不自动恢复、清理或改写数据库；真实旧修订的测试工程在更早的 WAL 守卫拒绝，不能把这条说成已经比较了旧 Pin。

## 3. 结果怎么读

- `OBSERVED_VIOLATION`：真实观察到的反例。看具体输入、实际输出及双路证据。这不是自动修改或审批。
- `ALL_DECLARED_APPLICABLE_INPUTS_SATISFIED`：本次**明确有限域内适用的全部输入**由两条实际执行路径核对并符合关系。不是所有可能输入都正确，也不是数学定理证明。
- `UNKNOWN_DOMAIN_TOO_LARGE`：完整输入域超过 64 组合，零探针运行，需缩小明确域。
- `UNKNOWN_NO_APPLICABLE_INPUT`：没有符合独立前提的输入，不得用空验证宣称通过。
- `UNKNOWN_INCOMPLETE_OBSERVATION`：实际运行错误（比如 i64 溢出）或受限观察尚不能判断。UNKNOWN 不是通过。
- 当前 Pin 不匹配、关系文件摘要错误、表达式不支持或根类型不支持：明确拒绝。若数据库当前存在非空 WAL 或异常同步文件，同样拒绝，等待正常受支持的工作区状态；不要自己改 Pin 或强行清 WAL。

在独立合成示例中，正确与错误版报价都通过原来相同的 3 条 Gate；但关系实际发现 price=40、tier=2 的错误版返回 41。库存正确与错误版也都通过相同 3 条 Gate；12 个适用输入加 3 个明确排除输入，错误版 available=5、requested=2 返回 4（4+2≠5）。两个正确版在各自有限域无观察到违规。全程未自动修改接受的规则/程序，也没执行任何宿主能力。

实际观察报告可见 `relation-report.json`，源/IR 的各个实际返回收据保存于新证据目录；只有当前命令最终成功、当前 Pin 和独立关系摘要仍一致时，才能使用该观察报告。即使结果写入了暂存证据但最后当前性检查拒绝，也不能拿旧结果作当前证明。输出不是可提交的 Gate 许可证、发布证明或审批记录。

## 4. 基于统一公开源码的真实复验

此次新增能力独立接入了统一公开 V178 源码（Git `cd41da9816d1105ad9183d88aa2b7d6a711685a1`）。它是后续源码增量，不改变原 V178 入门入口或原 Gate 语义。正式安装包并未因此更新；实际使用此前已经独立建立的本机源构建 Core，本轮没有重新编译 Core。

独立真实重验：四个全新业务项目各通过 3 条相同的原 Gate，关系观察对 44 个适用业务输入实际运行原源程序和独立 IR，再对 2 个输入进行溢出边界观察（其中一个两条路径确实溢出，标记 UNKNOWN）。26 条外层命令全部符合各自预期，其中 19 次成功，7 次预期拒绝。两种错误版本都准确找到独立关系反例，两种正确版本在有限域没有违规。所有实际判断仅属于此次明示域，未把原图或规则自动改掉。

如果你需要物化该后续公开源增量，先使用统一 V178 的原公开投影器获得精确 source-learning-v178.json 与 source 目录；然后在该增量实际发布之后，用其 `project-current-source.py` 指定完整 Git 克隆、原 V178 投影、此增量的确切 Git commit 和全新输出目录。不要手工拼装源码、冒用另一个版本的安装证明，或在旧已接受项目上覆盖文件。

此增量还保持原 Studio 的精确 CLI 身份守卫。只重新绑定原工作台到该增量的真实 CLI SHA，未改变工作台功能或权限。实际对旧统一 V178、未重绑的关系源码候选及最终完整候选运行同一个原 Studio 导航只读构造器：旧 V178 正常；未重绑版本正确拒绝 E_ENGINE；最终候选正常启动构造，未启用执行、提交、目标编辑或便签编辑。此为实际只读构造兼容性核验，不是新关系功能的图形界面实现，也不声称完整 Studio 端到端验证。最终源投影为 516 个精确文件（未新增额外 Studio 文件），旧 26 条关系实际验证所用的 5 个源文件及 CLI 字节完全不变。

## 5. 已公开源码的 fresh 复验

本增量已经真实公开于 Git 提交 `7974aa942373e3f7d02bccff80080fc026f23675`。从该提交的真实 Git blob 校验全部 21 个公开文件，并实际运行公开投影器，得到 516 个精确源码文件，CLI SHA-256 为 `38edc241cc108ad4bb3069bb00c26f2b636ddd9b3c7f8ca31340f6fe477248fe`。实际读入公开的 13 个程序、规则与关系样例，在新的独立合成项目上重放 26 条语义/安全控制命令，再加两个原 Studio 只读构造器检查，28 条全符合预期（21 成功、7 预期拒绝）。46 个有限域源程序与独立 IR 配对结果完全一致于此前真实验证；两种错误版的关系反例仍能找到。原具体案例门禁、原项目当前身份以及 WAL 守卫不被取代；已有本机 Core 实际使用，但没有重新构建 Core 或安装正式发行版。

# 自动找出漏测分支组合，以及真实 schema5 局部枝边的观察边界

本组合沿用[六模块订单流程练习](../bind-g06-flow-collaboration/README.zh-CN.md)的库存、账户、审计、报价来源、价格选择、合计业务结构。

**先说真实边界：** 原错误来源 schema5 锁定 r1 的原 branch catalog 实际返回 E_SCOPE（只接纳 checked acyclic scalar schema1）；原已修复 r2 非空 WAL 的原 branch 实际返回 E_STALE。两张原接受图只读、原字节不变。不能把以下新的纯标量程序冒充原图已经能预测，也不能手工 checkpoint 或去掉原 effect/WAL 守卫。

## 1. 建一个能实际搜索的独立六模块纯标量 sibling

example-sibling 是八函数、六模块的纯标量合成图：数量改为直接 i64 输入，不借原 text 解析库；实时价格7，缓存价格少1。独立业务意图是实时订单无论账户类别都使用权威来源。例子故意包含一个开启的旧缓存覆盖开关，只有 live=true 且 account=2 时会误用缓存。

有限域 stock=1、audit=2、quantity=2、unit_price=7、account=1..2、live=True/False，恰好4个输入。初始 rules.bind 仅含三个明确独立的数值案例，遗漏实时账户2组合。独立 branch 目标完整写在 independent-branch-intent.json（四个期望分别12、12、14、14），未从执行结果生成。

用自己的实际已核验 source-local 工具及真实 attestation。BIND 是可信 Python CLI 的绝对路径，BIND_SHA 来自同一份可信 tool-info；不要从不明请求采纳可执行路径。

```bash
export PYTHONDONTWRITEBYTECODE=1
# 当前目录：v24/bind-g07-flow-branch-coverage
NEW="$HOME/Bind-branch-combination-new"
mkdir "$NEW"
# 原parser + direct allocator + inverse，仅生成未接受的初始图。
python3 -B make-graph.py "$BIND" "$BIND_SHA" \
  example-sibling/modules.bind example-sibling/rules.bind "$NEW/input"
AT_SHA="$(sha256sum "$ATT"|cut -d' ' -f1)"
python3 -B "$BIND" project source-local graph-plan \
  --graph-source "$NEW/input/initial-graph.json" --graph-policy "$NEW/input/independent-rules.json" \
  --attestation "$ATT" --attestation-sha256 "$AT_SHA" \
  --review "$NEW/review.json" --directory "$NEW/project" > "$NEW/plan.json"
```

独立阅读规则、确切 review，只接受自己这份合成规则后才明确 start：

```bash
R="$(sha256sum "$NEW/review.json"|cut -d' ' -f1)"
python3 -B "$BIND" project source-local start --graph-review \
  --review "$NEW/review.json" --review-sha256 "$R" --accept-reviewed-rules \
  --directory "$NEW/project" > "$NEW/start.json"
LOC="$NEW/project/locator.json"
PIN="$NEW/project/pin.json"
python3 -B "$BIND" project source-local branch --locator "$LOC" --local-pin "$PIN" \
  --output "$NEW/catalog" > "$NEW/catalog.json"
python3 -B make-request.py "$NEW/catalog.json" example-sibling/independent-branch-intent.json "$NEW/path-request.json"
python3 -B "$BIND" project source-local branch --locator "$LOC" --local-pin "$PIN" \
  --request-file "$NEW/path-request.json" --searches 0 --output "$NEW/observe" > "$NEW/observe.json"
# 一次明确搜索，而不是自动批准见证。
python3 -B "$BIND" project source-local branch --locator "$LOC" --local-pin "$PIN" \
  --request-file "$NEW/path-request.json" --searches 1 --output "$NEW/search" > "$NEW/search.json"
```

make-request.py 仅将独立写出的分支角色/路径/有限域绑定到原实际 catalog 锚点；角色不存在/不唯一时停止、不造 NodeID。输入域和预期均不从程序结果反推。旧覆盖、模型预测与真实新覆盖分别查看。

### 实际搜索及修复证据

- 原 GraphPlan/Start 新图真实六模块、八函数，原三条独立数值规则通过；真实 catalog 有7个稳定枝点。
- 原模型8个完整正常返回路径类别：原观察2、范围内枚举公式UNSAT 5、预测未走过类别1。实际冻结的自动新路径选择 account=2/live=true/quantity=2/unit_price=7（其他固定），Source 与独立 IR 真实60步、完整路径与预测一致，原实际值12而明确独立目标14。旧覆盖开关真实 True，与明确期望 False 冲突，见证标记 REQUIRED_NOT_APPROVED。其他未证明路径仍 UNKNOWN；trace-limit 1 实际 UNKNOWN。
- 根输入及业务目标均已提前给出；不能把新见证的程序输出12自动批准成期望。原初始图、原规则、Pin、SQLite 只读。
- 原 own-graph 查询从实际覆盖开关分支语句定位其条件 bool leaf，原叶编辑 True→False preview 成功。未立即接受：另用 example-sibling/pricing.corrected.bind 与 rules.corrected.bind 在新的完全独立目录替换初始文本中的同名文件，重新以原 parser/allocator/inverse 形成未接受图。其 canonical source SHA 与旧图实际 preview 候选精确一致。独立新图原 Gate 4/4，原 branch observe 四组真实 Source/独立IR完整路径及参考全 MATCH。
- 明确审查上述同候选来源、业务参考及原规则后，才另行调用旧图真实原 commit（原叶请求、旧 Pin、实际 preview token、新 Pin 路径），原三条规则不变、3/3 完整通过，真实发布 r2。实际保存图对遗漏输入现在返回14。原 branch 对这个实际 r2 非空 WAL 仍返回 E_STALE；保留该限制，独立候选四组完整路径的证据不能冒充同一 r2 上已执行的四组 branch trace。

这是一处现有原工具实际支持的明确 bool 开关修复，不是自动从错误结果猜出补丁。


## 2. 真正的 schema5：有限纯标量子域的实际枝边观察

schema5-observe.py 是新增只读组合适配器，不修改原 branch solver，也不改变原 source-local profile。它从自己已确认的原 G06 source r1（错误来源版本，空 WAL）的原 flow reference 和独立局部目标出发，再次真实运行原 flow；使用原实际 independent check-ir 和当前 node-list 把 checked PC/path 对准稳定 NodeID，检查整个 checked 图无 effect/import/atomic/pause、选中的直接 scalar closure 只有 i64/Bool、静态 call、正向跳转，无递归或循环。只有真实完整 Source 与 IR trace 一致，才统计观察枝边；任何缺失或不支持保留 UNKNOWN。

```bash
# OLD_* 指原 G06 实际错误来源 r1 的 locator、accepted Pin、独立 flow reference。
python3 -B schema5-observe.py --bind "$BIND" --bind-sha256 "$BIND_SHA" \
  --locator "$OLD_LOC" --pin "$OLD_PIN" --flow-reference "$OLD_REFERENCE" \
  --goal-file example-local/schema5-independent-local-goal.json \
  --output "$NEW/schema5-observation" > "$NEW/schema5-observation.json"
```

仅观察已实际激活的 select_price 五函数纯标量直接闭包；它的明确局部域是 live_required Bool、price 0..7（16个可能局部输入）。实际 Source/IR 与原 flow 生命周期核对：

- live=true,price=7 和 live=true,price=0 的条件真，但真实直接被调用的是 cached_price，违反独立 authoritative 目标；live=false,price=5 条件假却进入 verified_price，亦违反独立目标。
- 三组局部返回值仍与价格相同，故仅看数值或分支真/假覆盖不足以判断来源。
- 两条实际枝边均 OBSERVED；仅3个局部输入实际确认，剩余13个和其他根路径都是 UNKNOWN。五个独立拒绝/坏输入情景实际没有激活该函数，与明确目标匹配。
- 在原 source r1 实际运行返回 CONFLICT，原数据库/WAL、Pin、规则保持。对原 order 已接受 r2 非空 WAL 实际直接拒绝、未创建观察目录；不移除原保护。合法当前 CLI 的完整 flow 原检查仍必需。

此适配器是实际观察，不做 schema5 全根预测。它也不把仅观察到局部输入等同于该输入可由任意根程序达到。

## 3. 用现有 solver 核验真正同一局部计算，而不是伪改 schema

在 example-local 另有与 G06 错误来源源实际相同的 pricing/sources 文件、明确局部规则。用上面的 make-graph.py 加可选 package/entry 参数 App.Local select_price，建立**独立**原 schema1 局部根；按原 graph-plan/start、catalog 真实检查。它与原 schema5 根不是同一个 Store，不能互换 Pin。

```bash
python3 -B make-graph.py "$BIND" "$BIND_SHA" \
  example-local/modules.bind example-local/rules.bind "$NEW/local-input" App.Local select_price
# 原 graph-plan/start 另建 local/project，并实际获得 local/catalog。
# 两边 checked 目录由上面原 flow 与原 branch catalog 真正生成。
python3 -B compare-closure.py "$NEW/schema5-observation/original-flow/checked" \
  "$NEW/local/catalog/checked" App.Local@1::select_price
```

compare-closure.py 要求两份实际原 independent-check-ir，与实际 canonical checked SHA 相符；选择同一明确 DefID 的闭包，两边纯、无环、直接标量。只对 function index 及静态 call 的目标 index 归一为实际 DefID，其余函数/指令/参数类型/flags/PC/path 保持精确比较，不是修改 schema5 IR 去绕过原 solver。

实际5函数、19指令归一 SHA 两边精确相同。用独立局部目标 example-local/local-model-intent.json、actual catalog 与原 make-request.py，再原 branch --searches 1：实际三组局部 Source/独立 IR 匹配，两个模型类别均原已观察，原工具返回 UNKNOWN（无新的完整路径模型见证）。这不是“所有16个输入或所有根路径都已证明”。没有为不存在的根路径生成假见证。局部数值和分支结果虽匹配，原实际来源仍 CONFLICT。

## 4. 下一步需要统一的真实接口

- 原 schema5 混合根包括 text、match、库内部循环及多边界，原 schema1 模型并不支持它。须对每个新增 admitted checked opcode/类型建立可验证模型和独立执行，维持 scope、effect 与 WAL 守卫，不能把 schema 标号替换当兼容。
- 从当前真实 caller/callee 上下文、稳定节点及局部域约束求出可实际执行的**根输入**；新局部模型输入若没有根见证，必须仍 UNKNOWN。不能仅凭观察样本、局部模型或静态反向图宣称根可达。
- 把独立数值意图、调用来源/顺序意图和完整枝组合映射到同一候选 Source SHA、checked IR、原 Gate 和明确接受入口。局部模型或数值通过从不自动赋予图修复权。
- 当前成果只打通有限明确 sibling 模型搜索、同一候选独立复验和实际 schema5 纯局部观察/独立局部模型核对，尚未打通 schema5 原根自动预测、任意组合完整覆盖或任意自动修复。

后续：[真正完整根输入→局部激活见证](../bind-g07-root-witness/README.zh-CN.md) 在独立明确接受的有限8根案例中，实际4个先前未知局部输入被完整图激活，来源冲突；其他未覆盖域仍UNKNOWN，截断/未独立接受根和非空WAL拒绝。

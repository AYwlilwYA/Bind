# 流程目标不是数值结果：跨模块价格来源、顺序和依赖

这是一个独立的六模块合成订单项目，使用真实锁定库 Bind.Std.Pure.Values@1 解析数量，包含库存、账户、审计、价格来源、价格选择及合计。两份源的八条独立数值规则相同；正确价格、缓存价格与旧来源故意返回同一数值，不能靠数值测试判断流程正确性。

独立业务目标在建图前写在 example/independent-flow-intent.json：

- 先检查库存，再检查账户，再检查审计。
- 拒绝时不再解析数量、选择价格或计算合计。
- 实时订单必须进入 verified_price，非实时订单进入 cached_price；不得靠相同的返回值认定来源相同。
- verified_price 应直接依赖 authoritative_source；cached_price 应直接依赖 cache_source，不应依赖 legacy_source。

这些属于本合成练习明确给定的意图，不是从执行结果生成的正确答案，也不是全输入业务证明。

## 两个独立新实例

按[第一课](../../LEARN.zh-CN.md)取得实际可信本机源码工具、attestation 与原公开纯值库；当前实际工具需支持 source-local flow 与 reviewed order repair。以下路径都是自己可信的实际目录，不要复用已有接受数据库。

```bash
# 当前路径：v24/bind-g06-flow-collaboration
export PYTHONDONTWRITEBYTECODE=1
NEW="$HOME/Bind-fulfillment-flow-new"    # 必须是新目录
mkdir "$NEW" "$NEW/order" "$NEW/source" "$NEW/libraries"
# 将已核验的原公开 Bind.Std.Pure.Values@1.json 放入 libraries。
for mode in order source; do
  for file in eligibility audit sources calculation modules rules; do
    cp "example/$file.bind" "$NEW/$mode/"
  done
done
cp example/app.order-bad.bind "$NEW/order/app.bind"
cp example/pricing.correct.bind "$NEW/order/pricing.bind"
cp example/app.order-good.bind "$NEW/source/app.bind"
cp example/pricing.source-bad.bind "$NEW/source/pricing.bind"
```

order 故意将两个相邻纯检查顺序颠倒，价格来源正确；source 顺序正确但实时/缓存分支互换，并让缓存直接使用旧来源。这两个初始程序都保持原独立数值规则。

每个新实例用原 source-local plan 与实际原 attestation、库目录、独立 rules.bind 生成 review；在独立阅读合成数值规则后才明确 start。详细如[原普通起步](../../LEARN.zh-CN.md)。保留两个各自真实 accepted r1 Pin，不编辑原图文件。

## 静态依赖与实际流程

对每个已接受的新实例分别执行：

```bash
W="$NEW/order" # 另一次为 "$NEW/source"
LOC="$W/project/locator.json"
PIN="$W/project/pin.json"
python3 -B "$BIND" project source-local flow \
  --locator "$LOC" --local-pin "$PIN" --output "$W/catalog-dir" > "$W/catalog.json"
python3 -B make-reference.py "$W/catalog.json" example/independent-flow-intent.json \
  "$W/independent-reference.json" "$W/static-goal.json"
H="$(sha256sum "$W/independent-reference.json" | cut -d' ' -f1)"
python3 -B "$BIND" project source-local flow --locator "$LOC" --local-pin "$PIN" \
  --request-file "$W/independent-reference.json" --request-sha256 "$H" \
  --output "$W/observed" > "$W/observed.json"
```

make-reference.py 只将明确的 caller/callee/模块/边界选择器绑定到实际 catalog 的稳定 NodeID 与指纹。必须唯一匹配每个运行目标角色，否则停止，不造节点；每一条 occurrence 次数与同直接父先返回再启动的关系都来自独立文件。另行报告要求的静态直接依赖是否出现在已检查的已知 caller 中；无足够静态证据为 UNKNOWN。它不访问运行结果来决定正确答案，不批准任何修复。

可再用原 standard-affected-definitions 对 cache_source 与 legacy_source 查询当前实际反向调用闭包，比较此前独立意图与实际静态依赖。原 flow 实际比较 Source 与独立 checked IR 的调用生命周期、顺序及原数值结果，不用静态拓扑代替执行。

图目标输出只是明确给定的有限静态边、执行调用次数及同父顺序约束，不证明任意数据因果。在故意截断观察等无法完成生命周期时，UNKNOWN 不视为通过。

## 只接受原工具能验证的安全修复

对 order 的实际接受 r1，从完整独立 reference 中显式选择一个原 live_order 情景作为这一次修复的独立目标文件（保留原完整八条数值规则）。对 source 中错误来源情景，原相邻移动修复器不应被当作通用来源修复器。

原先生成并独立审查目标文件后：

```bash
python3 -B - "$W/independent-reference.json" "$W/single-reference.json" <<'PYCASE'
import json,sys
r=json.load(open(sys.argv[1]))
[c]=[x for x in r["cases"] if x["case_id"]=="live_order"]
with open(sys.argv[2],"x") as f: json.dump({"schema":r["schema"],"cases":[c]},f,separators=(",",":"))
PYCASE
```

```bash
H="$(sha256sum "$W/single-reference.json" | cut -d' ' -f1)"
python3 -B "$BIND" project source-local flow --locator "$LOC" --local-pin "$PIN" \
  --request-file "$W/single-reference.json" --request-sha256 "$H" --propose-order \
  --output "$W/repair" --review "$W/review-order-repair.json" \
  --next-pin "$W/accepted-r2.pin.json" > "$W/proposal.json"
```

只有原工具给出唯一完整独立 MATCH 候选，实际原完整 Gate 重跑通过，且审查文件精确绑定当前 Pin、原目标文件、候选 Source/checked IR、稳定移动请求与新 Pin 发布路径时，才能单独决定是否接受。读取原 preview/实际候选检查，确认只移动明确的相邻纯检查、无新分配或退休节点、目标独立意图确实正确。**以下不是自动提交脚本**，仅在明确接受这一份合成候选后，才执行一次原 reviewed commit：

```bash
R="$(sha256sum "$W/review-order-repair.json" | cut -d' ' -f1)"
python3 -B "$BIND" project source-local flow-commit --locator "$LOC" --local-pin "$PIN" \
  --request-file "$W/single-reference.json" --request-sha256 "$H" \
  --review "$W/review-order-repair.json" --review-sha256 "$R" \
  --accept-reviewed-order-repair --output "$W/commit-replay" > "$W/commit.json"
```

只有实际 committed=true 并发布新 Pin 才进入真实 r2。随后在该实际保存图上重新用完整八个情景目标（原 independent-reference.json）执行 flow，而不是复用旧候选的报告。其余原工具守卫和失败必须原样遵守，不能修改旧 Pin、手工 checkpoint、删除 WAL 或改变已接受规则来通过检查。


## 真实验证结果

两个新实例原数值 Gate 各 8/8，输入、独立期望、实际值摘要逐项相同；各自实际 catalog 有 10 个稳定调用锚点。每个八情景完整观察中，原 Source 与独立 IR 都实际执行并逐事件一致，每路保留 177 个事件。

| 原图 | 独立静态边目标 | 原实际执行路径目标 |
|---|---|---|
| order r1 | MATCH | 8/8 CONFLICT（库存/账户逆序） |
| source r1 | CONFLICT | 3 个报价情景 CONFLICT（价格来源错）；其余 5 个拒绝/坏输入情景 MATCH |
| order 受审查修复后真实 r2 | 原稳定调用锚点保持 | 8/8 MATCH |

实时订单数值都是 21，但 order r1 的账户检查在事件2启动，库存到事件5才返回；独立顺序目标要求库存先返回。source r1 库存事件3返回、账户事件4启动（顺序正确），却实际进入 cached_price → legacy_source，而正确实时来源应是 verified_price → authoritative_source；同结果无法证明来源正确。

实际原静态 affected 查询也区分两图：order 的 legacy_source 反向闭包仅它自己，而 cache_source 反向到 cached_price、select_price、main；source 图正好相反。静态目标实际检测到缺失的 cache_source 依赖和禁止的 legacy_source 依赖。

指定 trace-limit 1 的实际观察返回 UNKNOWN；对 source 的错误实际来源提出原相邻顺序修复，原工具返回 UNKNOWN、没有有效建议，未尝试接受。不能冒充能自动更正来源或判断全部业务语义。

order 中原工具真实给出一个相邻安全修复：原两个绑定语句中将库存移至账户之前，保留稳定调用身份，无新增/退休节点。实际候选原 Gate 8/8，所选择的独立 live_order 完整实际流程 MATCH；经这一次明确 reviewed flow-commit，原完整 Gate 8/8 再执行，真实发布 r2。随后在同一实际已接受 r2（正常非空 WAL）上原 flow 再执行完整八个情景，全部 MATCH。实时库存事件3返回，账户事件4启动；价格来源正确。原旧 Pin、原规则、引用目标、另一个独立 source 错误工程保持，r2 数据库/WAL 在只读检查前后字节不变。

实际最终版 make-reference.py 对两份原 catalog 又独立执行，生成的 reference 与静态报告和上述实际验证使用的文件逐字节一致。本例仅证明上述独立目标、有限执行及一个原安全相邻移动，不代表任意流程、任意依赖的数据因果或任意自动修复。没有新语言 profile、宿主授权或自动接受。

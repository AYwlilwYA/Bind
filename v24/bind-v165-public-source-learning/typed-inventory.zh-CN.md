# Bind 实例：用 `get` / `put` 更新库存

本例接在 [公开 V165 源码入门](README.zh-CN.md) 后面。使用你自己编译的 Linux x86-64 学习核心；不用安装私有正式包、不用第三方库。实际通过了 3 条独立规则、3 次已接受图运行，以及 3 次独立检查后的 IR 运行，其中最大一条有 256 条库存、64 次更新。它不是原生执行或性能基准。

## 1. 理解三个数据积木

- `Record(sku=text, stock=i64, revision=i64, status=text)`：一条库存记录，明确每个字段的类型。
- `list[Record(...)]`：有顺序的记录列表，从下标 0 开始；`map[Record(...)]`：以文字 SKU 为键的记录字典。
- `get(容器, 下标或键)` 读取数据；`put(容器, 下标或键, 新值)` 返回更新后的数据。它们是已有语言能力，不是需要安装的库。原容器不会被修改。这不等于所有操作耗时恒定。

一个函数只更新库存的两个字段：

```python
def record_with_stock(row: Record(sku=text, stock=i64, revision=i64, status=text), qty: i64) -> Record(sku=text, stock=i64, revision=i64, status=text):
    next_row = put(row, "stock", qty)
    return put(next_row, "revision", get(row, "revision") + 1)
```

这里的文字是 Bind 的可读投影，不是 Python。结果记录中的 SKU 和 status 保持原样；`stock` 换成 qty，revision 增加 1。完整练习再用 `get(changes, pos)` 读取每次改动，用 `put(next_rows, idx, updated)` 和 `put(next_catalog, key, updated)` 返回两种更新后的容器。旧列表和旧字典也一同返回，便于独立规则检验是否被改坏。

## 2. 生成练习材料，先看规则

沿用前面入门的 ROOT、TOOLS 和已构建学习目录。在新目录里练习，不覆盖既有图。

```bash
set -eu
LEARNING="$ROOT/Bind-learning-v165"
BIND="$LEARNING/source/bind-public-cli-release-v165-next/bind"
ATT="$LEARNING/work/local-core/attestation.json"
D="$ROOT/Bind-typed-inventory"
python3 -B "$TOOLS/inventory-fixture.py" "$D"
cat "$D/main.bind"
less "$D/rules.bind"
```

生成器只生成固定的合成草案、独立规则、三份输入文本和空库目录，并校验这五份文本的确切 SHA-256；不会调用编译器或接受规则。按 q 退出 less。

三条规则：6 条库存上 3 次更新（同一条更新两次）；256 条库存上 64 次更新；4 条库存不更新。期望值由独立的 Python 数据模型预先计算，不是抄 Bind 的输出。规则检查所有原始与新记录、原始与新字典，不只是总计。

```bash
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
"$BIND" project source-local plan \
  --text-source "$D/main.bind" --rules-text "$D/rules.bind" \
  --attestation "$ATT" --attestation-sha256 "$ASHA" \
  --library-dir "$D/empty-libraries" --review "$D/review.json" \
  --directory "$D/project" --package App.InventoryInventory --entry main \
  > "$D/plan.json"
python3 - "$D" <<'PY'
import hashlib, json, pathlib, sys
d = pathlib.Path(sys.argv[1])
p = json.loads((d/"plan.json").read_text())
assert p["ok"] and not p["approval_granted"] and not p["workspace_created"]
assert hashlib.sha256((d/"review.json").read_bytes()).hexdigest() == p["review_sha256"]
print(p["independent_rules_readable"])
PY
```

输出很长，因为这三条规则明确写出了所有数据。请先阅读实际规则（可用终端查找或重定向到独立新文件），再决定是否接受。AI 不应代替使用者接受真实业务规则。这个固定练习的计划还没有创建接受的工作区。

## 3. 接受规则，运行真实程序图

只在你确认规则确实表达期望之后执行：

```bash
H="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["review_sha256"])' "$D/plan.json")"
"$BIND" project source-local start \
  --review "$D/review.json" --review-sha256 "$H" \
  --accept-reviewed-rules --directory "$D/project" > "$D/start.json"
for CASE in small warehouse empty-update; do
  "$BIND" project source-local run --locator "$D/project/locator.json" \
    --local-pin "$D/project/pin.json" --args-text "$D/$CASE.args.bind" \
    > "$D/$CASE.run.json"
done
python3 - "$D" <<'PY'
import json, pathlib, sys
d = pathlib.Path(sys.argv[1])
s = json.loads((d/"start.json").read_text())
for case in ("small", "warehouse", "empty-update"):
    r = json.loads((d/(case+".run.json")).read_text())
    value = r["core"]["value"]
    gate = next(x for x in s["gate"]["cases"] if x["id"] == case)
    assert r["program"] == s["program"] and value == gate["actual"]["value"]
    assert gate["actual_sha256"] == gate["expected_sha256"]
    old, new = value["original_rows"], value["rows"]
    changed = sum(a != b for a,b in zip(old,new))
    print(case, "rows", len(new), "changed", changed)
PY
```

预期摘要：small rows 6 changed 2；warehouse rows 256 changed 64；empty-update rows 4 changed 0。完整结果仍在各 run.json；门禁对新旧 map 和 list 都执行了精确返回值比较。三个有限案例通过，不证明任意输入业务都正确。本例是数据更新示范，不验证所有业务约束（例如每个输入下标与 SKU 的一致性、负库存或越界情形），真实业务须另外写规则。

以后继续开发，应先查询现有图的稳定函数和节点身份，按入门教程的图编辑流程提出小修改、预览、通过门禁后更新 Pin。不要让 AI 反复生成整份大 JSON，也不要把这个初始 main.bind 当成已接受图的权威程序。

## 4. 类型错误何时拦下来？

在明确返回上述闭合 Record 类型的函数中，以下例子已经用真实 V165 验证：

| 改动 | 结果 |
|---|---|
| `return put(row, "stok", 7)` | 静态 E_TYPE：多出不属于声明返回记录的字段 |
| `return put(row, "stock", "wrong")` | 静态 E_TYPE：stock 需要 i64 |
| `return put(row, "stock", get(row, "stok"))` | 静态 E_TYPE：常量字段未知 |
| 把已声明 list[i64] 或 map[i64] 的值更新为文字并按原类型返回 | 静态 E_TYPE |

错误的局部记录重赋值最终按旧闭合类型返回也被静态拒绝。这里的关键是明确的类型合同，而不是禁止记录改变形状。若刻意声明返回类型包含新字段 audited: bool、stock 改为 text，真实运行允许上述改变；这和误拼字段不同。

动态键 `return put(row, key, value)`（key 是 text 参数）不是常量字段证明：已知 stock 的运行通过，传入 stok 且要求原闭合返回类型时实际运行返回 E_TYPE。不可把所有动态键都说成静态可验证。重要业务字段优先使用常量名和明确的输入、返回类型，另写独立边界规则。

当前练习只使用公开 V165 本机构建认证的 source-local 工作流，没有授予主机权限、官方安装身份或原生产品输出；正式安装工具的其它功能不自动属于学习版。

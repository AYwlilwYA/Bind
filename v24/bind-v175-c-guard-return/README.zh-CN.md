# C → Bind → 修改图 → C：惰性保护分支返回

这是继 [条件树和局部变量条件赋值](../bind-v173-c-conditional-tree/README.zh-CN.md) 后的一个 **源码增量**。不新增核心原语、语言 profile、宿主权限或 ABI。

普通 C 业务程序经常先判断特殊情况，再处理正常流程：

```c
if (mode == 0L)
    return units == 0L ? 17L : unit_rate(amount, units);
```

原 V173 对这类早返回中的三元表达式明确拒绝。新版读取真实 C11 LP64 的 libclang AST，把早返回里的分支变成真实 Bind 激活和返回节点；只有选中的表达式被执行。普通复合控制体末尾的三元返回也支持。反向生成 C 使用当前图中的值与分支结构，并重新通过独立 Clang AST 导入检查，不复制原函数体。

## 1. 真实的三文件计费例子

[examples/](examples/) 中有一个共享头、三个 C 编译单元，以及其确切文件摘要的 `project.json`。例如 `settle.c` 包含正常计费、特殊模式及错误输入保护；`unit_rate` 可能除法异常，未选中的分支不得调用它。代码是独立编写的测试程序，不是复制第三方源码。

这里只使用真实、已核验的 C 转换工具及正式图开发工具。源码预览本身不是安装包。本轮实际转换使用单独的 521 文件脱离安装工具副本与精确原核心，图编辑用真正安装的 V169。公开本机学习路线没有自动获得原生/C转换的正式安装权限；若没有相符的转换工具，请把本文作为可检查例子，不伪造正式清单。

```sh
TRANSLATE_BIND=/path/to/exact-reviewed-c-adapter/bind
AUTH_BIND=/path/to/genuine-installed-toolkit/bind
EXAMPLE=/path/to/Bind/v24/bind-v175-c-guard-return/examples
mkdir my-guard-example
cd my-guard-example

"$TRANSLATE_BIND" translate-language --from c --to bind \
  --standard bind-0.1 --profile c-lp64-structured-switch-project-v1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --c-struct-namespace Billing.GuardTree --entry settlement \
  --target-package Import.C.GuardTree --target-version 1 \
  --source "$EXAMPLE/project.json" --output original.bind.json
```

输出图和来源记录不是已接受的工作区。先用原正式工具 plan，再阅读 [baseline.rules.json](examples/baseline.rules.json) 的九条独立规则。它们并非完整业务证明，未覆盖现在想修改的 `mode=0, units=0` 规则。

```sh
"$AUTH_BIND" project plan --source original.bind.json \
  --policy "$EXAMPLE/baseline.rules.json"
# 只有你接受独立规则之后才填入实际 plan 返回的 policy_sha256：
REVIEWED_SHA=填写你审核过的规则哈希
"$AUTH_BIND" project start --source original.bind.json \
  --policy "$EXAMPLE/baseline.rules.json" \
  --approved-spec-sha256 "$REVIEWED_SHA" --edit-graph
```

## 2. 不重写 JSON，修改稳定的图节点

需求：特殊模式无单位时的备用金额由 17 改为 19。原九条独立规则仍须通过。

先查目标 `settlement` 定义里的 `const(17)`。下面使用实际来源记录取出定义身份，再从当前接受的图查询 NodeID 和旧指纹。

```sh
python3 - <<'PY'
import json
o=json.load(open("original.bind.json.origin.json"))
f=next(f for f in o["functions"] if f["symbol"]=="settlement")
q={"relation":"standard-find-expression",
   "definition_id":"Import.C.GuardTree@1::"+f["DefID"],
   "match":{"op":"const","value":17}}
with open("find.json","x") as w: json.dump(q,w)
PY
"$AUTH_BIND" query --standard bind-0.1 --workspace workspace.json \
  --pin pin.json --request-file find.json > found.json

python3 - <<'PY'
import json
q=json.load(open("found.json"))
assert q["ok"] and q["total_matches"]==1
n=q["matches"][0]
assert n["value"]=={"op":"const","value":17}
edit={"op":"standard_replace_leaf_v1","node_id":n["node_id"],
      "old_node_sha":n["node_sha"],"value":{"op":"const","value":19}}
with open("edit.json","x") as w: json.dump(edit,w)
PY

"$AUTH_BIND" project preview --pin pin.json --request-file edit.json > preview.json
```

检查预览。只有你确认新业务需求后才提交，用实际返回的预览票据：

```sh
TOKEN=$(python3 -c 'import json; print(json.load(open("preview.json"))["preview"]["preview_token"])')
"$AUTH_BIND" project commit --pin pin.json --request-file edit.json \
  --preview-token "$TOKEN" --next-pin pin2.json
"$AUTH_BIND" project snapshot-source --pin pin2.json --output current.bind.json
```

真实试验中，另一次类型正确但错误的 31→32 被原独立 Gate 拒绝（`E_VALIDATOR`），无新 Pin；这次 17→19 成功提交 r2，原有节点 ID 保持不变。九条原规则保持相同。旧规则没有覆盖新备用金额，额外独立测试确认受影响的九个样本全部按新要求变化，不能只凭 Gate 通过就宣称所有情况正确。

## 3. 当前图转换回 C

```sh
MAP_SHA=$(python3 - <<'PY'
import json,hashlib
x=json.load(open("original.bind.json.origin.json"))
print(hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest())
PY
)
"$TRANSLATE_BIND" translate-language --from bind --to c \
  --standard bind-0.1 --profile c-lp64-structured-switch-project-v1 \
  --source-dialect c11 --source-abi lp64-signed-char \
  --source current.bind.json --standard-base-source original.bind.json \
  --identity-map original.bind.json.origin.json --expect-map-sha256 "$MAP_SHA" \
  --output reversed
```

`reversed` 中的新 C 不覆盖原输入。反向生成的三文件 C 再通过真实 Clang AST 重导入，确认当前图一致。

## 4. 有限真实验证

- 旧 V173 对这个 GCC 合法 C 程序实际拒绝；新适配器实际导入成功。旧 V173 正向图及来源记录逐字节不变。
- 两个图版本各 57 个独立定义域输入，分别通过真实 Bind 源及独立 IR（共 228 次执行），完整返回一致。每版 28 个输入执行 `unit_rate`，29 个输入不执行它，实际调用事件完全符合独立预测。
- 原始 C、从 r1/r2 自然反向生成的 C 分别使用实际 GCC 普通和 UBSan 构建，共 6 份目标、342 个实际数值输出，与独立数学预期一致。只在定义域内运行 C。C11 UB（选中除零以及 `LONG_MIN / -1`）不进入 C 执行，Bind 源与独立 IR 在两版中分别明确拒绝，共 8 次实际错误控制。
- 正常工作区原九条独立规则通过、错误业务修改真实拒绝、稳定节点单值修改真实提交，两版反向结果真实 AST 重导入精确一致。
- 任意算术操作数中的三元表达式、将三元表达式直接作为新变量初始化仍被拒绝。未增加任意指针、外部 ABI 或任意 C 项目的支持。

本轮全部 275 条原始命令记录经过独立复核：263 成功、12 符合预期拒绝。第一次测试脚本在最后生成摘要时发生变量命名错误，未把它冒称脚本成功；原始输出全部保留，并由单独复核程序逐条确认结果。不是完整 C 兼容，不代表能转换整个 Linux 内核。

## 源码增量范围

相对于 [V173](../bind-v173-c-conditional-tree/README.zh-CN.md) 的四个适配器文件，本次只改变 `structured_switch.py` 的 AST 分支处理和三个依赖指纹。没有修改原核心、原图权威、正式安装或原生运行时。源码预览尚未独立装配为公开本机转换工具，不能只下载四个文件就声称正式安装完成。

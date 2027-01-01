# V163：从真实 CSV 文件到新的 CSV 文件

这不是把 CSV 塞进一张程序图 JSON。下面的示例是 Bind 自己的可读程序，经过原编译器建图后，以独立规则和实际文件权限执行。它局限于当前支持的文本/CSV stream 工程，不是任意文件系统、所有库或全语言宿主支持。

## 先准备

本例三个 CSV 字段组包含 active/id/note/quantity/status。程序会读取输入、检查重复 ID 和阈值、筛选 active=true 且数量不低于 minimum 的记录，所有数据验证通过才写新输出。

从本次源码示例下载或复制整个 examples/file-filter 目录到自己的新工作目录。保留其中的 filter.bind、independent.bind、normal.csv、duplicate.csv、normal.expected.csv、empty.expected.csv 和 incoming.csv。CSV 的原始字节是独立用例的一部分，不要用编辑器无意转换换行。

将 BIND 指向自己的真实 V163 工具入口，KIT 指向已核验工具包根目录。如果使用公开旧学习版，它不包含该文件工程路线。

~~~bash
export PYTHONDONTWRITEBYTECODE=1
export TEMPLATE="$KIT/bind-v88-file-recipe/demo/property-template.json"

"$BIND" project file review-text --text-source filter.bind \
  --rules-text independent.bind --property-template "$TEMPLATE" \
  --package Example.InventoryFilterFile --entry filter > review.json
~~~

review.json 是完整审核回执，仅实际编译检查及转换，不建立已接受项目，也不授予文件访问。现在**明确阅读 independent.bind 四条自己的独立规则及 CSV 预期**，检查真实返回的 review/policy SHA、入口、五个原依赖与编译检查。

~~~bash
python3 - <<'PY'
import json
r=json.load(open("review.json"))
assert r["ok"] and not r["approval_granted"] and not r["workspace_created"] and not r["runtime_grant_created"]
print("实际审核令牌:",r["review_sha256"])
print("独立规则令牌:",r["policy_sha256"])
PY
~~~

只有你确认所有独立规则才在新目录开始。下面两个环境变量用刚才**真实回执中的相应实际值**，不是示例常量。不要照着程序输出造规则。

~~~bash
export REVIEW="这里填写实际 review_sha256"
export RULES="这里填写实际 policy_sha256"

"$BIND" project file start-text --text-source filter.bind \
  --rules-text independent.bind --property-template "$TEMPLATE" \
  --package Example.InventoryFilterFile --entry filter \
  --directory warehouse --approved-review-sha256 "$REVIEW" \
  --approved-spec-sha256 "$RULES" > start-result.json
~~~

成功建项仍没有自动文件权限。实际运行原批准正常用例，**每次明确文件输入、全新输出和 scoped stream grant**：

~~~bash
"$BIND" project file run --directory warehouse --case normal \
  --grant stdlib-stream --input normal.csv --output finite-output.csv
~~~

finite-output.csv 必须原本不存在。实际正常用例读取3条、保留1条、合计8，输出86字节。

## 对新输入执行原独立文件属性规则

建项会生成未经批准的 property-contract.draft.json。先独立阅读它的真实类型/字段/范围/唯一键及输出契约，确认它恰好是需要的业务约束。只有明确接受这一具体属性契约时，使用 start-result.json 里实际的 property_contract_draft_sha256（不是普通 Gate token），并且再为每次运行明确授权输入和新输出。

~~~bash
export PROPERTY="这里填写实际 property_contract_draft_sha256"

"$BIND" project file run --directory warehouse --minimum 173 \
  --approved-contract-sha256 "$PROPERTY" --grant stdlib-stream \
  --input incoming.csv --output selected.csv
~~~

实际新输入有240条数据，独立预期为保留103条、合计34635、输出5924字节；Bind 的原实际机器代码和独立属性校验通过才发布。错误属性令牌、未批准有限输入、重复记录、已经存在的输出或不符合独立契约的输出，应拒绝且不得悄悄覆盖文件。批准 Gate 仅证明其有限独立规则；更大输入仍须原范围约束。

示例建立后，已接受程序仍以权威图和实际 Pin 为主体，不要靠改原 filter.bind 覆盖图。新规则、文件权限、属性契约和图修改的授权不是同一件事。

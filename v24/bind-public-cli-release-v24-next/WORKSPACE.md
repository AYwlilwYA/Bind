# 已有批准权威的实际编辑

从公共包解压根目录运行。普通源约束与独立批准旧workspace不能混为一个权限边界。

## 3. 真实编辑：从已有权威按稳定对象提交delta

普通单文件目前只支持read/query/check/run/compile；**不伪装已自动建立
带独立批准规范的工作区**。本入口写操作委托已有Project/BundleStore。
一般workspace创建/扩大精细权限的公共init入口仍未完成。可用现有
Project.init API为自己的bundle+经批准policy创建独立工作区；
不能复制一个已有live DB当第二可写authority。

以下演示从已有实际库存源及其独立批准policy创建用户自己的独立新工作区，
复用已真实验证的Project.init，不修改只读证据；文件名存在时拒绝：

~~~sh
python3 - <<'PYINIT'
import sys, json
from pathlib import Path
sys.path.insert(0, "bind-relation-constraint-probe/src")
from relations import Project, Policies
db = Path("my-inventory.sqlite").resolve()
config = Path("my-workspace.json").resolve()
if db.exists() or config.exists():
    raise SystemExit("Refuse overwrite")
policy_path = Path("bind-relation-constraint-probe/evidence/approved-policy.json").resolve()
source = Path("bind-selfhost-v2/stage2-tests/contract-inventory-bundle.json")
policy = Policies(json.loads(policy_path.read_bytes()))
store = Project(db, policy)
try:
    s = store.init(json.loads(source.read_bytes()))
finally:
    store.close()
config.write_text(json.dumps({
    "schema":"bind-public-workspace-v1", "kind":"relationship",
    "database":str(db), "store_id":s["store_id"], "writable":True,
    "policy":str(policy_path), "approved_spec_sha256":policy.hash
}, indent=2))
PYINIT

./bind-public-cli-release-v12-next/bind query --workspace my-workspace.json --request '{"select":"stock@1::Move","relation":"self"}' > card.json
python3 - <<'PYDELTA'
import json
from pathlib import Path
card=json.loads(Path("card.json").read_text())
pin=card["program"]
target=card["query"]["rows"][0]
Path("pin.json").write_text(json.dumps(pin))
delta={
  "schema":"bind-compact-delta-v1",
  "base":{k:pin[k] for k in ("store_id","revision","snapshot_sha256","source_sha256")},
  "target_fingerprint":target["fingerprint"],
  "scope":"all_direct_calls",
  "edit":{"operation":"add","definition_id":target["id"],"port_id":"audit_tag",
          "type_from":"sku","default_literal":"cli-explicit"}
}
Path("delta.json").write_text(json.dumps(delta))
PYDELTA
./bind-public-cli-release-v12-next/bind preview --workspace my-workspace.json --pin pin.json --request-file delta.json > proposed.json
TOKEN=$(python3 -c 'import json; print(json.load(open("proposed.json"))["preview"]["preview_token"])')
# Inspect proposed.json first; run commit only if intended.
./bind-public-cli-release-v12-next/bind commit --workspace my-workspace.json --pin pin.json --request-file delta.json --preview-token "$TOKEN"
~~~

真实用户选定的text字面值，不自动猜默认值。preview为未验收提案，提供
全部受影响关系/业务约束；commit由现Project重新计算并通过真实link/
compiler/independent IR verify和实际独立原规范，然后一次CAS。真实
公共测试从独立新Project经上述路线添加槽，6个原批准观察用例通过，
旧版仍可读；原冻结库存/母编译器DB未动。

当前Project支持已有add/remove/retype/严格comparison extraction等
确切操作；compact delta适配只做已实现add-port。该authority并发
rebase尚未合并（拒 --rebase-disjoint，重新preview HEAD）；另一既有
compact BundleStore profile用其已实证的精确delta与保守whole touched
Def guard支持显式 --rebase-disjoint，必须host配置为同一原有效可写DB。
两个profile不是同时维护一份程序的source。


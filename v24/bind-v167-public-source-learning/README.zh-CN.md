# 从零开始：Bind V167 公开源码与多模块开发

Bind 的程序主体是**图**，不是文件。第一次写几段可读文字，Bind 把它们组成有身份的函数、端口和操作节点。之后只需要查询并修改相关节点。通过独立业务规则才能接受新的图版本，不必每次让 AI 重写整份 JSON 或代码。

本教程使用公开的 V167 源码和真实本机认证核心，非正式安装包。已从实际公开 Git 对象投影出 V167 的 512 个源码文件和 97 个构建输入，并用以前真实本机构建的 V165 认证核心运行本教程的完整操作：四个模块、两个库、七条独立规则，修改节点前后实际规则通过，零边界另测。随后已从现有完整公开 Git 仓库使用本页 projector 默认构建命令，真实 GCC/G++ 14.2 全新构建本机核心；核心、构建证明、VM 源及兼容输出与原真实本机核心逐字节一致，实际完整单/多模块流程再次通过。这仍不是正式安装。正式安装专有功能、原生产品输出和主机权限不属于本路线。

## 1. 构建自己的工具

Linux x86-64（Windows 可用 WSL2 Linux）、Python 3.11+、Git、GCC/G++ 14.2、make、sh、patch、zlib 开发头文件和静态库。完整 Git 克隆后再给构建目录所在分区留至少 2 GiB 空间；构建要求交互式终端。不要使用浅克隆或 Source ZIP。

```bash
set -eu
ROOT="$(pwd -P)"
git clone https://github.com/AYwlilwYA/Bind.git "$ROOT/Bind-public"
TOOLS="$ROOT/Bind-public/v24/bind-v167-public-source-learning"
git -C "$ROOT/Bind-public" rev-parse '9c583e0d2170ef3bf7c076928b98e48038ca77ee^{tree}'
df -h "$ROOT"
LEARNING="$ROOT/Bind-learning-v167"
python3 -I -S -B "$TOOLS/projector.py" \
  --checkout "$ROOT/Bind-public" --directory "$LEARNING" \
  --cc /usr/bin/gcc --cxx /usr/bin/g++
```

树应为 `3cd3d9de93b64802026dff31f6af2118550e3cc0`。脚本按固定公开 Git 对象核验 V165、V166、V167 源与库，不复制正式安装身份。成功时得到自己电脑编译的核心认证文件；脚本本身不会接受任何用户项目。出现 STOP 请保留日志，补齐依赖、完整 Git 对象或空间，用不存在的新目录重试，不改哈希或伪造官方清单。

Bash 自带一个同名的 `bind` 键盘设置命令；下文全部使用真正的可执行文件路径 `"$BIND"`，不要裸写 bind。

```bash
BIND="$LEARNING/source/bind-public-cli-release-v167-next/bind"
ATT="$LEARNING/work/local-core/attestation.json"
LIB="$LEARNING/work/libraries"
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
```

已有按 V165 学习教程实际构建出的本机核心？可以直接选择已实际复验的旧核心路线：上述 projector 命令改用 `--materialize-only`，不传编译器参数，得到新公开源码；`ATT` 改为你自己的 V165 真实 `work/local-core/attestation.json`，`BIND` 和 `LIB` 仍取新的源码投影。按实际认证文件计算 ASHA；不复制旧数据库、定位器或 Pin，不伪造认证。没有已真实构建的核心则仍走上面的构建流程。

若第一次编程，先读 [V165 两数相加入门](../bind-v165-public-source-learning/README.zh-CN.md) 第 5 节；新工具保留原 `plan --text-source ...` 和不带 `--module-review` 的普通 start 路径。以下则学习多个模块的新入口。

## 2. 新建四模块库存程序

想象一家商店：给出商品原库存，确认批号合法，再检查重复商品，最后应用库存改动。三个小任务分别来自 index、patch、policy，app 是入口。

```bash
D="$ROOT/Bind-my-warehouse"
mkdir "$D"
cp "$TOOLS/examples/warehouse/"{app,index,patch,batch,modules,rules,update.args,zero.args}.bind "$D/"
cd "$D"
cat modules.bind batch.bind
less rules.bind
```

按 q 退出 less。实际模块清单：

```text
module("app", "app.bind")
module("index", "index.bind")
module("patch", "patch.bind")
module("policy", "batch.bind")
```

最小的 policy 模块：

```text
def invalid_batch(batch_id: i64) -> bool:
    return batch_id < 0
```

`i64` 是整数，`bool` 是真/假。另两个模块使用 `use("Bind.Data.Index@1::build", "make_index", {"T": "i64"})` 等声明，把公开库的通用类型 T 明确设为整数。app 调用这些函数；`match` 区分成功和错误出口。所有模块共同形成一个程序图；`modules.bind` 只是首次起盘的草案清单。

规则独立于程序，事先给出输入与期望：更新/删除/插入、重复、后段缺失、冲突、负批号、空库存、256 条库存与 64 次修改。它们来自独立字典模型，不是从 Bind 输出抄的答案。零批号故意没有放入这七条规则，以便后面展示规则覆盖不足的问题。

```bash
"$BIND" project source-local plan \
  --module-manifest modules.bind --rules-text rules.bind \
  --library-dir "$LIB" --attestation "$ATT" --attestation-sha256 "$ASHA" \
  --review review.json --directory "$D/project" > plan.json
python3 - <<'PY'
import hashlib, json
p=json.load(open("plan.json"))
assert p["ok"] and not p["approval_granted"] and not p["workspace_created"]
assert hashlib.sha256(open("review.json","rb").read()).hexdigest()==p["review_sha256"]
print(p["module_mapping"], p["complete_lock"])
print(p["independent_rules_readable"])
PY
```

实际输出应包括四模块与两个锁定库。请阅读实际规则与库版本，只有确实同意固定练习的规则才执行下一步；AI 不应代替使用者批准真实业务规则。

```bash
H="$(python3 -c 'import json;print(json.load(open("plan.json"))["review_sha256"])')"
"$BIND" project source-local start --module-review \
  --review review.json --review-sha256 "$H" --accept-reviewed-rules \
  --directory "$D/project" > start.json
LOC="$D/project/locator.json"
PIN="$D/project/pin.json"
"$BIND" project source-local run --locator "$LOC" --local-pin "$PIN" \
  --args-text update.args.bind > run1.json
python3 -c 'import json;print(json.load(open("run1.json"))["core"]["value"])'
```

结果应为 `Ok`，剩下 apple: 4、lime: 8。start 实际通过七条独立规则。此时 `locator.json` 定位工作区；`pin.json` 是接受版本的身份；不能自己构造或修改它们。此后初始文本草案不是接受图的权威来源。

## 3. 改一个节点，而不是重写代码

试着把负批号改为非正批号（<0 变成 <=0）。先查当前函数目录，再查函数中的节点。以下命令从当前查询输出取得 NodeID 和哈希，绝不预写示例中曾出现的 N17。

```bash
printf '%s\n' '{"relation":"standard-definitions","max_bytes":65536}' > defs.request.json
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" \
  --request-file defs.request.json > defs.json
python3 - <<'PY'
import json
d=json.load(open("defs.json"))
assert d["ok"] and d["next_cursor"] is None
[f]=[f for f in d["definitions"] if f["app_owned"] and
     f["definition_id"].endswith("::invalid_batch")]
with open("nodes.request.json","x") as out:
    json.dump({"relation":"node-list","definition_id":f["definition_id"],
               "max_bytes":8192},out)
PY
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" \
  --request-file nodes.request.json > nodes.json
python3 - <<'PY'
import json
d=json.load(open("nodes.json"))
assert d["ok"] and d["next_cursor"] is None
[n]=[n for n in d["nodes"] if n["kind"]=="expr" and n["path"]==["body",0,"value"]]
with open("options.request.json","x") as out:
    json.dump({"relation":"standard-edit-options","node_id":n["node_id"]},out)
PY
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" \
  --request-file options.request.json > options.json
python3 - <<'PY'
import json
q=json.load(open("options.json"))
assert q["operator_edit_supported"] and q["current_operator"]=="lt"
assert "le" in q["allowed_operators"]
r=q["request_template"]
r["new_operator"]="le"
print(r)
with open("edit.json","x") as out: json.dump(r,out)
PY
"$BIND" project source-local run --locator "$LOC" --local-pin "$PIN" \
  --args-text zero.args.bind > zero-before.json
"$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" \
  --request-file edit.json > preview.json
python3 - <<'PY'
import json
p=json.load(open("preview.json"))["preview"]
assert p["status"]=="checked_candidate_execution_pending"
assert p["change"]["preserved_node_identity"] and p["change"]["operand_order_unchanged"]
print(p["change"])
PY
```

这里只做了预览，尚未运行候选门禁或更新接受图。检查实际变更，明确同意练习中的零边界不再合法，再执行提交；如果业务并不希望这种改变就停止。

```bash
TOKEN="$(python3 -c 'import json;print(json.load(open("preview.json"))["preview"]["preview_token"])')"
"$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" \
  --request-file edit.json --preview-token "$TOKEN" --next-pin pin2.json > commit.json
NEWPIN="$D/pin2.json"
"$BIND" project source-local run --locator "$LOC" --local-pin "$NEWPIN" \
  --args-text zero.args.bind > zero-after.json
python3 - <<'PY'
import json
for f in ("zero-before.json","zero-after.json"):
    r=json.load(open(f))
    print(r["program"]["revision"],r["core"]["value"])
c=json.load(open("commit.json"))
assert c["committed"] and c["program"]["revision"]==2
assert len(c["gate"]["cases"])==7
assert all(x["actual_sha256"]==x["expected_sha256"] for x in c["gate"]["cases"])
PY
```

实际结果：版本 1 的批号 0 返回 Ok，版本 2 返回 Error/InvalidBatch。原七条规则仍然通过，正因为它们**没有覆盖零**。通过门禁不等于所有输入已证明。旧 Pin 的下一次查询/编辑会被拒绝为 E_STALE；重新查询当前图，再用新 Pin。实际测试还将当前 <= 换成 >=（操作码 ge），预览虽然成功，提交对原规则 update 执行时却返回 E_VALIDATOR，未推进版本，也未产生新 Pin。不要修改库或规则来让一个失败编辑通过。

AI 的日常流程就是：查稳定定义和节点 → 只提出必要修改 → 预览 → 由现有独立规则验证 → 接受或拒绝 → 使用最新 Pin。任意涉及业务要求变化的情况需独立审阅；不要将合成练习当真实授权，也不要假定任意图编辑或全部正式工具命令已经支持。旧单模块项目不需要迁移；新增多模块入口仅用于本地明确认证核心、纯库和独立规则。


## 提交前看清未覆盖的业务风险

不必等到提交后才发现错误。用这一教程原来的七条规则重新建一个合成练习，停在 revision 1 的预览之前。**不要对已推进到 revision 2 的旧 Pin 重放命令。** 确认当前图是原来的 `lt` 比较，按上文实际查询产生 `edit.json`，它要把 `lt` 改成 `le`。复制独立参考 `cases-zero.json`，然后：

```bash
cp "$TOOLS/examples/warehouse/cases-zero.json" .
"$BIND" project source-local impact --locator "$LOC" --local-pin "$PIN" \
  --request-file edit.json --cases-file cases-zero.json > impact.json
python3 - <<'PY2'
import json
r=json.load(open("impact.json"))
print(r["existing_gate"])
for p in r["probes"]:
    print(p["base"]["value"], p["candidate"]["value"], p["business_truth"])
print(r["coverage_of_other_inputs"], r["committed"])
PY2
```

实际公开本机路径已经得到：现有七条规则全部通过；额外输入 batch_id=0 原来返回 Ok（apple 4，lime 8），候选返回 Error/InvalidBatch；独立提供的预期仍然是 Ok，所以报告 CONFLICTS_WITH_SUPPLIED_REFERENCE，其他输入覆盖 UNKNOWN。未提交，没有更新 Pin。此处独立预期由一个单独的字典更新模型计算，并非猜测工具输出。

再新建另一个**独立合成练习**，将示例中的 `rules-with-zero.bind` 作为首次草案规则，阅读并明确同意其中的第八条独立零边界规则，再按前面步骤新建并重新查当前节点，产生同样的候选预览与提交请求。实测：原始八条规则通过；相同候选提交被 E_VALIDATOR 拒绝，未产生 pin2.json，原 revision 1 仍然可以运行，结果仍是 Ok。不要为了让真实项目通过而改它现有规则，也不要把一个探测案例当成全输入证明。

这是公开源码本机路线的有界叶节点/比较操作影响分析实证，不是任意图修改或正式安装所有锁定工程均支持的通用影响分析，也不是替用户作出业务批准。

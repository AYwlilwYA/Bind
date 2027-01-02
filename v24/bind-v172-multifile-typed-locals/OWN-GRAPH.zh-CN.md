# 从已有 Bind 对象图继续开发（本机源码版）

如果你已有一个 Bind 图，不要把它当普通 JSON 源码文件重写。Bind 会先核对已有对象图、你独立写下的业务规则与本机编译器，再建立一个新的独立项目；之后用稳定的定义、端口和节点编号做小修改。原始图文件保持不变。

本路线仅限目前支持的纯普通 Bind 图。它不会安装正式发行版、迁移旧项目、自动授权宿主接口、原生目标或外部库，也不会证明所有输入正确。真实的旧版母编译器示例包含 5 个自有源码包、118 个定义和 347 个端口；这些包都属于一个可编辑的程序图，不需要伪造库锁。

> 已从公开 Git 提交 `63f65a20fd6628565c36c6f118768e1e6154996b` 全新投影 V172 的 513 个精确源码文件，并复用此前实际本机构建的 V168 核心通过本路线 36 次命令：原门禁 3 条、3 个实际提交版本、12 次保存后运行。错误业务修改和过期版本均被实际拒绝，保留原有全部 19,792 个节点；一次插入只新增两个节点。这次不是重复全量构建新核心，也不是正式安装或全输入证明。

## 1. 准备本机编译器

使用完整的 Git 克隆，而不是 GitHub 下载的 ZIP。以下示例要求 Linux x86-64（Windows 可用合适的 WSL 环境）、实际 GCC/G++ 14.2、交互终端和至少 2 GiB 可用空间。不要复用已经运行过或含 Python 缓存的旧投影目录。以下四个工作目录必须是全新的。

```bash
export PYTHONDONTWRITEBYTECODE=1
git clone https://github.com/AYwlilwYA/Bind.git "$HOME/Bind-public"
REPO="$(realpath "$HOME/Bind-public")"
COREBUILD="$(realpath "$HOME")/bind-v168-learning"
BASE="$(realpath "$HOME")/bind-v169-learning"
LEARN="$(realpath "$HOME")/bind-v172-learning"
WORK="$(realpath "$HOME")/bind-own-example"

python3 -I -S -B "$REPO/v24/bind-v168-public-source-learning/projector.py" \
  --checkout "$REPO" --directory "$COREBUILD" --cc /usr/bin/gcc --cxx /usr/bin/g++
python3 -I -S -B "$REPO/v24/bind-v169-local-signature-recipe/projector.py" \
  --checkout "$REPO" --directory "$BASE" --materialize-only

OVERLAY_COMMIT="$(git -C "$REPO" log -1 --format=%H -- v24/bind-v172-multifile-typed-locals/current-v172-source-overlay)"
python3 -I -S -B "$REPO/v24/bind-v172-multifile-typed-locals/projector.py" \
  --checkout "$REPO" --base-projection "$BASE" \
  --overlay-commit "$OVERLAY_COMMIT" --directory "$LEARN"

BIND="$LEARN/source/bind-public-cli-release-v169-next/bind"
ATT="$COREBUILD/work/local-core/attestation.json"
mkdir "$WORK"
```

第一步编译成功后，会打印本机编译器 attestation.json 及其 SHA-256。确认它来自你刚刚执行的真实构建。下面提取的是该本机文件的摘要，不是从网络接收的别人提供的凭证。一定用绝对路径 `"$BIND"` 执行，不要在 Bash 调用裸命令 `bind`，它还有一个 Bash 内建同名命令。

## 2. 审查图和规则，建立新项目

```bash
GRAPH="$REPO/v24/bind-mother-compiler-maintenance/mother.bind-graph.json"
RULES="$REPO/v24/bind-mother-compiler-maintenance/baseline.rules.json"
ATT_SHA="$(sha256sum "$ATT" | cut -d' ' -f1)"

"$BIND" project source-local rules --policy "$RULES"

"$BIND" project source-local graph-plan \
  --graph-source "$GRAPH" --graph-policy "$RULES" \
  --attestation "$ATT" --attestation-sha256 "$ATT_SHA" \
  --review "$WORK/review.json" --directory "$WORK/program"
```

`graph-plan` 只审查，检查真实编译结果；它不创建项目或授予业务许可。先检查规则是不是你想要的行为。只有接受这些独立规则后，再执行：

```bash
REVIEW_SHA="$(sha256sum "$WORK/review.json" | cut -d' ' -f1)"
"$BIND" project source-local start --graph-review \
  --review "$WORK/review.json" --review-sha256 "$REVIEW_SHA" \
  --accept-reviewed-rules --directory "$WORK/program"

LOC="$WORK/program/locator.json"
PIN="$WORK/program/pin.json"
"$BIND" project source-local check --locator "$LOC" --local-pin "$PIN"
```

Bind 会创建 `program.sqlite`（自己的活体对象图）、`locator.json`（项目定位信息）和 `pin.json`（精确版本票据）。不要修改这些文件。原始图和独立规则的文件身份在审查和建项之间变化，甚至用相同内容替换文件，也会拒绝旧审查；重新审查才可继续。

## 3. 查询并运行，而不是重写图

```bash
printf '%s\n' '{"relation":"standard-project"}' > "$WORK/query.json"
"$BIND" project source-local query --locator "$LOC" \
  --local-pin "$PIN" --request-file "$WORK/query.json"

printf '%s\n' '{"profile":"invalid","source":{}}' > "$WORK/args.json"
"$BIND" project source-local run --locator "$LOC" --local-pin "$PIN" \
  --args-file "$WORK/args.json"
```

第一个命令展示程序规模，第二个用公开示例的独立规则测试一个错误输入。成功的运行返回编译器的可预期错误诊断，而不是 Bind 命令本身崩溃。这是实际程序的行为。

AI：先查询 `standard-project`，再查询目标 `standard-definition`、`standard-ports`、`standard-refs` 或 `node-list`；用 `node` 或 `standard-block` 获得稳定编号和指纹。只提交局部语义操作，不把整个母编译器 JSON 加载进上下文。现阶段本路线实际验证的修改包括 `standard_replace_leaf_v1`、`standard_statement_insert_v1`、`standard_port_display_reorder_v1`；其他路线不应自动猜测或套用。

## 4. 第一次小修改：调换显示端口顺序，不改变运行含义

下列脚本从实际查询自动获得稳定端口编号和定义指纹，不手改原始 JSON：

```bash
printf '%s\n' '{"relation":"standard-definition","definition_id":"Bind.Compiler@1::compile"}' > "$WORK/definition-query.json"
"$BIND" project source-local query --locator "$LOC" --local-pin "$PIN" \
  --request-file "$WORK/definition-query.json" > "$WORK/definition.json"

python3 - "$WORK/definition.json" "$WORK/edit.json" <<'PY'
import json, sys
with open(sys.argv[1]) as f:
    d = json.load(f)
assert d["ok"]
edit = {
    "op": "standard_port_display_reorder_v1",
    "definition_id": d["definition_id"],
    "expected_definition_sha": d["definition_sha256"],
    "port_display_order": list(reversed(d["source_object"]["port_display_order"])),
}
with open(sys.argv[2], "x") as f:
    json.dump(edit, f)
PY

"$BIND" project source-local preview --locator "$LOC" --local-pin "$PIN" \
  --request-file "$WORK/edit.json" > "$WORK/preview.json"
python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["preview"]["change"])' "$WORK/preview.json"
```

确认预览中的 `checked_ir_unchanged` 为 true 后，再提交。提交会运行原始独立规则并检查版本；预览通过不代表业务规则通过。

```bash
TOKEN="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["preview"]["preview_token"])' "$WORK/preview.json")"
"$BIND" project source-local commit --locator "$LOC" --local-pin "$PIN" \
  --request-file "$WORK/edit.json" --preview-token "$TOKEN" \
  --next-pin "$WORK/pin2.json"
PIN="$WORK/pin2.json"
```

成功后继续用新的 PIN。原来的 PIN 不再能修改当前项目；过期写入会返回 `E_STALE`。真实实验还通过原规则拦下了把 `sync` 改成 `invalid` 的错误修改（虽然类型检查通过，业务门禁仍返回 `E_VALIDATOR`），并使用原稳定 BlockID 成功插入一个本地声明，分配两个新节点，保留全部原始节点。

这些是有限的实际规则证据，不是全输入证明或大型语言生态成熟证明。若发生拒绝，不要重写整张图、删除旧票据或跳过规则。检查准确的错误，再查询当前状态，重新提出一个小修改。

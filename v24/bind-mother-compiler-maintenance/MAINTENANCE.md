# 用 Bind 维护 Bind 编译器：真实程序图

**入口：`mother.bind-graph.json` 是完整编译器程序图，不是需要手写或逐行改的 JSON 源文件。** 本例展示在 Bind 自己的图工作区中修改其历史母编译器，而不是用 Python 重写编译器。

## 这是什么？

这是公开历史 Wave4 母编译器的五个包：`Bind.Compiler`、`Bind.Compiler.Front`、`Bind.Compiler.Linker`、`Bind.Compiler.Sync`、`Bind.Compiler.Async`。共有 118 个源定义，347 个端口；当前入口可达的检查 IR 包含 115 个函数。编译入口 `Bind.Compiler@1::compile` 接收目标程序图和编译配置，返回目标 C++ 描述或明确的编译错误。

本次维护修复了 `Bind.Compiler.Front@1::check.prim` 对已知记录字段 `put` 的静态类型推导：更新一个字段后，其他字段仍然存在，更新字段具有新类型。两个过去错误接受的程序现在正常返回编译错误。原始历史母编译器包含两个旧式条件记录形状更新；在现代检查器下，先显式迁移了这两处局部绑定，没有修改核心类型规则，再做本次图编辑。详见 [SOURCE-CHANGE.json](SOURCE-CHANGE.json)。

## 1. 建立你自己的工作区

以下使用已经安装的、支持当前 Bind 0.1 **ordinary GraphMove** 路线的工具。实际验证使用 V169 Linux x86-64 安装工具包。这个例子的公开源码不是安装包，也尚未在公开源码本机学习工具链的同一完整五包入口独立验证。

在 Bash 中，`bind` 是 shell 的内建命令。请用 Bind 编译器入口的实际绝对路径（例如 `/path/to/toolkit/bind-public-cli-release-v169-next/bind`），不要直接执行裸的 `bind`。

```sh
BIND=/path/to/installed/toolkit/bind-public-cli-release-v169-next/bind
EXAMPLE=/path/to/Bind/v24/bind-mother-compiler-maintenance
mkdir my-mother-workspace
cd my-mother-workspace

"$BIND" project plan \
  --source "$EXAMPLE/mother.bind-graph.json" \
  --policy "$EXAMPLE/baseline.rules.json"
```

`plan` 只检查源图和独立规则，不创建工作区或批准任何内容。阅读 [baseline.rules.json](baseline.rules.json) 的三个测试规则：错误配置、访问已知记录不存在的字段、声明整数却返回文本。

只有你自己确认这些测试规则符合想要的行为后，才将上一步返回的 `policy_sha256` 填入下面命令。该规则哈希是规则身份，不是他人的批准或授权。

```sh
REVIEWED_SHA=填入你刚审核的policy_sha256
"$BIND" project start \
  --source "$EXAMPLE/mother.bind-graph.json" \
  --policy "$EXAMPLE/baseline.rules.json" \
  --approved-spec-sha256 "$REVIEWED_SHA" --edit-graph
```

成功后，`program.sqlite` 是受控的程序图，`workspace.json` 是工作区配置，`pin.json` 是当前接受版本的 ProgramPin。不要手动改数据库、Pin、规则哈希或导出的完整 JSON。新工作区从自己的 r1 开始，本文历史 r2 不是你的新工作区版本号。

## 2. 先查图，再改图

查函数定义时无需读完整程序。下面命令的实际结构与已验证的维护过程一致：

```sh
"$BIND" query --standard bind-0.1 \
  --workspace workspace.json --pin pin.json \
  --request '{"relation":"standard-definition","definition_id":"Bind.Compiler.Front@1::check.prim","max_bytes":65536}'

"$BIND" query --standard bind-0.1 \
  --workspace workspace.json --pin pin.json \
  --request '{"relation":"node-list","definition_id":"Bind.Compiler.Front@1::check.prim","cursor":0,"max_bytes":65536}'
```

第二条返回节点 ID、位置、哈希及下一页游标。沿 `next_cursor` 分页，在目标函数内找到所需块，再以自己的实际块 ID 查询：

```sh
"$BIND" query --standard bind-0.1 \
  --workspace workspace.json --pin pin.json \
  --request '{"relation":"standard-block","block_id":"替换为自己查询到的块ID","max_bytes":65536}'
```

这里的 ID 不是行号；新工作区的身份以实际查询为准，不复制其他工作区的 ID 或 Pin。

本次已完成的历史修复由原 `standard_statement_insert_v1` 真实完成：请求包含 `block_id`、`old_block_sha`、`previous_statement_id`、`next_statement_id`、`statement` 五个字段及操作名 `op`。修复片段的原名义表示已公开在 [record-put-refinement.named-statement.json](../bind-mother-record-put-research/record-put-refinement.named-statement.json)。当前导出的图已经包含这条修复，**不要再插入一次**。未来新增需求应先确定独立的预期行为，选择自己的当前节点，并生成与该节点身份、类型、端口一致的新请求。

普通预览和提交使用当前 Pin、一个局部请求，不改整张图：

```sh
# new-request.json 是你对当前图、当前节点拟定的局部图操作。
"$BIND" project preview --pin pin.json --request-file new-request.json

# 预览成功并人工审核修改后，填入这个预览实际返回的 token。
"$BIND" project commit --pin pin.json --request-file new-request.json \
  --preview-token "$REVIEWED_PREVIEW_TOKEN" --next-pin pin-next.json
```

`preview` 不等于业务通过。原提交操作会重新执行原独立 Gate、检查当前版本与预览是否一致；只有通过才更新图和生成新的 Pin 文件。以后用 `pin-next.json`，不覆盖老 Pin。若有拒绝或提交后 Pin 文件写失败，不盲目重试；先查询实际当前版本。

## 3. 运行你维护的编译器

直接运行已接受图的入口。下面只是传入编译器的数据，不是用 Python 写或编辑编译器。已有独立测试目标源和预期：[五个目标程序及独立预期](../bind-mother-record-put-research/cases/EXPECTATIONS.json)。

例如以已知记录字段不存在的目标程序为输入：

```sh
python3 - "$EXAMPLE/../bind-mother-record-put-research/cases/missing-field.json" <<'PY' > input.json
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    source = json.load(f)
print(json.dumps({"profile": "sync", "source": source}, ensure_ascii=False))
PY
"$BIND" project run --pin pin.json --args-file input.json
```

注意外层工具的 `ok` 与编译器返回值的 `core.value.ok` 不同：成功运行母编译器也可以正确拒绝无效的目标程序。此例的母编译器返回 `ok:false`、`code:E_REF`、`error:unknown record field`，并指出 `$/defs/example@1::f/body/1/value`。另一个 [wrong-return.json](../bind-mother-record-put-research/cases/wrong-return.json) 返回 `E_TYPE`、`return type mismatch`。三个合法目标 [add-field](../bind-mother-record-put-research/cases/add-field.json)、[preserve-field](../bind-mother-record-put-research/cases/preserve-field.json)、[replace-type](../bind-mother-record-put-research/cases/replace-type.json) 返回 `ok:true`、`kind:cpp` 的完整编译产物描述。

## 4. 实际验证结果与边界

- 原始三个独立规则在迁移后、修复候选和正式提交中均实际通过。
- 修复前五个独立目标中三个正常、两个错判为可编译；修复候选五个全部匹配独立预期。源码执行与独立检查 IR 的完整最终返回值一致。
- 真实提交后再次运行五个目标，以及历史合法程序。三个合法目标的完整编译描述未变，历史合法程序的完整描述哈希与旧公开记录完全一致；两个非法目标给出预期的精确错误。
- 历史工作区原 19,731 个节点身份原样保留，新增 61 个节点，无删除，原版本作为历史完整保留。旧 Pin 再执行被 `E_STALE` 拒绝。
- 此次证明了真实历史 Bind 母编译器的一个实际功能修复与受控图维护闭环。四个已选目标已实际 Linux AMD64 原生运行，见 [NATIVE-TARGETS.md](NATIVE-TARGETS.md)。没有证明整个现代编译器已自举、任意输入均正确、完整因果流程或整个语言成熟。公开源码阶段、正式安装工具链和本机学习工具是不同的能力范围。

历史来源：公开 Git `3422b25868323474e83e22895dacc75061d6859e`；已公开独立修复研究 `956fb55d0dd16e81df6ecf5cf0b51186e97ebad6`。本目录只提供公开来源派生的程序图和未批准示例规则，不包含任何工作区数据库、Pin、预览令牌、审批回执或密钥。

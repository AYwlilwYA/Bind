# 一个真实普通工程：四处修改同时提交
这个合成收货对账例有39个定义、7个现有版本锁依赖、25条独立业务输入/期望。
我们只改变统计函数内部的组织顺序，不改变外部业务结果。原先请求 P50、P95，
内部排列 [5000,9500]，报告用索引0、1读取。现在希望 P95 放前面，同时报告
P50 从索引1取、P95从索引0取。任何一半修改单独提交会产生错误业务值；
因此必须一次提交四处准确的修改。

## 1. 建立练习工程
`app.json` 是从合成练习图导出的普通包，不是历史权威；
`practice-rule-draft.json` 仅为供独立复核的25项规则草稿，不是原审批。
没有包含数据库、旧 ProgramPin、账号数据或已批准权限。

以下用 Linux 工具包中当前 V102 的 bind 入口。将 KIT 和 BIND 设为你的
实际安装目录和入口路径，EX 为本目录。准备七个已安装的精确库，不会联网：

```sh
python3 "$EX/prepare_local.py" --kit "$KIT" --library-dir ./exercise-library
```

先阅读规则草稿的输入、期望值与 SHA。**自己确认这就是本次新合成工程的规则后**
才把刚打印的 SHA 作为 RULE_SHA，明确传给初始化；没有自动批准。

```sh
"$BIND" init --standard bind-0.1 --atomic-leaf-batch \
  --workspace workspace.json --database project.sqlite \
  --package "$EX/app.json" --package-entry reconcile \
  --library-dir ./exercise-library --library-lock "$EX/expected.lock.json" \
  --policy "$EX/practice-rule-draft.json" --approved-spec-sha256 "$RULE_SHA" > init.json
python3 -c 'import json;print(json.dumps(json.load(open("init.json"))["program"]))' > pin.json
```

## 2. 看四处原来的图
当前示例精确源码下的四个稳定节点分别为 N8111、N8112、N8067、N8070。
若源码不是完全一样，请按当前节点/路径查询，不要猜或沿用其他工程的 ID。

```sh
"$BIND" query --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request '{"relation":"node","node_id":"N8111"}'
```

依次查询四个节点，核对原值分别为 5000、9500、0、1 及原 node_sha。
编辑是同一 ProgramPin 下2–8个明确的不同 i64 字面值，不是自动猜测业务。
用实际查询中的旧 SHA 构造 request.json：

```json
{
  "op": "standard_replace_leaves_v1",
  "program": {"...":"填入 pin.json 的完整对象"},
  "edits": [
    {"node_id":"N8111","old_node_sha":"实际查询SHA","value":{"op":"const","value":9500}},
    {"node_id":"N8112","old_node_sha":"实际查询SHA","value":{"op":"const","value":5000}},
    {"node_id":"N8067","old_node_sha":"实际查询SHA","value":{"op":"const","value":1}},
    {"node_id":"N8070","old_node_sha":"实际查询SHA","value":{"op":"const","value":0}}
  ]
}
```

## 3. 预览并由原独立 Gate 决定
```sh
"$BIND" preview --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request-file request.json > preview.json
```

预览仅静态检查，完整请求和四处差异由自己核对；它并不表示业务已通过。
明确决定提交后，从 preview.json 的 preview.preview_token 拿到 TOKEN，再提交：

```sh
"$BIND" commit --standard bind-0.1 --workspace workspace.json --pin pin.json \
  --request-file request.json --preview-token "$TOKEN" > commit.json
```

成功后新 commit.json 中的 program 是新 Pin。完整原25规则被重新实际运行；
旧工程没有被迁移。两个错误的半套修改都可以通过静态预览，但提交被原 Rule Gate
拒绝，原 head 不动。不允许执行未授权代码、忽略过期 Pin、用重复 ID 操作、
自动合并冲突或任意替换复杂表达式。当前原子批量编辑为明确的新工程工具选项，
仍是 Bind 0.1；旧工程原版本保留。本范围原生编译尚未独立验证，不承诺支持。

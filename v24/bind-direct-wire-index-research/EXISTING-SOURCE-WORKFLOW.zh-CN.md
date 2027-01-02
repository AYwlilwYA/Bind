# 明确选择已有的索引优化源码（独立研究入口）

**不是默认 `bindlang` 工具集，也不是正式安装。** 稳定的 `current`
和 `current-flow` 继续使用原工具与原工程。不得把旧项目的 Pin、
Store 或批准记录传给新工具。这里只运行新的源代码项目；不是原生
机器码性能或完整语言成熟度证明。

已有独立候选源码时，可以不创建新的 learning descriptor，先使用只读
`open-flow-index-source-standalone.py`。它读取并核对固定公开 Git 源对象、
原 current-flow 的真实 tool-info、522 个源文件及其模式、93 个精确变化、
原本地 Core attestation、原 builder 与候选 CLI。它不会创建或接受工程、
不会写收据、不会增加权限。任意不确定、来源不符、目录重叠都拒绝。

## 1. 验证你明确选择的源码

需要先按原公开工具流程获得原 current-flow 和真实本地 Core，再按
[独立源码投影说明](SOURCE-CANDIDATE.zh-CN.md) 在独立正常目录生成、验证
精确候选。已公开的原 `project-source.py` 保持不变。若投影保护拒绝，
请停止；不得跳过、改写系统文件、伪造学习收据或直接修改已装工具。
本轮环境对新投影的目录保护拒绝仍未解决，所以不宣称统一 setup 可用。

以下使用用户自己已有的三个明确绝对目录：

```bash
export PYTHONDONTWRITEBYTECODE=1
REPO=/absolute/path/to/public-Bind-checkout
BASE=/absolute/path/to/current-flow-learning
SOURCE=/absolute/path/to/verified-independent-index-source
python3 -I -S -B "$REPO/v24/bind-toolsets/open-flow-index-source-standalone.py" \
  --checkout "$REPO" --base-learning "$BASE" \
  --candidate-source "$SOURCE" > verified-source-info.json
```

必须收到 `ok: true`、`mode: existing_verified_source` 和
`toolset_registered: false`。源 aggregate 必须为
`4631a1163289a439f4855f8c97ad6a5a76ed867024a265d1d3f2a457e49d5bf7`，
CLI SHA 必须为
`296876e4435fb80e870f51c17ef9e271cdc43145ef14815635000653558b4f97`。
从真实输出读取 CLI、attestation、attestation SHA、library_dir：
不使用 PATH 下可能冲突的 Bash 内建 `bind`。

```bash
C=$(python3 -c 'import json;print(json.load(open("verified-source-info.json"))["bind_executable"])')
A=$(python3 -c 'import json;print(json.load(open("verified-source-info.json"))["attestation"])')
AS=$(python3 -c 'import json;print(json.load(open("verified-source-info.json"))["attestation_sha256"])')
L=$(python3 -c 'import json;print(json.load(open("verified-source-info.json"))["library_dir"])')
```

## 2. 零基础可试的新工程

在独立、正常可写的新工作目录中创建 (不要覆盖既有工程)：

```text
# main.bind
def main(x: i64) -> i64:
    if x < 0:
        return 0
    return x
```

```text
# rules.bind: 独立输入/期望结果，不从程序结果反推
case("negative", x=-9, expected=0)
case("zero", x=0, expected=0)
case("positive", x=17, expected=17)
```

```bash
"$C" project source-local plan --text-source "$PWD/main.bind" \
  --rules-text "$PWD/rules.bind" --attestation "$A" \
  --attestation-sha256 "$AS" --library-dir "$L" \
  --review "$PWD/review.json" --directory "$PWD/project" > plan.json
```

阅读 plan 中全部独立规则；plan 不创建 Store、不批准规则。
仅在你确认这三条确实符合你的需求后，使用 plan 自己生成的
`start_command`（或者以实际 review SHA、同一个全新目录调用 start）：

```bash
RS=$(sha256sum review.json | cut -d' ' -f1)
"$C" project source-local start --review "$PWD/review.json" \
  --review-sha256 "$RS" --accept-reviewed-rules --directory "$PWD/project"
printf '%s\n' 'args(x=23)' > args.bind
"$C" project source-local run --locator "$PWD/project/locator.json" \
  --local-pin "$PWD/project/pin.json" --args-text "$PWD/args.bind"
```

输入 23 返回 23。程序主体为已接受对象图，不是原文本草案。
Gate 将独立规则全部通过后才建立 revision 1。文字只用于起盘和阅读。

## 3. 图节点修改，不重写文件

查询当前图中的小于运算，读取发现的稳定节点身份和摘要：

```bash
printf '%s\n' '{"relation":"standard-find-expression","definition_id":"App.Local@1::main","match":{"op":"prim","name":"lt"}}' > find.json
"$C" project source-local query --locator "$PWD/project/locator.json" \
  --local-pin "$PWD/project/pin.json" --request-file "$PWD/find.json" > found.json
python3 - <<'PYTHON'
import json
d=json.load(open("found.json"))
n=d["matches"][0]["direct_primitive_argument_nodes"][1]
assert d["matches"][0]["value"]["args"][1] == {"op":"const","value":0}
json.dump({"op":"standard_replace_leaf_v1","node_id":n["node_id"],
           "old_node_sha":n["node_sha"],"value":{"op":"const","value":1}},
          open("edit.json","w"))
PYTHON
"$C" project source-local preview --locator "$PWD/project/locator.json" \
  --local-pin "$PWD/project/pin.json" --request-file "$PWD/edit.json" > preview.json
```

阅读 preview 并自主决定是否接受。注意 `value` 是完整的常量表达式，
不能只写裸数字（实际拒绝过错误裸数字，E_EDIT）。
明确接受后使用实际预览 token：

```bash
TOKEN=$(python3 -c 'import json;print(json.load(open("preview.json"))["preview"]["preview_token"])')
"$C" project source-local commit --locator "$PWD/project/locator.json" \
  --local-pin "$PWD/project/pin.json" --request-file "$PWD/edit.json" \
  --preview-token "$TOKEN" --next-pin "$PWD/pin2.json"
"$C" project source-local run --locator "$PWD/project/locator.json" \
  --local-pin "$PWD/pin2.json" --args-text "$PWD/args.bind"
```

Gate 全部通过后产生 revision 2；旧 Pin 不可当作当前 Pin，使用会
真实返回 E_STALE。不能因此认为三条规则覆盖所有输入。

## 实际验证范围

上述小程序从新目录起盘：真实 plan、start、run、图 query、preview、
commit 和新的 run 都已完成；三条独立规则 r1/r2 皆通过，原 Core 独立
IR 检查成功。N5 是本次实际查到的稳定节点，例子动态读取它，不写死 ID。
原坏请求 E_EDIT、旧 Pin E_STALE 保留。读入口针对原根假冒新源的控制
返回 E_EXISTING_INDEX_SOURCE；真实 read-only info 返回的 CLI 重新
run，全部 JSON 与 r2 第一次执行逐字相同。不是统一注册工具证明；
需要新投影 setup 的独立版本仍 HOLD，也不自动迁移原用户工程。

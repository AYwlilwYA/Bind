# Bind V176：不用先猜测试输入，找出尚未走过的完整分支组合

程序图是主体。即使每条 if 的真、假都测试过，也可能从未测试过它们的某种组合。Bind 根据当前接受图的已检查 IR 推导路径，在你给的输入范围内搜索一个尚未实际走过的完整分支序列。找到见证后，分别执行原图和独立 IR，核对真实发生的分支、步骤及调用生命周期。它不会根据程序输出反推业务真值，更不会批准自己的输入或修改程序。

**版本边界：** 这是以已公开 V174 精确本机源码投影为基底、拥有普通 source-local CLI 真实入口的增量；不是 V176 正式安装包，不包含其他并行研究分支或 GUI 增量。实际复用此前真正编译验证过的本机核心，97 个构建输入保持原样；没有重建核心或获得正式/宿主/原生权限。 已从实际公开提交 `eaa3010c5a048e99808cc727da87e0105c509f4e` 的 Git 对象全新投影，核验 514 个源文件及两份公共库、10 个公开示例文件，实际重新通过 9 次普通 CLI 操作，4 条原独立规则、32 次求解查询及新完整路径的 Source/IR 复验；原图及规则未改。

## 1. 得到可执行本机入口

先按 [V174 本机开发入口](../bind-v174-explicit-site-signature/README.zh-CN.md) 得到精确 V174 投影及真实本机核心的构建证明。原有精确匹配的核心可以复用。以下使用绝对路径：REPO 为完整公开 Git 克隆，V174 为精确旧投影，V176 为尚不存在的新目录，ATT 为真实本机构建的 attestation.json，ROOT 为已有练习父目录。不得以虚构安装清单或核心证明代替。

```bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
# 固定为已实际公开 Git 复验的精确提交。
PUBLISHED_V176_COMMIT=eaa3010c5a048e99808cc727da87e0105c509f4e
python3 -I -S -B "$REPO/v24/bind-v176-source-local-branch/projector.py" \
  --checkout "$REPO" --base-projection "$V174" \
  --overlay-commit "$PUBLISHED_V176_COMMIT" --directory "$V176"
BIND="$V176/source/bind-public-cli-release-v169-next/bind"
test -x "$BIND"; test -f "$ATT"
```

投影器逐文件核验旧 513 / 新 514 文件的 SHA、模式、总摘要及两个原公共库。它不会生成正式安装清单、伪造权限或从网上自动下载对象。未包含 V176 源码提交时不能执行该投影。

## 2. 新手：开一个独立的六模块报价图

此例不是源码文件重写练习，而是由稳定图管理的六模块、八函数结算程序：会员优惠、数量优惠、配送、优惠券、税、金额结算。本例的可读源码及独立规则附在 [examples/checkout](examples/checkout/)；初始图由原语法读入、原稳定图分配和逆投影核验后生成。初次练习直接用附带的初始图，**不须手写 JSON**。它们是合成案例的未接受输入，不包含旧 Store、Pin、批准标记或真实业务数据。

```bash
D="$ROOT/Bind-branch-practice"
mkdir "$D"
cd "$D"
EXAMPLE="$REPO/v24/bind-v176-source-local-branch/examples/checkout"
cat "$EXAMPLE/rules.bind"
ASHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
"$BIND" project source-local graph-plan \
  --graph-source "$EXAMPLE/initial-graph.json" \
  --graph-policy "$EXAMPLE/independent-rules.json" \
  --attestation "$ATT" --attestation-sha256 "$ASHA" \
  --review "$D/review.json" --directory "$D/project" > "$D/plan.json"
H="$(python3 -B -c 'import json; x=json.load(open("plan.json")); assert x["ok"] and not x["approval_granted"] and not x["workspace_created"]; print(x["review_sha256"])')"
test "$H" = "$(sha256sum "$D/review.json" | cut -d' ' -f1)"
```

你先独立阅读四条业务规则：会员/数量/优惠券减免、配送费、数量相关税。合成练习四个预期为 106、312、199、119。确认后才接受，不要让程序把自己输出当规则。

```bash
"$BIND" project source-local start --graph-review \
  --review "$D/review.json" --review-sha256 "$H" \
  --accept-reviewed-rules --directory "$D/project" > "$D/start.json"
APP="$D/project"
PIN="$APP/pin.json"
```

已有正常 local project 直接使用实际当前 APP、locator 和当前 PIN，不要重新拼初始图。现阶段探索器只接纳原模型支持的纯标量无环 checked IR schema1；锁定多库/大型有环图或其它 IR 会明确拒绝，不是自动降级绕过。

## 3. 先看实际图分支，再提供独立目标

```bash
"$BIND" project source-local branch --locator "$APP/locator.json" \
  --local-pin "$PIN" --output "$D/catalog" > "$D/catalog.json"
python3 -I -S -B "$EXAMPLE/make-request.py" \
  "$D/catalog.json" "$D/path.request.json"
"$BIND" project source-local branch --locator "$APP/locator.json" \
  --local-pin "$PIN" --request-file "$D/path.request.json" \
  --searches 1 --output "$D/exploration" > "$D/exploration.json"
```

catalog 返回当前真实 DefID、NodeID、节点指纹及 checked PC；助手使用它定位，而不是猜 ID。上述请求构造器只针对这份示例，分支预期来自独立业务规则，不读程序输出。它选择的目标为 `{"mode":"unobserved_complete_branch_path"}`；也支持原来指定具体分支真或假的目标。一般工程由开发者提供每个根形参的明确范围和独立参考（可无匹配参考，但不能声称业务正确）。

```bash
python3 -B - <<'PY'
import json,collections
r=json.load(open('exploration.json'))
print(r['prediction']['status'])
print(collections.Counter(x['status'] for x in r['prediction']['model_path_classes']))
w=r['new_witness']
if w:
    print(w['args'],w['actual_value'],w['independent_reference']['status'],w['approval'])
print(r['branch_sequence_coverage'])
PY
```

真实测试中，48 个完整路径模型类别：4 个与原四条业务规则的真实执行相符，12 个为预测可达但尚未执行，20 个为枚举公式在给定范围内 UNSAT，12 个因预算不足保持 UNKNOWN。实际选择的新输入为 qty=2、tier=1、zone=1、coupon=true，返回 204，70 步，原图与独立 IR 完整生命周期一致。它发现了 1 个新的完整分支组合，即使没有发现任何新的单分支边。新见证没有对应独立业务规则，因此仍为 `UNKNOWN_MISSING_INDEPENDENT_REFERENCE`、`REQUIRED_NOT_APPROVED`。原 r1、业务规则、SQLite 和本机核心原样不变。

## 4. 什么不是证明

- `--searches 0` 不作求解见证；只有 catalog 不执行程序。
- `--trace-limit 1` 导致真实证据不完整时返回 UNKNOWN；过期 Pin 返回 E_STALE，不会修改项目。
- 最多 8 个已链接函数、16 处分支、8 个独立案例、32 次求解查询、64 类路径；最多 1 个新见证/次。仅原检查支持的纯标量、无环、无宿主导入范围。
- 预测与实际覆盖不是一回事。模型公式 UNSAT 只针对已枚举完整正常返回路径和所给范围，不是全输入或任意前缀不可达证明；超出预算的路径仍 UNKNOWN。
- 原图与独立 IR 一致，不能证明业务目标本身正确；应把新的业务判断独立给出、完成原门禁审阅之后再接受。此命令只读，不自动修改图、批准见证或扩充权限。

与之前的隔离组合探索不同，本页使用实际正常 `project source-local branch` 入口，已在五函数案例及上述八函数案例真实运行；尚不等于正式安装中已集成或完整语言任意程序均支持。

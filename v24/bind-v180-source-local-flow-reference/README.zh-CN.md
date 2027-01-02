# Bind 本机流程对齐：结果一样，也可能流程错误

程序图不是业务规则本身。开发者独立给出“必须调用什么、调用几次、哪步必须先返回”，Bind 在当前已接受的图上执行原始程序和独立 checked IR，核对实际生命周期、稳定调用点和目标的差异；它不从实现反推目标，也不自动修复、批准或提交。

此功能先在基于真公开 V178 统一源码的独立本机候选实际验证，随后从真公开 V179 数值关系工具提交 `7974aa942373e3f7d02bccff80080fc026f23675` 重新投影并合成这一累计 V180 候选（517 个精确源文件）。G06 流程比较 16 次、保留的 G04 数值关系 26 次普通工具操作均重新真实复验，原分支组合探索和原 Studio 只读构造器也真实通过。 已从实际公开 Git 提交 `61bbfedbc34303156fb592cf34b28336afa37c0c` 全新投影，独立核验 517 个源文件和原 97 个实际核心构建输入。实际从 Git 对象还原本页全部 12 个公开示例文件，使用公开请求生成器，重新完整通过 16 次流程比较及 26 次保留的数值关系操作；真实本机 Core/规则/原工作区未被替换，公开源投影的原 Studio 只读构造器也通过。尚不等于完整正式安装包。它调用原锁定项目的现有检查器与解释器、现有流程目录和观察器，不改变 Bind 0.1 底层，不要求额外 profile，不使用正式固定核心或伪造安装清单。当前准确范围是正常的 **本机锁定 app，checked IR schema5**，包括真实跨模块及原锁定库边界。暂不支持无锁 own-graph 的本命令或任意异步/动态调用等超出原生命周期模型的情形。独立业务目标不在批准的数值规则内自动生长。

## 1. 准备统一源码与两个独立练习项目

按[当前累计 V180 一命令学习入口](../../LEARN.zh-CN.md)完成 setup；如果已有真实 V180 学习目录，不要再构建。在完整仓库根目录运行以下命令，或直接沿用[根工作台教程](../../STUDIO.zh-CN.md)已核验的 BIND、ATT、LIB（LIB 即下方 LIBRARY_DIR）。同一学习工具已实际跑通原七模块双库 Gate15、6条独立流程目标。

```bash
REPO="$(pwd -P)"
LEARN="$HOME/BindLearn180"  # 改为实际成功的学习目录
INFO="$(python3 -I -S -B learn.py --directory "$LEARN" tool-info)"
field() {
  printf '%s' "$INFO" | python3 -B -c 'import json,sys; x=json.load(sys.stdin); assert x["ok"] and not x["official_install"] and not x["authority_granted"]; print(x[sys.argv[1]])' "$1"
}
BIND="$(field bind_executable)"
ATT="$(field attestation)"
LIBRARY_DIR="$(field library_dir)"
ROOT="$LEARN"
EXAMPLE="$REPO/v24/bind-v180-source-local-flow-reference/examples/warehouse"
test -x "$BIND" && test -f "$ATT" && test -d "$LIBRARY_DIR"
```

Bash 内置 bind 不是编译器；失败先检查真实工具信息，不猜路径或继续重建。

### 建立两个独立练习项目

现有独立数值关系观察与本页调用流程比较是两个功能：`relation` 比较独立的输入/结果数值关系，`flow` 比较独立的调用发生、必须或禁止经过、调用先后。两者使用各自独立明确的参考，不能从实现自动生成正确答案。

这份自制合成仓库有 7 个模块、两个真实公共库 `Bind.Data.Index@1`、`Bind.Data.MapPatch@1`，15 条独立数值规则。两个示例仅交换三个纯检查函数的调用次序：good 先检查库存，再检查权限、审计；bad 则先检查权限、审计，最后检查库存。它们返回的 15 个结果完全相同。流程要求由 independent-flow-intent.json 独立写出，不由程序输出生成。

以下 BIND 是已经具有 `project source-local flow` 的统一**实际本机源码 CLI**，ATT 是真实本机构建的 attestation.json，LIBRARY_DIR 是来自相同真实投影的两份公共库目录，EXAMPLE 是本页同目录 `examples/warehouse`，ROOT 为已有普通练习目录。这些需是实际绝对路径；不能用旧正式工作区或其他 Core 的证明代替。

```bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
D="$ROOT/Bind-independent-flow-practice"
mkdir "$D" "$D/good" "$D/bad" "$D/evidence"
for MODE in good bad; do
  for FILE in access_policy app audit_policy catalog modules orders reservation rules stock_policy; do
    cp "$EXAMPLE/$FILE.bind" "$D/$MODE/$FILE.bind"
  done
done
cp "$EXAMPLE/app.good.bind" "$D/good/app.bind"
cat "$EXAMPLE/rules.bind"
cat "$EXAMPLE/independent-flow-intent.json"
AT_SHA="$(sha256sum "$ATT" | cut -d' ' -f1)"
for MODE in good bad; do
  W="$D/$MODE"
  "$BIND" project source-local plan --module-manifest "$W/modules.bind" \
    --rules-text "$W/rules.bind" --library-dir "$LIBRARY_DIR" \
    --attestation "$ATT" --attestation-sha256 "$AT_SHA" \
    --review "$W/review.json" --directory "$W/project" > "$W/plan.json"
done
```

先检查两个实际 review、两份相同的独立数据规则与各自调用顺序。你正在接受**本练习的数值测试规则**，不是批准流程目标，也不是授权真实库存或支付业务。确认这些合成规则后，才执行：

```bash
for MODE in good bad; do
  W="$D/$MODE"
  H="$(python3 -B -c 'import json,sys; p=json.load(open(sys.argv[1])); assert p["ok"] and not p["approval_granted"] and not p["workspace_created"]; print(p["review_sha256"])' "$W/plan.json")"
  test "$H" = "$(sha256sum "$W/review.json" | cut -d' ' -f1)"
  "$BIND" project source-local start --module-review --review "$W/review.json" \
    --review-sha256 "$H" --accept-reviewed-rules --directory "$W/project" > "$W/start.json"
done
```

已有真实本机锁定工程不重建、不复制数据库。直接使用其正常 locator 与实际当前 Pin。

## 2. 先查当前图，再给独立目标

```bash
for MODE in good bad; do
  APP="$D/$MODE/project"
  "$BIND" project source-local flow --locator "$APP/locator.json" \
    --local-pin "$APP/pin.json" --output "$D/evidence/$MODE-catalog" > "$D/evidence/$MODE-catalog.json"
  python3 -I -S -B "$EXAMPLE/make-request.py" "$D/evidence/$MODE-catalog.json" \
    "$EXAMPLE/independent-flow-intent.json" "$D/evidence/$MODE-request.json"
  H="$(sha256sum "$D/evidence/$MODE-request.json" | cut -d' ' -f1)"
  "$BIND" project source-local flow --locator "$APP/locator.json" \
    --local-pin "$APP/pin.json" --request-file "$D/evidence/$MODE-request.json" \
    --request-sha256 "$H" --output "$D/evidence/$MODE-result" > "$D/evidence/$MODE-result.json"
done
```

目录命令只做原实际静态检查/翻译和独立 IR 检查，不执行程序。AI 使用返回的稳定 NodeID、节点指纹、DefID、调用关系、真实模块名、checked PC，而不凭文本出现位置猜节点。示例请求生成器将**独立写出的流程要求**绑定到当前目录，同时保留当前实际指纹；不同图应分别查目录，不能复用旧节点指纹。它不读取程序运行结果。

请求字段为原现有 `bind.standard-locked-call-flow-reference-v1`，每条 `case_id` 对应当前原数值规则之一：

- occurrence: 当前精确 `node_id` 与 `node_sha256`，外部明确期望 `count`（0 表示该路径不应出现该调用）。
- relation: `from` 与 `to` 为单次出现的两个稳定调用点，`kind` 固定为 `same_direct_parent_return_before_activation`（同一直接父调用中前者必须返回才允许后者启动）。
- 目标存在但观察不足时 UNKNOWN，不当成冲突或通过。没有独立流程目标时仅返回 STATIC_CATALOG_ONLY。

## 3. 读结果

```bash
python3 -B - "$D/evidence" <<'PY'
import json,sys
from pathlib import Path
d=Path(sys.argv[1])
for m in ('good','bad'):
    r=json.loads((d/(m+'-result.json')).read_bytes())
    print(m,r['status'])
    for c in r['actual_cases']:
        print(c['case_id'],c['status'],c['retained_events'])
        for q in c.get('relation_reference',[]):
            if q['status']!='MATCH':
                print(q['kind'],q.get('left_return_seq'),q.get('right_activation_seq'),q['status'])
PY
```

实际 16 次普通本机 CLI 操作通过：两个新项目各 15 条数值 Gate 均通过且值全部一致；两张独立图各有 28 个静态 app/锁定库调用锚点。六个独立流程案例 good 全 MATCH、bad 全 CONFLICT。两份完整源/IR 分别真实执行并逐事件相同，单图每路保留 225 个真实事件。good 库存检查在事件3返回、权限在事件4启动；bad 库存检查在事件7才返回，而权限已在事件2启动。这不是数值错误，却是给定业务顺序的真实冲突。

拒绝控制同样实际验证：截断到 1 个 trace 事件返回 UNKNOWN，过期 Pin 和错误锚点 E_STALE，错误参考文件 SHA E_PIN，含 repair 字段 E_INPUT。原两个 r1 Store、Pin、独立数值规则及真正本机核心不变。既有 branch 组合探索也真实复验通过。原 Studio 只读构造器身份 guard 通过，不代表 GUI 渲染或正式安装已更新。

## 4. 当前范围和局限

- 仅原 LocalProfile 正常锁定 app，原固定依赖关系保持，纯 synchronous checked schema5；app 的原直接调用与到锁定库的边界可见，锁定库内部不是此 app 的目标。
- 最多 8 个独立案例，每个最多 32 个 occurrence、32 个 relation；同一调用点计数上限 1024，原 checked 目录最多 512 个函数及 25,000 条指令，至多 16,384 个 trace 事件、5,000,000 步预算。实际范围由原模型检查决定；其他路径不被自动视为通过或不可达。
- 调用次数、同父先后关系不是数据因果或业务值全路径证明。本命令不推导新规则、不批准、不修复、不提交、不授宿主或原生权限。

## 附录：历史 V179 → V180 独立源码投影核验（非当前入门步骤）

使用真实公开 V179 本机源码投影，是之前统一 V178 的直接后继，并已包含原 `relation` 数值关系观察功能。以下例子继续只用一套 BIND：如果你已有真实 V179 投影、此前真正构建过并验证的本机 Core/attestation，使用新公开投影器从固定 Git 对象精确增加本页六个源码文件；尚未包含此功能的旧 `learn.py` 默认入口不能假装已更新。首次需要真实本机构建请遵循上面的统一公开学习流程。

```bash
# REPO：完整公开 Git 克隆；V179：真实精确旧投影；V180：不存在的新目录。
PUBLISHED_V180_COMMIT=61bbfedbc34303156fb592cf34b28336afa37c0c
python3 -I -S -B "$REPO/v24/bind-v180-source-local-flow-reference/project-current-source.py" \
  --checkout "$REPO" --base-projection "$V179" \
  --overlay-commit "$PUBLISHED_V180_COMMIT" --directory "$V180"
export BIND="$V180/source/bind-public-cli-release-v169-next/bind"
export LIBRARY_DIR="$V180/work/libraries"
```

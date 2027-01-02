# Bind 0.1：非相邻调用次序不一致时，先诊断、再审查有限修复候选

**源码预览，非正式安装/提交权限。** 本页只开放在现有 source-local 普通图中寻找、检查一个有界非相邻纯调用移动的独立候选。V186 正式工具的原相邻 preview/flow-commit、普通提交、Pin/CAS、业务 Gate 和非空 WAL 限制均不改变。本页不宣称自动修复任意程序、不改核心规则或新增语言原语；不能依此获得正式提交授权。

## 例子：保险报价

独立业务目标是先判断承保资格，再判断年龄资格、地区许可、风险。四个纯检查都返回布尔值，随后业务按其结果决定拒绝或计算报价，真实使用 Index 库费率表。输入中地区许可已由外部明确定义为布尔值（这只是合成示例的接口边界）。

实际图错误顺序：年龄资格 → 地区许可 → 风险 → 承保资格。所有数值结果依然正确，但独立目标要求承保先于年龄、年龄先于地区许可、地区许可先于风险。图操作使用已有稳定 BlockID/StatementID 与目标间隙，不编辑源码文件或数据库。

有限候选族只有保留原图和两种端点移动。移承保至年龄之前符合三条顺序约束；移年龄至承保之后不再符合年龄先于地区许可。只给第一条关系时，两种都符合，必须 UNKNOWN，不猜业务目标。

原安全规则复用 [V174 非相邻移动](../bind-v174-nonadjacent-flow-repair/README.zh-CN.md)，完整复用已有源码及依赖锚点：同一块，一个既有新建局部绑定，跨越 2–7 个其他无副作用、checked IR 可认定总纯直线标量调用，只有形式参数或同型字面量作为输入；验证所有跨越调用及词法绑定、稳定身份、精确逆操作。任何局部依赖、可能异常、短路/动态控制、未知调用、副作用或其他无法证明的变化拒绝。不是任意安全排序，也不证明所有输入等价。

## 复现一：从公开源码新建独立学习目录

先从 [V183 公开学习说明](../bind-v183-source-local-reviewed-order-commit/README.zh-CN.md) 获取**未改动的**公开 V183 520 个源码投影和真实本机构建 Core/attestation；原 V186 正式安装不需要也不能被覆盖。下面使用独立公开 Git checkout 的绝对路径与不存在的目标目录。此投影精确复用 V174 源码，只为局部 CLI 实验：不包含正式安装的 authority、Core、attestation、私有数据库、Pin 或收据，不提供此新投影的 Studio/GUI 能力。不要使用其中原 Studio 的旧身份校验。

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
REPO=/path/to/public/Bind
V183=/path/to/original-v183-projection
NEW=/path/to/new-nonadjacent-projection
V187="$REPO/v24/bind-v187-source-local-nonadjacent"
python3 -I -S -B "$V187/project-nonadjacent-source.py" \
  --repo "$REPO" --base-projection "$V183" --directory "$NEW"
BIND="$NEW/source/bind-public-cli-release-v169-next/bind"
test -x "$BIND"
```

投影器检查整个 V183 源集合，并逐个校验六个实际改变/新增的路径：五份更新源码在本目录，复用的第六份来自原 V174 公共源码路径。严格 SHA 绑定、全部原图组件及公共库保持；521 个源码文件的聚合摘要必须完全一致。参见 [SOURCE-MAP.json](SOURCE-MAP.json)。正式工具与公开源码学习工具不能混用，Bash 裸 `bind` 也是内建命令，使用实际绝对路径 `"$BIND"`。

## 复现二：先看独立意图、再接受新合成程序的数值规则

```sh
# APP 与 EVIDENCE 为两个现在不存在的新目录。
APP=/path/to/new-insurance-example
EVIDENCE=/path/to/new-flow-evidence
ATT=/path/to/actual-local-core/attestation.json
mkdir "$APP" "$EVIDENCE"
cp "$V187/examples/safe-external-license/"*.bind "$V187/examples/safe-external-license/independent-intent.json" "$APP/"
"$BIND" project source-local plan --module-manifest "$APP/modules.bind" \
  --rules-text "$APP/rules.bind" --library-dir "$NEW/work/libraries" \
  --attestation "$ATT" --attestation-sha256 "$(sha256sum "$ATT"|cut -d' ' -f1)" \
  --review "$APP/review.json" --directory "$APP/project" >"$EVIDENCE/plan.json"
```

阅读独立意图和十二条实际数值规则。**只有愿意接受这份独立合成项目规则时**，用明确审查得到的实际摘要开始：

```sh
H=$(sha256sum "$APP/review.json"|cut -d' ' -f1)
"$BIND" project source-local start --module-review --review "$APP/review.json" \
  --review-sha256 "$H" --accept-reviewed-rules --directory "$APP/project" >"$EVIDENCE/start.json"
"$BIND" project source-local flow --locator "$APP/project/locator.json" \
  --local-pin "$APP/project/pin.json" --output "$EVIDENCE/catalog" >"$EVIDENCE/catalog.json"
python3 -I -S -B "$V187/make-request.py" "$EVIDENCE/catalog.json" \
  "$APP/independent-intent.json" "$EVIDENCE/request.json"
R=$(sha256sum "$EVIDENCE/request.json"|cut -d' ' -f1)
"$BIND" project source-local flow --locator "$APP/project/locator.json" \
  --local-pin "$APP/project/pin.json" --request-file "$EVIDENCE/request.json" \
  --request-sha256 "$R" --propose-order --output "$EVIDENCE/proposal" >"$EVIDENCE/proposal.json"
```

查看 `proposal.json` 的 `status`、`actual_cases`、`order_repair`：程序当前 CONFLICT，两个移动候选分别 MATCH/CONFLICT，只有一个提案。查看其原请求、候选源和 checked IR 摘要，以及两个候选各自完整原 Gate 结果与新增独立过程报告。明确审查是否确实只移动已存在正确语义的语句且保留业务规则；此审查**仅允许再次只读复验**，不接受新 Pin 或授权写入。

可以手工记录已核读的当前 Pin、独立目标原始摘要、候选源/IR/Gate/preview 摘要，然后执行完全相同命令，仅把输出目录和输出文件换成新的 `replay`，新增实际证据。应逐项比对原候选及复验候选/过程摘要、所有原12条规则与独立目标一致，原r1、原 policy、图和 Pin 不变。现有普通 preview 或相邻 flow-commit 仍不能执行此非相邻候选，**不要从输出复制源对象直接重写图或伪造审批**。

## 复现三：歧义或未证明安全时不要修改程序

增加 `--ambiguous` 参数让请求只包含第一条独立关系，用新的请求和输出路径执行同一流程命令。两个端点均 MATCH，结果 UNKNOWN，无唯一候选。

另复制 `examples/unsafe-short-circuit` 到完全独立的新工程来执行同样的 plan/start/catalog/flow。这个独立项目自行计算地区数值区间的双比较短路，现有安全检查不能认为该被跨越调用为总纯直线 checked IR，必须 UNKNOWN；即便独立目标指出真实次序冲突也不能把它直接改简单作为旧业务修复。

## 实际有限证据

- 两个独立合成项目各七模块、真实 Index@1、12 条结果 Gate，分别保留各自 r1。原 V186 在短路场景四个实际独立流程均 CONFLICT，既有相邻移动不支持；新候选也明确拒绝跨越不受支持的短路计算。
- 安全外部布尔许可项目的原数值 Gate12 全通过，四种独立流程（正常报价、未成年、许可拒绝、多条件拒绝）全部 CONFLICT，Source/checked IR 真实完整匹配。两端点各实际重跑原12条规则，只有一种四例均 MATCH。原/候选实际结果逐一相同，获胜候选80个实际生命周期事件，233个稳定身份全保留、12个节点位置变动、0新增/退役、逆操作严格相同。
- 独立审查后在新的证据目录重新完整执行，候选和四个实际过程摘要一致。歧义实际两个 MATCH、UNKNOWN；明确申请普通相邻 review 被 E_SCOPE 拒绝，错误目标 SHA 被 E_PIN 拒绝，两个原 Store、Pin、policy 与目标保持字节不变。
- 此能力只产生经重新验证的 detached proposal，未接受任何新非相邻图版本、未支持生产自动提交、未改变非空 WAL 的观察和提交限制。旧相邻 proposal/commit 路线仅原有范围，静态安全与有限实际 Gate 不等于任意输入证明。语言的 G06/G08 仍属部分实现。

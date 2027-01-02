# 原始纯值依赖分离：JSON Pointer、MergePatch 与精确定点 Decimal 新版本

原 Pointer@1 与 MergePatch@1 各只有一个 Std@9::json.encode 外部调用，原 Decimal.Fixed@2 只有一个 Std@9::text.parse_i64 外部调用，两函数均无其它调用依赖。原 Std@9 全80定义中含混合状态/动态调用，原始公开文件562313B又超过公开候选512KiB读取上限。原 source-local 检查完整绑定图，不能把 selected-entry effect0 当整包纯准入。保留原门禁及旧包、旧锁，新增独立版本：

| 新坐标 | 接口 |
|---|---|
| Bind.Std.Pure.Values@1 | 原 json.encode 和 text.parse_i64 两个完整定义，无其它库依赖 |
| Bind.JSON.Pointer@2 | @1 的原 tokens、select、select_many |
| Bind.JSON.MergePatch@2 | @1 的原 apply |
| Bind.Decimal.Fixed@3 | @2 的原九API |

Pure.Values 的原函数、签名、整个 body 原样复制，不冒充原 Std9。三个新调用方仅改自身 version 和一个外部调用的 package/version 并重绑到新纯依赖，其余 exports、签名、局部 helper、常量及错误合同不改。build-libraries.py 验原公开 raw SHA、原两helper定义SHA、预期新canonical SHA；逆变换恢复原对象。旧 Std9、Pointer@1、MergePatch@1、Decimal@1/@2 与旧锁不改，旧13目录不自动进入这批源码。没有新 Core/profile、宿主权限、安装、业务自动批准。

## 一、确切普通 V37 路由

首次原 package-lock 默认选 V19 SHA5ffbc426…，旧Decimal@2和新@3 的 parse 都真实 E_LIBRARY_LOCK，底层 E_OP unknown activation break。不是新库破坏，也不能为了让旧Core通过删 break。后续显式使用原本合法的正式 V37 core 参数和 named run：

```bash
"$BIND" package-lock --package "$LIB/Bind.Decimal.Fixed@3.json" \
  --package-entry parse --library-dir "$LIB" --output "$NEW/decimal.lock.json" \
  --core "$V37_CORE" --core-sha256 72505742891ee17969691164a8c8d711dd17690e85184164daa7f55d9fc9f6c8
"$BIND" run --package "$LIB/Bind.Decimal.Fixed@3.json" --package-entry parse \
  --library-dir "$LIB" --library-lock "$NEW/decimal.lock.json" \
  --language-profile pure-typed-exits-v37 --args '{"text":"19.95","scale":2}'
```

BIND 是实际正式 V186 外部命令，V37_CORE 在同发行树的 bind-v37-flow-fix/bind-core-flow-fix，LIB 是外部本地库目录中确切新文件，NEW 是新练习目录；不要使用 Bash 内建 bind、猜测 core 或更改旧工程批准。真实结果 Ok {scale:2,units:1995}。未宣称修复 V19 break。

实际显式 V37：原普通 package-lock/check + 原 Core source-check、translate、独立 check-ir，旧/新 Source/IR 15导出105独立预设案例、420真实执行，全部值和旧/新 ticks 相同。当前521/522共用的 attested Core SHA5799c3b6dd7eceedf05dccba62e07274b53b18f45157607bb8a62f3d87613a01 再用确切同 source bundle 每个入口独立 checker/IR、旧/新实际 Source/IR，同15导出105案例420真实执行完全匹配。旧 mixed Std9 的 selected-entry direct 对照不是其整 source-local 批准。

make-matrix.py 使用原公开 Pointer/Merge 独立 oracle、整数与有理数参考生成预设 expected-matrix.json；verify-matrix.py 和 verify-current-core-matrix.py 使用真实原工具执行。覆盖两个helper的 MIN/MAX、溢出、非法 byte offset、JSON值编码；Pointer root/escape/index/错误/多查询、MergePatch 嵌套删除替换与容量，Decimal 9 API、舍入、精确拒绝、最终溢出、除零。105是实际有限矩阵，不声称所有历史测试和所有输入数学证明。

## 二、真实普通合成工程

两个独立三模块程序：

- examples-json-order：真正的通用 MergePatch 合并文档，原 JSON.Validate 对订单字段约束，再按请求给出的通用 Pointer 投影任意允许的子值（含编码转义键、数组、根）。保留原 JSON 有界子集和错误。
- examples-invoice：合并订单并原结构校验，用通用 Pointer 取单价、数量、折扣；Schema 类型边界，Decimal 解析、数量乘积、显式两位 HalfEven 折扣、减法、格式化。它是纯合成业务，不触发实际收费或财务批准。

先按 [当前学习工具](../bind-current-learning/README.zh-CN.md) 准备实际核验的521/522本机源码工具和 attestation。使用它返回的真实 BIND、ATT、ASHA，另在安装外新目录放确切库源码。HERE 为本研究目录；ORIGINAL_SCHEMA、ORIGINAL_VALIDATE 指向原公开/真实安装未变的 Bind.JSON.Schema@1 和 Bind.JSON.Validate@1。

```bash
mkdir "$NEW" "$NEW/libraries"
cp "$HERE/library/"*.json "$NEW/libraries/"
cp "$ORIGINAL_SCHEMA" "$ORIGINAL_VALIDATE" "$NEW/libraries/"
DEMO="$HERE/examples-invoice"
cp "$DEMO/"*.bind "$NEW/"
"$BIND" project source-local plan --module-manifest "$NEW/modules.bind" \
  --rules-text "$NEW/rules.bind" --library-dir "$NEW/libraries" \
  --attestation "$ATT" --attestation-sha256 "$ASHA" --review "$NEW/review.json" \
  --directory "$NEW/project" > "$NEW/plan.json"
```

真实原 planner 自动发现 invoice 六库（纯Values/Pointer@2/MergePatch@2/Decimal@3/原Schema/Validate）；JSON order 五库，无 Decimal。不存在 mixed Std@9。两例 library.lock.json 是实际原计划 complete_lock 的精确内容供审核。plan 不审批、不建 Store、不运行。

阅读独立 rules.bind 和 review.json。仅在明确接受这份新合成规则时（不是实际订单批准）：

```bash
REVIEW_SHA="$(python3 -I -S -B -c 'import json,sys;d=json.load(open(sys.argv[1]));assert d["ok"] and not d["approval_granted"] and not d["workspace_created"] and not d["business_accepted"];print(d["review_sha256"])' "$NEW/plan.json")"
test "$REVIEW_SHA" = "$(sha256sum "$NEW/review.json" | cut -d' ' -f1)"
"$BIND" project source-local start --module-review --review "$NEW/review.json" \
  --review-sha256 "$REVIEW_SHA" --accept-reviewed-rules --directory "$NEW/project"
printf '%s\n' '{"document":"{\"unit_price\":\"19.95\",\"quantity\":3,\"discount\":\"0.100\"}","patch":"{\"quantity\":5}"}' > "$NEW/args.json"
"$BIND" project source-local run --locator "$NEW/project/locator.json" \
  --local-pin "$NEW/project/pin.json" --args-file "$NEW/args.json"
```

预期折后总额文本 89.77（99.75减9.98，明确 HalfEven）。 注意：同样是 HalfEven，先舍入整单折扣、最后才舍入总额、逐件舍入折扣是三种不同业务意图。例如单价 19.95、数量 5、折扣 10% 时，三种独立算术预期分别为 89.77、89.78、89.75。另取 0.15×2 和 0.05×2，三种预期分别为 0.27/0.27/0.26、0.09/0.09/0.10。原已接受发票图保留不动，三组真实运行匹配第一种；后两种数值是独立参考算术，并非已运行两个替代图。完整 JSON 文档由原 JSON 值产生。JSON order 的 document、patch、pointer 参数亦见其独立规则。

实际521、522均建立独立新 Store：JSON order 各19 Gate、19 保存Pin、19 独立 IR 值/ticks全匹配；invoice 各18 Gate、18 保存Pin、18 独立 IR 全匹配。两路线独立完整验证摘要一致。521 JSON order 修改稳定量上限100→1、invoice 价格scale2→3 均为真实结构 preview 通过但原独立 Gate E_VALIDATOR，旧 Pin、Store等四文件SHA不变，未生成新Pin。

此处没有生产业务批准、全输入证明、宿主能力扩张、跨平台或本批原生验证。它是经过实际验证的可选源码候选，后续同一根 bindlang 统一库入口已经接入精确17候选，521/522以完整六库 invoice 真实双计划核对原锁一致；仍须显式选择所有确切坐标、独立审查业务规则。旧13及其锁保持。参见[统一入口说明](../bind-toolsets/README.zh-CN.md)。

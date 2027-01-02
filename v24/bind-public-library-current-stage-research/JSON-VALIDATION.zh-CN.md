# 公开 JSON 结构校验与固定字段更新（可选已有库组合）

本页是 [当前公开库入口](README.zh-CN.md) 的进一步候选名单。原11个坐标、catalog.json、catalog-foundations.json、旧 legacy 六候选及各自锁完全不改。新 catalog-json-validation.json 的公开固定来源为 9fbd02b…，仅增加两个已公开、真实 V186 安装中的原有纯库坐标：

| 原坐标 | 常用入口 | 直接源码依赖 |
|---|---|---|
| Bind.JSON.Schema@1 | parse、as_bool、as_i64、as_text、field_path、index_path 等 | 无 |
| Bind.JSON.Validate@1 | validate（显式结构规则） | Bind.JSON.Schema@1 |

四个前提：保持原库字节和版本；使用确切真实已核验的521或522本机源码工具；显式选择这两个可选坐标；由真实原 planner 发现并锁定依赖。没有加入新的底层语义、profile、宿主权限、默认安装或语言包身份。本页的可选目录不代替正式 installed catalogue。根 `./bindlang` 的 current/current-flow 库查找与准备现已绑定这份固定13名单；旧 legacy 仍用原六名单。可直接按[统一版本及库入口](../bind-toolsets/README.zh-CN.md)使用 `libraries find Bind.JSON.Validate@1` 与明确坐标的 `libraries prepare`，下列底层精确原路径也保留。

## 1. 查库和准备

按 [当前学习入口](../bind-current-learning/README.zh-CN.md) 准备自己的真实本机学习根，或者使用经过原工具证据核验的当前源码工具。以下是实际521路线（522的同一两库闭包也已实际核验）。在完整公开 Git 仓库根目录：

```bash
REPO="$PWD"
TOOL="$REPO/v24/bind-public-library-current-stage-research/public-libraries-current.py"
CATALOG="$REPO/v24/bind-public-library-current-stage-research/catalog-json-validation.json"
CATALOG_SHA=72636e05dc166154ab20517acc22d186ec977316892ad407d8e7ef4d0e547c24
python3 -I -S -B "$TOOL" --repo "$REPO" --manifest "$CATALOG" \
  --manifest-sha256 "$CATALOG_SHA" find 'Bind.JSON.Validate@1'
```

可查询另一坐标 Bind.JSON.Schema@1、具体出口或原11个坐标。查找只验证公开 Git blob/原始/规范化内容及已声明出口，不授任何权限。

```bash
LEARN="$HOME/BindCurrent-New"
INFO="$(python3 -I -S -B "$REPO/v24/bind-current-learning/learn-current.py" --directory "$LEARN" tool-info)"
field() {
  printf '%s' "$INFO" | python3 -I -S -B -c 'import json,sys; d=json.load(sys.stdin); assert d["ok"] and not d["official_install"] and not d["authority_granted"]; print(d[sys.argv[1]])' "$1"
}
BIND="$(field bind_executable)"
ATT="$(field attestation)"
ASHA="$(field attestation_sha256)"
DEMO="$REPO/v24/bind-public-library-current-stage-research/examples-json-validation"
OUT="$HOME/BindConfigPrepared" # 不存在的新外部目录
python3 -I -S -B "$TOOL" --repo "$REPO" --manifest "$CATALOG" \
  --manifest-sha256 "$CATALOG_SHA" prepare \
  --bind "$BIND" --attestation "$ATT" --attestation-sha256 "$ASHA" \
  --module-manifest "$DEMO/modules.bind" --rules-text "$DEMO/rules.bind" \
  --require-coordinate 'Bind.JSON.Schema@1' \
  --require-coordinate 'Bind.JSON.Validate@1' \
  --output "$OUT"
```

工具只复制明确候选文件，将真正语义依赖发现交给原 source-local plan；再用该次 complete_lock 的确切依赖做原显式锁计划。二次13字段一致才写 prepared.json。最终目录只包含这两个确切原库，未选择的旧11或其它候选不进入锁。两个新可选坐标不默认进入旧项目候选。prepare 不创建 Store、不接受规则、不执行程序。

## 2. 一个完整的小型业务：校验配置并更新固定端口字段

输入是配置 JSON 字符串和显式新 port。程序原 Validate 业务规则检查 name 为1..128个 UTF-8 字节的文字、已有 port 为1..65535的整数；另独立检查新 port 的范围。验证通过后，用原 JSON.Schema.as_i64对已知 /port 字段取出类型明确的旧值，使用现有 Core get/put/json_text 定向替换 port，再使用同一原 Validate 检查修改后的 JSON 才返回。

例如，输入 {"name":"service","port":8080,"debug":false} 与新端口8443，输出 Ok 包含旧端口8080、新端口8443和更新后的 JSON 文字 {"debug":false,"name":"service","port":8443}。其他字段、嵌套结构及 Unicode 内容按原 JSON 值语义保留；不保证输入空白或键序的原字节排列。畸形 JSON、缺字段、错类型、无效端口、空或过长 name 等返回明确业务错误，无部分更新。本例只修改一个固定字段，不是通用 JSON Pointer、Merge Patch 或任意 JSON 更新库；不是写真实配置文件、网络端口或宿主权限。

阅读最终 review.json 与 rules.bind。只在你明确接受这份合成练习的独立规则后执行：

```bash
REVIEW_SHA="$(python3 -I -S -B -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["ok"] and not d["approval_granted"] and not d["business_accepted"] and not d["workspace_created"]; print(d["review_sha256"])' "$OUT/prepared.json")"
test "$REVIEW_SHA" = "$(sha256sum "$OUT/review.json" | cut -d' ' -f1)"
"$BIND" project source-local start --module-review --review "$OUT/review.json" \
  --review-sha256 "$REVIEW_SHA" --accept-reviewed-rules --directory "$OUT/accepted"
printf '%s\n' '{"document":"{\"name\":\"service\",\"port\":8080,\"debug\":false}","proposed_port":8443}' > "$OUT/args.json"
"$BIND" project source-local run --locator "$OUT/accepted/locator.json" \
  --local-pin "$OUT/accepted/pin.json" --args-file "$OUT/args.json"
```

独立 make-rules.py 只生成先定的业务预期（Python JSON 标准库和值规则），不是 Bind 运行时；真实图由原工具产生/检查/执行。程序主体仍是已接受对象图和当前 Pin，不应直接修改数据库或以普通文本文件替代图。

## 3. 实际验证与暂不能加入的真实闭包

在当前522和521两条真实源码路线均使用同一个三模块例子及独立19规则；521借扩展名单完成两次原 plan，锁只含 Schema+Validate。两路线实际 source、policy、checked IR 和完整锁一致，各自建立不同新 Store，Gate 19/19；范围包含6个成功、13个明确业务错误。真实521及522各自19次保存 Pin 和19次独立 checked IR 同值同 tick，两路完整验证摘要完全一致，各自 Store 四文件 SHA 不变。原11候选行/原库字节/旧锁不变。

**暂不能把通用 Pointer、MergePatch 或 Decimal.Fixed 作为这条当前 source-local 工程入口的已验证候选。** 原 V186 installed catalogue 中它们及完整 Std@9 确实存在，原始字节和公开 Git blob 匹配。真实安装的普通 selected-entry 执行也分别通过：Pointer 读取 /port=8080，MergePatch 得到 {"a":5}，Decimal.Fixed@2 的19.95乘5得到 units9975/scale2，三个实际 effect_mask 均为0。它们不是不存在或函数坏了。

但原源码的完整依赖不等于仅选定入口：Pointer、MergePatch均依赖 Schema+Std@9，Decimal.Fixed@2依赖Std@9；Std@9 本身是 mixed 包，有 closure/invoke/alloc/read/write/now，原始公开文件562313字节，超过目前公开候选验证器的单文件512KiB上限（规范化大小小并不代表可以换掉原文件）。实际直接使用原完整库目录的当前522普通 source-local 多模块 plan 被原准入拒绝 E_SCOPE: source-local dynamic callable or host operation not admitted。最早真实探针因模块只有 use 或规则字面写法被 E_TEXT 拒绝，修正只改变草案形态和布尔字面拼写、保留独立预期；最终真实范围拒绝仍保留。没有放宽大小、全图动态调用/host 限制、改 Core、重写旧 Std9 或偷换 canonical 身份。

若未来要让这些完整业务入口也覆盖当前源码工作流，应单独审查精确锁不变的真实 checked 可达闭包及效果/动态调用边界（或真正版本化的纯依赖包）；还需审查精确公开大文件的读取边界。不应把整体 mixed 包自动提升批准范围，也不能以当前普通 selected-entry 成功替代真实工作区 Gate/Pin 证明。本次候选只加入已真正通过两路线的 Schema 和 Validate。

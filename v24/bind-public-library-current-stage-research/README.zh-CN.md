# 公开库的查找和准备：可选 Unicode 字面替换库 + 当前学习工具

这个独立入口延续 [原公开库准备教程](../bind-public-library-stage-research/README.zh-CN.md)，不会替换它、旧学习入口或已接受工程。原候选名单六个坐标（原 CSV 示例实际选择五库，Index 未被选择）及其 Git 文件、原始/规范化 SHA、锁保持不变。新名单在公开提交 `472a7d5886ddf21ceeaf9f98d6c77f8b159a3138` 中仅新增已公开的 `Bind.Text.Literal@1`，参见 [新库教程](../bind-text-literal-replace-library-research/README.zh-CN.md)。这是七个有限的**可用公开源码候选**，不是默认安装标准库目录、在线包管理器或正式收录。没有联网下载、权限授予或更新已有文件。

工具通过原已发布候选验证器（相同源码 SHA、同一 schema 与公开 Git blob 规则）核实清单。这个新入口的 prepare 仅面向真实已核验的当前 **521 文件公开本机源码工具**，固定实际 CLI SHA；不会把原工具的 V180 CLI pin 改掉。它额外允许普通的多模块文本草案文件，真实语义依赖发现依旧由原 Bind source-local plan 完成。旧 V180 helper 和原 catalog.json 仍可独立照旧使用。新库不进入任何旧学习工程；即使向新工具传扩展名单，仍要显式指定新库才把它放入隔离候选目录。

## 1. 按名字查库

在完整公开 Git 仓库根目录（已有固定提交对象，不自动下载）：

```bash
REPO="$PWD"
TOOL="$REPO/v24/bind-public-library-current-stage-research/public-libraries-current.py"
CATALOG="$REPO/v24/bind-public-library-current-stage-research/catalog.json"
CATALOG_SHA=1ea04ec84df6831a8a8f991ca3d4acbc0ccba67df59c6c8b3ddab3117f0bcbe8
python3 -I -S -B "$TOOL" --repo "$REPO" --manifest "$CATALOG" \
  --manifest-sha256 "$CATALOG_SHA" find 'Bind.Text.Literal@1'
```

返回的一条公开元数据显示函数出口 `replace_all`、确切来源路径和摘要。也可查 `Bind.Sequence@1`、`gather`、CSV 等旧候选。只匹配名称/出口，不代表任何代码已经接受、执行或可用于全部平台。

## 2. 为一个新三模块程序把两个库准备好

先按 [当前学习工具](../bind-current-learning/README.zh-CN.md) 准备一个真实学习目录。不要把下面的变量指向正式安装、假的 attestation 或 Bash 内建 bind。以下取值只读取已通过验证的本机工具信息，不会执行工具输出中的任何命令字符串：

```bash
LEARN="$HOME/BindCurrent-New"
ENTRY="$REPO/v24/bind-current-learning/learn-current.py"
INFO="$(python3 -I -S -B "$ENTRY" --directory "$LEARN" tool-info)"
field() {
  printf '%s' "$INFO" | python3 -I -S -B -c 'import json,sys; d=json.load(sys.stdin); assert d["ok"] and not d["official_install"] and not d["authority_granted"]; print(d[sys.argv[1]])' "$1"
}
BIND="$(field bind_executable)"
ATT="$(field attestation)"
ASHA="$(field attestation_sha256)"
DEMO="$REPO/v24/bind-text-literal-replace-library-research/examples"
OUT="$HOME/BindLabelsPrepared"   # 不存在的新路径
python3 -I -S -B "$TOOL" --repo "$REPO" --manifest "$CATALOG" \
  --manifest-sha256 "$CATALOG_SHA" prepare \
  --bind "$BIND" --attestation "$ATT" --attestation-sha256 "$ASHA" \
  --module-manifest "$DEMO/modules.bind" --rules-text "$DEMO/rules.bind" \
  --require-coordinate 'Bind.Text.Literal@1' \
  --require-coordinate 'Bind.Data.Index@1' --output "$OUT"
```

这个命令复制 literal module(name, file.bind) 的草案及独立规则到新目录，**不会运行这些文本**，也不会自行解析语义依赖。真实原无锁规划会自动形成源码中的 use 依赖闭包；本例只选择：

- Bind.Data.Index@1
- Bind.Text.Literal@1

工具只将实际被选择的库放进最终 libraries/，依照原 complete_lock 创建 lock.json，然后让完全相同的真实原 plan 带显式锁重验。两次 source/policy/checked IR/lock/原 Core/模块映射等13项一致才写 prepared.json。其余旧候选不会进入最终 libraries/；候选目录不是正式使用目录。
正常成功返回 ok:true，同时 approval_granted、business_accepted、workspace_created、runtime_execution、host_granted、official_install 均 false。最初的 discovery-review.json 只是诊断材料；下一步只读取最终的 review.json。prepare 不自动接受你朋友的规则、不会自动开始工程，也不会修改 PROG 数据库。

目前为了安全复制，支持最多16个简单 `module("name","file.bind")` 声明，模块源都在清单旁、使用不同普通 .bind 文件名；拒绝目录跳转、路径别名及非简单清单。不执行 manifest 中的 Python。每个草案文件最多128KiB，模块草案总量最多512KiB。这只是本准备工具的边界，不是整个 Bind 的模块或工程容量。

## 3. 先审独立规则，再明确新建

这是公开合成订单标签例子，独立 rules.bind 的26条规则中包括中文/emoji 符号、非重叠替换、空 needle 拒绝、输入/输出/匹配容量、重复/缺失规则等。Unicode 标量不是视觉字素簇；读者若把待替换内容视为视觉字素，不能据此误认为广义 Unicode 替换已解决。

先打开新目录中的 rules.bind 和最终 review.json。只在你亲自接受这些合成规则时，执行：

```bash
REVIEW_SHA="$(python3 -I -S -B -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["ok"] and not d["approval_granted"] and not d["business_accepted"] and not d["workspace_created"]; print(d["review_sha256"])' "$OUT/prepared.json")"
test "$REVIEW_SHA" = "$(sha256sum "$OUT/review.json" | cut -d' ' -f1)"
"$BIND" project source-local start --module-review --review "$OUT/review.json" \
  --review-sha256 "$REVIEW_SHA" --accept-reviewed-rules --directory "$OUT/accepted"
printf '%s\n' '{"rows":[{"key":"待审","value":"已复核"}],"label":"订单#待审🙂/待审","marker":"待审","max_matches":10,"max_output_scalars":100}' > "$OUT/args.json"
"$BIND" project source-local run --locator "$OUT/accepted/locator.json" \
  --local-pin "$OUT/accepted/pin.json" --args-file "$OUT/args.json"
```

这是显式建立新合成工程，真实程序主体由已接受图和当前 Pin 表示；返回值里的 core.value 为 `{"case":"Ok","value":{"count":2,"text":"订单#已复核🙂/已复核"}}`。不表示真实订单或生产日志批准。后续编辑已有工程，必须通过真实当前 Pin 和原查询/预览/提交门禁，不直接改 SQL 数据库或把文本当程序主体。

## 4. 旧 CSV 路径和明确拒绝

原单文本项目仍可用同一个新候选名单准备，但不传新库坐标：

```bash
CSV="$REPO/v24/bind-csv-pure-local-research/examples"
CSV_OUT="$HOME/BindCsvCurrentPrepared"
python3 -I -S -B "$TOOL" --repo "$REPO" --manifest "$CATALOG" \
  --manifest-sha256 "$CATALOG_SHA" prepare \
  --bind "$BIND" --attestation "$ATT" --attestation-sha256 "$ASHA" \
  --text-source "$CSV/main.bind" --rules-text "$CSV/rules.bind" \
  --require-coordinate 'Bind.CSV.Batch.Portable@2' \
  --require-coordinate 'Bind.Sequence@1' --output "$CSV_OUT"
```

这条仍选择原 Bytes/CSV Batch/CSV Stream/Sequence/UTF8 五个库，原 Index 不进入最终目录；新 Literal 不会进入候选或最终目录。上一次 V180 的真实五库准备输出与本次当前工具的五个库原始字节、lock 文件完全相同。单文本项目如后续接受，依旧用其原 single-file start，不能混成 module-review。

实测还包括：
- 同一新三模块草案未明确要求 Literal 时，原计划因找不到该库根文件拒绝 E_INPUT，未生成最终锁/Store。
- 按确切锁准备后修改新库的一处常量但仍使用旧锁，原实际 planner 拒绝 E_LIBRARY_LOCK，没有 review/Store。
- 已有输出目录不能覆盖；显式名单哈希不一致时拒绝 E_PIN；不从网络猜测库或版本。

实际521真实工具上，扩展名单的新库查找、旧库查找的精确元数据、两次原计划和最终锁、原26 Gate独立合成规则通过，保存 Pin 运行与独立 checked IR 复验均通过。旧库路径和实际旧准备/工程文件保持不变。这个状态仍仅是可选公开源码准备工具；没有新语言 Core/profile、权威 catalogue 写入、默认升级、正式安装或跨平台承诺。

[常用日期、统计、MapPatch、浮点位表示及Unicode](EXTENDED-VALUES.zh-CN.md)：同一原公共库工具新增显式可选21项目录，旧17及默认不变，真实find验证；14个原521/Core包执行实测，Unicode通过原明确锁单独可用但未进入21项，未放宽单库容量。新21目录独立双plan仍待实际复验。

[21目录真实两库规划](UNIFIED-PLAN.zh-CN.md) 已实际核验 MapPatch@2/Stats.Integer@1 自动及显式双计划的12个字段，一致且未创建Store。[Unicode.Scalar@2](../bind-unicode-scalar-pure-v2/README.zh-CN.md) 将唯一旧解码器依赖换为逐字段同定义的Bytes.Pure，旧@1/512KiB不变；真实34包执行通过，22统一目录尚须公开Git固定源核验。

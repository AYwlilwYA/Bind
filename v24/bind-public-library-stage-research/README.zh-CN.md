# 按公开库坐标查找、为新项目准备库和精确锁

使用多个库时，不再需要自己找并复制每个依赖。本可选小工具从一份明确来源的公开候选名单中找库，再让原 Bind 规划器决定真正需要哪些包。

这里不是正式标准库目录，不是在线包管理服务，不安装任何东西，也不会接受业务规则。已有的本机学习目录、旧程序图、库坐标和权限都不改。适用于已经真实准备好的公开 V180 本机工具；不假定其他 CLI 版本兼容。

## 1. 查库

按 [零基础教程](../../LEARN.zh-CN.md) 准备真实现有 V180 本机学习工具（保持原构建要求及 2 GiB 下限）。在完整 Git 克隆的仓库根目录运行：

~~~bash
TOOL="$PWD/v24/bind-public-library-stage-research/public-libraries.py"
CATALOG="$PWD/v24/bind-public-library-stage-research/catalog.json"
CATALOG_SHA=95aec5f8f893a936acd7c2822cb8b7d5c6048d8f0b813167aa1e1cba6bffda82
python3 -B "$TOOL" --repo "$PWD" --manifest "$CATALOG" \
  --manifest-sha256 "$CATALOG_SHA" find 'Bind.CSV.Batch.Portable@2'
~~~

会显示精确坐标、公开来源、原始和规范化内容 SHA，以及已声明出口 parse。也可搜索部分坐标或出口名称，如 csv、gather。只查询这份明确候选名单的六份库，不是全仓库目录或准入证明。名单固定于公开 Git 提交 32b888b5… 的真实源码，不会从网络下载或猜测最新版本。manifest SHA 是明确来源选择，不是安装授权或业务审批。如果本机没有这个 Git 提交及其对象，工具会拒绝；按普通 Git 方法取得完整公开仓库，别改摘要绕过。

## 2. 准备新项目（原 Bind 自动发现依赖）

取得自己的实际工具路径：

~~~bash
LEARN="$HOME/BindLearn180"  # 改为第一课真正成功的学习目录
INFO="$(python3 -I -S -B learn.py --directory "$LEARN" tool-info)"
field() {
  printf '%s' "$INFO" | python3 -B -c 'import json,sys; x=json.load(sys.stdin); assert x["ok"] and not x["official_install"] and not x["authority_granted"]; print(x[sys.argv[1]])' "$1"
}
BIND="$(field bind_executable)"
ATTESTATION="$(field attestation)"
ATTESTATION_SHA="$(field attestation_sha256)"
test -x "$BIND" && test -f "$ATTESTATION"
~~~

从返回值设置三个变量：外部 Bind 工具的实际绝对路径 BIND、本机核心证明文件 ATTESTATION，以及该证明的确切 SHA-256 ATTESTATION_SHA。不要把 Bash 内建 bind 当作编译器。

以下选用已公开的同一个 CSV 订单示例，也可以替换为自己的新 main.bind 和独立 rules.bind。输出必须是一个不存在的新外部目录（不能在仓库、学习或核心目录内），不要覆盖已有项目。

~~~bash
DEMO="$PWD/v24/bind-csv-pure-local-research"
OUT="$HOME/BindCsvPrepared"
python3 -B "$TOOL" --repo "$PWD" --manifest "$CATALOG" \
  --manifest-sha256 "$CATALOG_SHA" prepare \
  --bind "$BIND" --attestation "$ATTESTATION" --attestation-sha256 "$ATTESTATION_SHA" \
  --text-source "$DEMO/examples/main.bind" --rules-text "$DEMO/examples/rules.bind" \
  --require-coordinate 'Bind.CSV.Batch.Portable@2' \
  --require-coordinate 'Bind.Sequence@1' \
  --output "$OUT"
~~~

不用手工复制库。工具先把明确候选源放在新的隔离目录，让**原 V180 的 source-local plan（不传 lock）**检查文本中的 use 及真实语义依赖，返回 complete_lock。只复制原规划器实际选择的包，生成新 libraries/、lock.json；再调用同一个原规划器，传入这份显式 lock，核对两次 source、policy、checked IR、lock、引擎等精确身份一致。

示例真实选择五个库：

- Bind.CSV.Batch.Portable@2
- Bind.CSV.Stream.Portable@2
- Bind.Bytes.Pure@1
- Bind.UTF8.Portable@1
- Bind.Sequence@1

未使用的 Bind.Data.Index@1 不进入最终库目录和锁。真正依赖发现由 Bind 原工具完成，不是此脚本的另一套解析器。lock.json 使用原工具规范化 JSON 内容 SHA；漂亮排版的公开原文件原始 SHA 可能不同。工具先核对 Git blob、原始字节、规范化内容和坐标。

如果真的成功，只以输出 ok: true 及 $OUT/prepared.json 为准。最终 review.json 可供下一步审阅；candidates/、discovery-review.json 和原始日志只用于检查过程，不是最终使用目录，不要接受诊断阶段的 review。若失败可能留下新的诊断目录，不应把它当作通过；修正问题后另选新目录，不覆盖原有库或项目。

## 3. 批准和运行是下一步

准备**没有审批、没有创建 Store、没有执行程序**。阅读 $OUT/rules.bind 的独立规则和最终 review.json，只有认同规则时才从实际 prepared.json 取 review_sha256，填入 REVIEW_SHA，执行原命令：

~~~bash
"$BIND" project source-local start --review "$OUT/review.json" \
 --review-sha256 "$REVIEW_SHA" --accept-reviewed-rules --directory "$OUT/accepted"
~~~

这是由你明确接受、创建新项目的独立操作，脚本不会自动执行，也不执行日志中的 start_command。之后才会产生 accepted 和 Pin。已有自己的独立 library-dir 时，原工具本来就可以不传 --library-lock，直接 project source-local plan --library-dir ... 生成实际 complete_lock，不必使用此脚本。另有正式 V169 安装者可使用正式 catalogue 查库及包分发工具，不要和本机学习工具混用。

## 实际边界

真实公开 V180 CLI + 已有真实 attested Core，从六个固定公开候选源自动发现再显式锁定，与此前公开 CSV2 真成功计划的 12 个精确字段一致。从名单删除 Bytes 包时，真实原工具拒绝 E_LIBRARY_LOCK，指出 Batch→Stream→Bytes 的链；无最终锁和 Store。已有输出目录 E_OUTPUT（不覆盖旧文件）；重复同坐标不同内容 E_CONFLICT；越界路径 E_PATH；错误 manifest SHA E_PIN。公共源码环境中查询正式 installed catalogue 的实际错误为 E_INPUT（缺安装清单 PACK-MANIFEST.json），不是本机可用目录。

这是小体量新项目源码准备工具，不是全库自动注册表、跨版本自动迁移、正式安装或运行证明。候选名单仅六份真实公开 JSON，固定来源和大小；不运行包提供的代码，静态检查由原工具完成。没有新语言核心、语义依赖解析器、业务 Gate、安装权限或自动审批。沿用原仓库许可。

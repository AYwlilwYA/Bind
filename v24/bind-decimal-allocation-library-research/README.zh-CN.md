# 精确金额分摊：折扣、费用和退款（Bind.Decimal.Allocation@1）

已有 Bind.Decimal.Fixed@2 提供定点十进制的乘法、除法、精确缩放及 HalfEven/HalfAway 等舍入模式。这个新库解决另一个常见问题：**把一个已经确定的总额分给多行，同时保证分出去的整数单位之和一分不差。** 不替换 @2，不改变 Bind 0.1 底层。

## 一个最小的例子

Bind 的固定精度数值 `{units:100, scale:2}` 表示 1.00。把它按权重 [1,1,1] 分给三行：

| 行 | 分摊金额 |
|---|---:|
| 第一行 | 0.34 |
| 第二行 | 0.33 |
| 第三行 | 0.33 |
| 合计 | 1.00 |

总额 −1.00 时，结果 −0.34、−0.33、−0.33，合计仍为 −1.00。所有行先按精确比例取得基础整数份额；不能整除的剩余单位按小数余数从大到小分配；余数相同按输入顺序，前面的行先获得一个最小单位。零权重行不会获得金额。不把每行金额分别四舍五入后再任由总和变化。

## 接口和边界

`Bind.Decimal.Allocation@1::allocate(total: {scale:i64, units:i64}, weights: list<i64>)`

- 成功：Ok，返回与 weights 同顺序的一列固定精度金额，尺度与输入 total 完全相同。
- 失败：Error，包含 `kind`、`index`（从 0 开始，整体错误是 −1）和相关整数 `value`。不返回部分分摊表。
- 支持整个有符号 i64 金额范围（包括最小负值和最大正值）、scale 0..18。
- 权重个数 1..256，每个为非负整数，权重总和必须在 1..1,000,000,000。超过边界明确拒绝。
- 错误类型：`Scale`、`InputCapacity`、`EmptyWeights`、`WeightNegative`、`WeightLimit`、`WeightSumLimit`、`ZeroWeight`。

总额和分摊政策必须由实际业务决定：此库不决定折扣率、税率、真实财务政策或货币汇率。它只处理带尺度的整数值，不读写账本、不提交程序、不授予权限。

## 直接运行现有示例

从仓库根目录开始。使用你真实安装的 Bind 可执行文件绝对路径，不要调用 Bash 内建命令 bind。新库当前通过明确的本地源码目录和精确版本锁接入，**尚未收入正式安装标准库目录**。

```sh
SRC="$PWD/v24/bind-decimal-allocation-library-research"
BIND=/absolute/path/to/bind
WORK="$(mktemp -d /tmp/bind-allocation-demo.XXXXXX)"
cd "$WORK"
cp "$SRC/examples/main.bind" "$SRC/examples/rules.bind" .

"$BIND" project plan --text-source main.bind --rules-text rules.bind \
  --library-dir "$SRC/library" --library-lock "$SRC/examples/lock.json" \
  --review review.json
```

阅读实际完整独立业务规则以及精确锁，明确同意这个新合成示例后，执行返回的完整 `start_command`。不要自己伪造 Pin 或批准摘要。

```sh
"$BIND" project run --pin pin.json --args-file "$SRC/examples/equal-tie.args.json"
"$BIND" project run --pin pin.json --args-file "$SRC/examples/fee-128-lines.args.json"
"$BIND" project run --pin pin.json --args-file "$SRC/examples/refund-256-lines.args.json"
"$BIND" project run --pin pin.json --args-file "$SRC/examples/max-256-ties.args.json"
"$BIND" project run --pin pin.json --args-file "$SRC/examples/weight-sum-over-limit.args.json"
```

这些是合成订单行，分别展示：

- 同权重分摊 100 个最小单位：34、33、33。
- 128 行费用，总金额 3187 个最小单位。
- 256 行退款，总金额 −98765 个最小单位。
- 256 行、总金额为 signed i64 最大值，仍然精确保持总和。
- 权重总和超界，返回 WeightSumLimit，且没有部分结果。

示例应用的可读文本把返回的金额与原始 line_id 对齐；程序主体仍是经过审核的程序图。后续修改使用当前 Pin 和稳定节点，并由原规则门禁检查，不要直接覆盖程序数据库或反复重写 JSON。

## 使用源码自建 Core

先按公开源码的本地构建说明得到真实 attestation，再新建另一个独立工作区：

```sh
LOCAL_BIND=/absolute/path/to/local/bind
ATTESTATION=/absolute/path/to/attestation.json
WORK="$(mktemp -d /tmp/bind-allocation-local.XXXXXX)"
cd "$WORK"
cp "$SRC/examples/main.bind" "$SRC/examples/rules.bind" .
"$LOCAL_BIND" project source-local plan --text-source main.bind \
  --rules-text rules.bind --library-dir "$SRC/library" \
  --attestation "$ATTESTATION" --attestation-sha256 "$(sha256sum "$ATTESTATION" | cut -d ' ' -f1)" \
  --review review.json --directory accepted
```

同样，阅读实际独立规则和精确的自动库锁，明确同意后执行返回的完整 start_command：

```sh
"$LOCAL_BIND" project source-local run --locator accepted/locator.json \
  --local-pin accepted/pin.json --args-file "$SRC/examples/refund-256-lines.args.json"
```

本地构建路线是自己实际编译的引擎，不等同于正式安装机器码或旧工作区授权。

## 实测范围和实现取舍

原始独立 Core 上，24 组输入的实际 Source 和独立 checked IR 共48个结果与独立整数有理模型一致。正式原始工具链的明确锁路线、以及实际源码本地 Core 路线分别通过10条独立规则和24组保存 Pin 运行。上述128/256行真实示例、MIN/MAX、负数、平局和显式容量错误均在验证中，两条实际 Core 路线结果一致。

不会把完整总额直接乘权重，也不取 MIN 的绝对值来做 i64 运算，而是先作商余数的精确分解。固定权重总和上限保证中间乘积安全。余数排名目前为最多256项的有界二次算法，实际256行最大金额样例的应用执行约230万原 VM 步，低于原预算；这里不把步数当成原生运行时性能保证。未做此新库的正式原生编译或所有输入证明，也未代入真实生产财务数据或自动批准任何业务决定。
